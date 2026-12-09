"""Multi-stream upload coordinator with live progress telemetry and quota auto-pause."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ytexporter.auth import AuthError, YouTubeAuth
from ytexporter.config import ConfigStore
from ytexporter.db import (
    STATUS_UPLOADED,
    Database,
    seconds_until_pt_midnight,
)
from ytexporter.uploader import (
    QuotaExceededError,
    ResumableUploader,
    UploadLimitExceededError,
    UploadPaused,
)

logger = logging.getLogger("ytexporter.manager")


def _parse_tags(raw: str) -> list[str]:
    """Split comma-separated tags, sanitize <>, deduplicate, and enforce 500-char limit."""
    if not raw:
        return []
    result: list[str] = []
    seen: set[str] = set()
    total_len = 0
    for part in raw.split(","):
        tag = part.replace("<", "").replace(">", "").strip()
        if not tag:
            continue
        key = tag.lower()
        if key in seen:
            continue
        added_len = len(tag) + (1 if result else 0)
        if total_len + added_len > 500:
            break
        seen.add(key)
        result.append(tag)
        total_len += added_len
    return result


class UploadManager:
    """Runs concurrent resumable uploads and tracks real-time speed/ETA per stream."""

    def __init__(
        self,
        db: Database,
        config_store: ConfigStore,
        auth: YouTubeAuth,
        uploader_factory: Callable[[int], ResumableUploader] | None = None,
    ):
        self.db = db
        self.config_store = config_store
        self.auth = auth
        self._uploader_factory = uploader_factory or self._default_uploader_factory

        self._lock = threading.RLock()
        self._wake = threading.Event()
        self._shutdown = threading.Event()
        self._global_paused = False
        self._quota_resume_at: float | None = None
        self._quota_pause_kind: str | None = None

        # Active worker tracking: video_id -> dict(thread, cancel, progress...)
        self._active: dict[int, dict[str, Any]] = {}
        self._listeners: list[Callable[[], None]] = []

        self.db.reset_interrupted_uploads()

        self._dispatcher = threading.Thread(
            target=self._dispatch_loop, name="upload-dispatcher", daemon=True
        )
        self._dispatcher.start()

    def _default_uploader_factory(self, chunk_size_bytes: int) -> ResumableUploader:
        return ResumableUploader(
            get_token=self.auth.get_access_token,
            chunk_size=chunk_size_bytes,
        )

    def subscribe(self, callback: Callable[[], None]) -> Callable[[], None]:
        with self._lock:
            self._listeners.append(callback)

        def unsubscribe() -> None:
            with self._lock:
                if callback in self._listeners:
                    self._listeners.remove(callback)

        return unsubscribe

    def _notify(self) -> None:
        with self._lock:
            listeners = list(self._listeners)
        for cb in listeners:
            try:
                cb()
            except Exception:
                pass

    def shutdown(self) -> None:
        self._shutdown.set()
        self.pause_all()
        self._wake.set()

    def enqueue(self, video_ids: list[int], privacy_status: str | None = None) -> int:
        cfg = self.config_store.get()
        privacy = privacy_status or cfg.privacy_status
        count = self.db.queue_videos(video_ids, privacy_status=privacy)
        if count > 0:
            with self._lock:
                self._global_paused = False
            self.db.log_event("info", f"Добавлено в очередь: {count}")
            self._wake.set()
            self._notify()
        return count

    def pause_video(self, video_id: int) -> bool:
        with self._lock:
            active = self._active.get(video_id)
            if active is not None:
                active["cancel"].set()
                self._notify()
                return True
        if self.db.unqueue_video(video_id):
            self._notify()
            return True
        return False

    def pause_all(self) -> None:
        with self._lock:
            self._global_paused = True
            for info in self._active.values():
                info["cancel"].set()
        self._notify()

    def resume_all(self) -> None:
        with self._lock:
            self._global_paused = False
            self._quota_resume_at = None
            self._quota_pause_kind = None
        self._wake.set()
        self._notify()

    def notify_config_changed(self) -> None:
        self._wake.set()
        self._notify()

    def delete_local_file(self, video_id: int) -> dict[str, Any]:
        """Safely delete a local video file after confirming it is uploaded in DB."""
        row = self.db.get_video(video_id)
        if not row:
            raise LookupError("Видео не найдено в базе.")
        if row["status"] != STATUS_UPLOADED:
            raise ValueError("Удалять можно только уже загруженные на YouTube видео.")

        path = Path(row["path"])
        freed = row["size"]
        if path.exists():
            path.unlink()
        self.db.mark_local_deleted(video_id)
        self.db.log_event(
            "info",
            f"Удалён локальный файл: {row['filename']}",
            video_id=video_id,
        )
        self._notify()
        return {"id": video_id, "filename": row["filename"], "freed_bytes": freed}

    def live_state(self) -> dict[str, Any]:
        """Return live telemetry for active uploads and manager flags."""
        with self._lock:
            active_list = []
            total_speed = 0.0
            for vid, info in self._active.items():
                speed = float(info["speed_bps"])
                total_speed += speed
                total_size = max(1, int(info["total_size"]))
                uploaded = int(info["bytes_uploaded"])
                remaining = max(0, total_size - uploaded)
                eta = int(remaining / speed) if speed > 1.0 else None
                active_list.append(
                    {
                        "id": vid,
                        "filename": info["filename"],
                        "title": info["title"],
                        "bytes_uploaded": uploaded,
                        "total_size": total_size,
                        "percent": round(min(100.0, (uploaded / total_size) * 100.0), 1),
                        "speed_bps": speed,
                        "eta_seconds": eta,
                        "pausing": info["cancel"].is_set(),
                    }
                )
            quota_wait = None
            quota_kind = None
            if self._quota_resume_at is not None:
                rem = int(self._quota_resume_at - time.time())
                if rem > 0:
                    quota_wait = rem
                    quota_kind = self._quota_pause_kind
            return {
                "global_paused": self._global_paused,
                "quota_paused_seconds": quota_wait,
                "quota_pause_kind": quota_kind,
                "active_count": len(active_list),
                "total_speed_bps": total_speed,
                "active": active_list,
            }

    def _dispatch_loop(self) -> None:
        while not self._shutdown.is_set():
            self._wake.wait(timeout=2.0)
            self._wake.clear()
            if self._shutdown.is_set():
                break

            with self._lock:
                if self._global_paused:
                    continue
                if self._quota_resume_at is not None:
                    if time.time() < self._quota_resume_at:
                        continue
                    prev_kind = self._quota_pause_kind
                    self._quota_resume_at = None
                    self._quota_pause_kind = None
                    if prev_kind == "channel_limit":
                        self.db.log_event(
                            "info",
                            "Пауза по 24-часовому лимиту канала истекла — пробую продолжить очередь.",
                        )
                    else:
                        self.db.log_event(
                            "info", "Квота YouTube обновилась по PT — продолжаю очередь."
                        )
                max_workers = self.config_store.get().max_concurrent
                free_slots = max_workers - len(self._active)

            while free_slots > 0 and not self._shutdown.is_set():
                with self._lock:
                    if self._global_paused or self._quota_resume_at is not None:
                        break
                item = self.db.dequeue_next()
                if item is None:
                    break
                self._start_worker(item)
                free_slots -= 1

    def _start_worker(self, item: dict[str, Any]) -> None:
        vid = int(item["id"])
        cancel = threading.Event()
        info = {
            "id": vid,
            "filename": item["filename"],
            "title": item["title"],
            "bytes_uploaded": int(item.get("bytes_uploaded") or 0),
            "total_size": int(item.get("size") or 0),
            "speed_bps": 0.0,
            "cancel": cancel,
        }
        thread = threading.Thread(
            target=self._run_upload,
            args=(item, cancel),
            name=f"upload-{vid}",
            daemon=True,
        )
        info["thread"] = thread
        with self._lock:
            self._active[vid] = info
        self._notify()
        thread.start()

    def _run_upload(self, item: dict[str, Any], cancel: threading.Event) -> None:
        vid = int(item["id"])
        path = Path(item["path"])
        cfg = self.config_store.get()
        uploader = self._uploader_factory(cfg.chunk_size_bytes)

        def on_session(uri: str) -> None:
            self.db.save_upload_session(vid, uri)

        def on_progress(uploaded: int, total: int, speed_bps: float) -> None:
            with self._lock:
                if vid in self._active:
                    self._active[vid]["bytes_uploaded"] = uploaded
                    self._active[vid]["total_size"] = total
                    self._active[vid]["speed_bps"] = speed_bps
            self.db.update_progress(vid, uploaded)
            self._notify()

        try:
            self.db.log_event("info", f"Начата загрузка: {item['filename']}", video_id=vid)
            raw_desc = (item.get("description") or "").strip() or cfg.default_description
            description = raw_desc if raw_desc else f"Archived file: {item['filename']}"
            raw_tags = (item.get("tags") or "").strip() or cfg.default_tags
            tags_list = _parse_tags(raw_tags)
            youtube_id = uploader.upload(
                file_path=path,
                title=item["title"],
                description=description,
                tags=tags_list,
                privacy_status=item.get("privacy_status") or cfg.privacy_status,
                existing_uri=item.get("upload_uri"),
                cancel_event=cancel,
                on_session=on_session,
                on_progress=on_progress,
            )
            total_size = path.stat().st_size if path.exists() else int(item.get("size") or 0)
            self.db.mark_uploaded(vid, youtube_id, total_size)
            self.db.log_event(
                "success",
                f"Загружено: {item['filename']} (https://youtu.be/{youtube_id})",
                video_id=vid,
            )
        except UploadPaused as paused:
            self.db.mark_paused(vid, bytes_uploaded=paused.bytes_uploaded)
            self.db.log_event("info", f"На паузе: {item['filename']}", video_id=vid)
        except UploadLimitExceededError as exc:
            wait_sec = self.db.seconds_until_rolling_upload_slot()
            hours, rem_m = divmod(wait_sec // 60, 60)
            wait_human = f"{hours}ч {rem_m}м" if hours else f"{rem_m}м"
            with self._lock:
                self._quota_resume_at = time.time() + wait_sec
                self._quota_pause_kind = "channel_limit"
            self.db.requeue_from_uploading(
                vid,
                message="Ожидание освобождения 24-часового лимита загрузок канала YouTube",
            )
            self.db.log_event(
                "warn",
                f"Достигнут суточный лимит загрузок канала ({exc}). "
                f"Это скользящее 24-часовое окно, не полночь PT. Следующая попытка через {wait_human}.",
                video_id=vid,
            )
        except QuotaExceededError as exc:
            wait_sec = seconds_until_pt_midnight() + 60
            with self._lock:
                self._quota_resume_at = time.time() + wait_sec
                self._quota_pause_kind = "api_quota"
            self.db.requeue_from_uploading(
                vid, message="Ожидание сброса дневной квоты YouTube (полночь PT)"
            )
            self.db.log_event(
                "warn",
                f"Дневная квота YouTube исчерпана ({exc}). Очередь на автопаузе до полуночи PT.",
                video_id=vid,
            )
        except (AuthError, FileNotFoundError, ValueError, RuntimeError) as exc:
            logger.exception("Upload failed for video %s", vid)
            self.db.mark_error(vid, str(exc))
            self.db.log_event(
                "error", f"Ошибка загрузки {item['filename']}: {exc}", video_id=vid
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Unexpected upload error for video %s", vid)
            self.db.mark_error(vid, f"Неожиданная ошибка: {exc}")
            self.db.log_event(
                "error", f"Ошибка загрузки {item['filename']}: {exc}", video_id=vid
            )
        finally:
            with self._lock:
                self._active.pop(vid, None)
            self._wake.set()
            self._notify()
