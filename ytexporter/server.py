"""FastAPI web server for the local YTExporter dashboard."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from ytexporter.auth import AuthError, YouTubeAuth
from ytexporter.config import AppPaths, ConfigStore
from ytexporter.db import Database
from ytexporter.manager import UploadManager
from ytexporter.scanner import sanitize_title, scan_folder

logger = logging.getLogger("ytexporter.server")
STATIC_DIR = Path(__file__).parent / "static"


class ScanRequest(BaseModel):
    folder: str | None = None
    recursive: bool | None = None


class QueueRequest(BaseModel):
    video_ids: list[int]
    privacy_status: str | None = None


class ConfigUpdateRequest(BaseModel):
    watch_folder: str | None = None
    max_concurrent: int | None = None
    chunk_size_mb: int | None = None
    privacy_status: str | None = None
    default_description: str | None = None
    default_tags: str | None = None
    recursive_scan: bool | None = None
    language: str | None = None


class TitleUpdateRequest(BaseModel):
    title: str


class MetadataUpdateRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    tags: str | None = None


def _pick_folder_native(initial_dir: str = "") -> str:
    """Open a native OS folder picker dialog (Windows/macOS/Linux with Tk)."""
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception as exc:
        raise RuntimeError(
            "Диалог выбора папки недоступен в этом окружении. Вставь путь вручную."
        ) from exc

    root = tk.Tk()
    root.withdraw()
    try:
        root.attributes("-topmost", True)
    except Exception:
        pass
    try:
        chosen = filedialog.askdirectory(
            initialdir=initial_dir or None,
            title="Выбери папку с видео",
        )
        return chosen or ""
    finally:
        root.destroy()


def create_app(
    paths: AppPaths | None = None,
    db: Database | None = None,
    config_store: ConfigStore | None = None,
    auth: YouTubeAuth | None = None,
    manager: UploadManager | None = None,
) -> FastAPI:
    app_paths = paths or AppPaths.from_root(Path(__file__).resolve().parent.parent)
    app_config = config_store or ConfigStore(app_paths.config_file)
    app_db = db or Database(app_paths.db_file)
    app_auth = auth or YouTubeAuth(app_paths.client_secrets, app_paths.token_file)
    app_manager = manager or UploadManager(app_db, app_config, app_auth)

    app = FastAPI(title="YTExporter", version="2.0.0")
    app.state.paths = app_paths
    app.state.config_store = app_config
    app.state.db = app_db
    app.state.auth = app_auth
    app.state.manager = app_manager

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    def build_snapshot() -> dict[str, Any]:
        cfg = app_config.get()
        return {
            "config": {
                "watch_folder": cfg.watch_folder,
                "max_concurrent": cfg.max_concurrent,
                "chunk_size_mb": cfg.chunk_size_mb,
                "privacy_status": cfg.privacy_status,
                "default_description": cfg.default_description,
                "default_tags": cfg.default_tags,
                "recursive_scan": cfg.recursive_scan,
                "language": cfg.language,
            },
            "auth": app_auth.status(fetch_channel=False),
            "quota": app_db.get_quota_info(),
            "stats": app_db.get_stats(),
            "live": app_manager.live_state(),
            "events": app_db.recent_events(25),
        }

    def enrich_video(row: dict[str, Any], root: Path | None = None) -> dict[str, Any]:
        p = Path(row["path"])
        exists = p.exists() if not row.get("local_deleted") else False
        out = dict(row)
        out["exists_on_disk"] = exists
        out.setdefault("is_recording", False)
        if root is not None:
            try:
                out["rel_path"] = str(p.relative_to(root))
            except ValueError:
                out["rel_path"] = row["filename"]
        else:
            out["rel_path"] = row["filename"]
        return out

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/state")
    async def get_state() -> dict[str, Any]:
        return build_snapshot()

    @app.get("/api/videos")
    async def get_videos() -> dict[str, Any]:
        cfg = app_config.get()
        root = Path(cfg.watch_folder).expanduser().resolve() if cfg.watch_folder else None
        rows = [enrich_video(r, root) for r in app_db.list_videos()]
        return {"folder": cfg.watch_folder, "videos": rows}

    @app.post("/api/scan")
    async def post_scan(req: ScanRequest) -> dict[str, Any]:
        cfg = app_config.get()
        folder_str = (req.folder if req.folder is not None else cfg.watch_folder).strip()
        if not folder_str:
            raise HTTPException(status_code=400, detail="Укажи путь к папке с видео.")
        recursive = req.recursive if req.recursive is not None else cfg.recursive_scan
        try:
            videos = await asyncio.to_thread(
                scan_folder, Path(folder_str), app_db, recursive
            )
        except (FileNotFoundError, NotADirectoryError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        resolved_folder = str(Path(folder_str).expanduser().resolve())
        app_config.update(watch_folder=resolved_folder, recursive_scan=recursive)
        app_db.log_event(
            "info",
            f"Просканирована папка: {resolved_folder} (файлов: {len(videos)})",
        )
        return {"folder": resolved_folder, "videos": videos}

    @app.post("/api/pick-folder")
    async def post_pick_folder() -> dict[str, str]:
        cfg = app_config.get()
        try:
            chosen = await asyncio.to_thread(_pick_folder_native, cfg.watch_folder)
        except RuntimeError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"folder": chosen}

    @app.post("/api/config")
    async def post_config(req: ConfigUpdateRequest) -> dict[str, Any]:
        updated = app_config.update(
            watch_folder=req.watch_folder,
            max_concurrent=req.max_concurrent,
            chunk_size_mb=req.chunk_size_mb,
            privacy_status=req.privacy_status,
            default_description=req.default_description,
            default_tags=req.default_tags,
            recursive_scan=req.recursive_scan,
            language=req.language,
        )
        app_manager.notify_config_changed()
        return {
            "watch_folder": updated.watch_folder,
            "max_concurrent": updated.max_concurrent,
            "chunk_size_mb": updated.chunk_size_mb,
            "privacy_status": updated.privacy_status,
            "default_description": updated.default_description,
            "default_tags": updated.default_tags,
            "recursive_scan": updated.recursive_scan,
            "language": updated.language,
        }

    @app.post("/api/auth/login")
    async def post_auth_login() -> dict[str, Any]:
        try:
            status = await asyncio.to_thread(app_auth.login_interactive)
        except AuthError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Ошибка входа: {exc}") from exc
        app_db.log_event("success", "Выполнен вход в Google-аккаунт.")
        app_manager.notify_config_changed()
        return status

    @app.post("/api/auth/logout")
    async def post_auth_logout() -> dict[str, Any]:
        app_manager.pause_all()
        app_auth.logout()
        app_db.log_event("info", "Выход из Google-аккаунта.")
        return app_auth.status()

    @app.post("/api/queue")
    async def post_queue(req: QueueRequest) -> dict[str, Any]:
        auth_st = app_auth.status(fetch_channel=False)
        if not auth_st["authenticated"]:
            raise HTTPException(
                status_code=401,
                detail="Сначала войди в Google-аккаунт в верхней панели.",
            )
        queued = app_manager.enqueue(req.video_ids, privacy_status=req.privacy_status)
        return {"queued": queued}

    @app.post("/api/videos/{video_id}/pause")
    async def post_pause_video(video_id: int) -> dict[str, Any]:
        ok = app_manager.pause_video(video_id)
        return {"paused": ok}

    @app.post("/api/videos/{video_id}/title")
    async def post_update_title(video_id: int, req: TitleUpdateRequest) -> dict[str, Any]:
        cleaned = sanitize_title(req.title)
        ok = app_db.update_title(video_id, cleaned)
        if not ok:
            raise HTTPException(status_code=404, detail="Видео не найдено.")
        return {"id": video_id, "title": cleaned}

    @app.post("/api/videos/{video_id}/metadata")
    async def post_update_metadata(
        video_id: int, req: MetadataUpdateRequest
    ) -> dict[str, Any]:
        cleaned_title = sanitize_title(req.title) if req.title is not None else None
        cleaned_desc = (
            req.description.replace("<", "").replace(">", "").strip()[:5000]
            if req.description is not None
            else None
        )
        cleaned_tags = (
            req.tags.replace("<", "").replace(">", "").strip()[:500]
            if req.tags is not None
            else None
        )
        updated = app_db.update_metadata(
            video_id,
            title=cleaned_title,
            description=cleaned_desc,
            tags=cleaned_tags,
        )
        if not updated:
            raise HTTPException(status_code=404, detail="Видео не найдено.")
        return updated

    @app.post("/api/videos/{video_id}/delete-local")
    async def post_delete_local(video_id: int) -> dict[str, Any]:
        try:
            result = await asyncio.to_thread(app_manager.delete_local_file, video_id)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except OSError as exc:
            raise HTTPException(
                status_code=500, detail=f"Не удалось удалить файл: {exc}"
            ) from exc
        return result

    @app.post("/api/pause-all")
    async def post_pause_all() -> dict[str, Any]:
        app_manager.pause_all()
        return {"ok": True}

    @app.post("/api/resume-all")
    async def post_resume_all() -> dict[str, Any]:
        app_manager.resume_all()
        return {"ok": True}

    @app.get("/api/events")
    async def sse_events(request: Request) -> StreamingResponse:
        loop = asyncio.get_running_loop()
        dirty = asyncio.Event()

        def on_change() -> None:
            loop.call_soon_threadsafe(dirty.set)

        unsubscribe = app_manager.subscribe(on_change)

        async def stream() -> AsyncGenerator[str, None]:
            try:
                yield f"data: {json.dumps(build_snapshot(), ensure_ascii=False)}\n\n"
                while True:
                    if await request.is_disconnected():
                        break
                    try:
                        await asyncio.wait_for(dirty.wait(), timeout=10.0)
                        dirty.clear()
                        # Coalesce rapid chunk updates.
                        await asyncio.sleep(0.25)
                        dirty.clear()
                    except asyncio.TimeoutError:
                        pass
                    payload = json.dumps(build_snapshot(), ensure_ascii=False)
                    yield f"data: {payload}\n\n"
            finally:
                unsubscribe()

        return StreamingResponse(
            stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    return app
