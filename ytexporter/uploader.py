"""Direct Google Resumable Upload client for large YouTube videos using httpx."""

from __future__ import annotations

import json
import mimetypes
import random
import threading
import time
from collections.abc import Callable
from pathlib import Path

import httpx

UPLOAD_INIT_URL = (
    "https://www.googleapis.com/upload/youtube/v3/videos"
    "?uploadType=resumable&part=snippet,status"
)
RETRIABLE_STATUSES = frozenset({408, 429, 500, 502, 503, 504})
MAX_CHUNK_RETRIES = 8
DEFAULT_CHUNK_SIZE = 32 * 1024 * 1024  # 32 MiB (multiple of 256 KiB)


class UploadPaused(Exception):
    """Raised when an upload is intentionally paused by the user."""

    def __init__(self, bytes_uploaded: int):
        super().__init__("Upload paused")
        self.bytes_uploaded = bytes_uploaded


class QuotaExceededError(RuntimeError):
    """Raised when YouTube API reports daily API quota exhaustion (resets at PT midnight)."""


class UploadLimitExceededError(QuotaExceededError):
    """Raised when YouTube enforces the channel's rolling 24-hour upload limit."""


class SessionExpiredError(RuntimeError):
    """Raised internally when a saved resumable session URI is no longer valid."""


def _parse_api_error(resp: httpx.Response) -> tuple[str, str]:
    """Return (reason, message) from a Google API JSON error response."""
    try:
        payload = resp.json()
        err = payload.get("error", {})
        message = err.get("message") or resp.text[:300]
        reasons = [e.get("reason", "") for e in err.get("errors", []) if isinstance(e, dict)]
        reason = reasons[0] if reasons else ""
        return reason, message
    except Exception:
        return "", resp.text[:300]


def _is_upload_limit_error(status_code: int, reason: str, message: str) -> bool:
    if status_code not in (400, 403, 429):
        return False
    combined = f"{reason} {message}".lower()
    return any(
        needle in combined
        for needle in (
            "uploadlimitexceeded",
            "exceeded the number of videos",
            "daily upload limit",
        )
    )


def _is_quota_error(status_code: int, reason: str, message: str) -> bool:
    if status_code not in (403, 429):
        return False
    combined = f"{reason} {message}".lower()
    return any(
        needle in combined
        for needle in (
            "quotaexceeded",
            "dailylimitexceeded",
        )
    )


def _parse_range_end(range_header: str | None) -> int | None:
    """Parse 'bytes=0-12345' -> 12345."""
    if not range_header:
        return None
    if "-" not in range_header:
        return None
    try:
        return int(range_header.rsplit("-", 1)[1].strip())
    except ValueError:
        return None


def _guess_mime(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    return mime or "application/octet-stream"


class ResumableUploader:
    """Uploads a single video file with chunked streaming, pause/resume, and retries."""

    def __init__(
        self,
        get_token: Callable[[], str],
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        client_factory: Callable[[], httpx.Client] | None = None,
    ):
        self._get_token = get_token
        # Enforce Google's 256 KiB alignment requirement.
        granularity = 256 * 1024
        self.chunk_size = max(granularity, (chunk_size // granularity) * granularity)
        self._client_factory = client_factory or self._default_client

    @staticmethod
    def _default_client() -> httpx.Client:
        return httpx.Client(
            timeout=httpx.Timeout(connect=30.0, read=180.0, write=180.0, pool=30.0),
            follow_redirects=True,
        )

    def _initiate_session(
        self,
        client: httpx.Client,
        total_size: int,
        mime_type: str,
        title: str,
        description: str,
        privacy_status: str,
        tags: list[str] | None = None,
    ) -> str:
        snippet: dict[str, object] = {
            "title": title,
            "description": description,
            "categoryId": "22",
        }
        if tags:
            snippet["tags"] = tags
        body = {
            "snippet": snippet,
            "status": {
                "privacyStatus": privacy_status,
                "selfDeclaredMadeForKids": False,
            },
        }
        headers = {
            "Authorization": f"Bearer {self._get_token()}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(total_size),
            "X-Upload-Content-Type": mime_type,
        }
        resp = client.post(
            UPLOAD_INIT_URL,
            headers=headers,
            content=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        )
        if resp.status_code in (200, 201):
            location = resp.headers.get("Location") or resp.headers.get("location")
            if not location:
                raise RuntimeError("YouTube не вернул Location для resumable-сессии.")
            return location
        reason, msg = _parse_api_error(resp)
        if _is_upload_limit_error(resp.status_code, reason, msg):
            raise UploadLimitExceededError(
                msg or "Достигнут суточный лимит загрузок канала YouTube (скользящие 24 часа)."
            )
        if _is_quota_error(resp.status_code, reason, msg):
            raise QuotaExceededError(msg or "Дневная квота YouTube API исчерпана.")
        raise RuntimeError(f"Ошибка старта загрузки (HTTP {resp.status_code}): {msg}")

    def _query_offset(
        self,
        client: httpx.Client,
        upload_uri: str,
        total_size: int,
    ) -> tuple[int | None, str | None]:
        """Ask Google how many bytes were received.

        Returns (offset, None) to continue, or (None, youtube_id) if already finished.
        Raises SessionExpiredError if the session URI is gone (404/410).
        """
        headers = {
            "Authorization": f"Bearer {self._get_token()}",
            "Content-Length": "0",
            "Content-Range": f"bytes */{total_size}",
        }
        resp = client.put(upload_uri, headers=headers)
        if resp.status_code == 308:
            end = _parse_range_end(resp.headers.get("Range") or resp.headers.get("range"))
            return (end + 1 if end is not None else 0), None
        if resp.status_code in (200, 201):
            data = resp.json()
            if "id" in data:
                return None, data["id"]
            raise RuntimeError(f"Неожиданный ответ завершения загрузки: {data}")
        if resp.status_code in (404, 410):
            raise SessionExpiredError("Resumable-сессия истекла.")
        reason, msg = _parse_api_error(resp)
        if _is_upload_limit_error(resp.status_code, reason, msg):
            raise UploadLimitExceededError(
                msg or "Достигнут суточный лимит загрузок канала YouTube (скользящие 24 часа)."
            )
        if _is_quota_error(resp.status_code, reason, msg):
            raise QuotaExceededError(msg or "Дневная квота YouTube API исчерпана.")
        raise RuntimeError(f"Ошибка проверки прогресса (HTTP {resp.status_code}): {msg}")

    def upload(
        self,
        file_path: Path,
        title: str,
        description: str = "",
        tags: list[str] | None = None,
        privacy_status: str = "private",
        existing_uri: str | None = None,
        cancel_event: threading.Event | None = None,
        on_session: Callable[[str], None] | None = None,
        on_progress: Callable[[int, int, float], None] | None = None,
    ) -> str:
        """Upload file_path and return the resulting YouTube video ID."""
        path = Path(file_path)
        if not path.exists() or not path.is_file():
            raise FileNotFoundError(f"Файл не найден на диске: {path}")

        total_size = path.stat().st_size
        if total_size <= 0:
            raise ValueError(f"Файл пустой (0 байт): {path.name}")

        mime_type = _guess_mime(path)
        cancel = cancel_event or threading.Event()

        with self._client_factory() as client:
            upload_uri = existing_uri
            offset = 0

            # If we have a saved session URI from a previous run/pause, query its exact offset.
            if upload_uri:
                try:
                    queried_offset, finished_id = self._query_offset(
                        client, upload_uri, total_size
                    )
                    if finished_id is not None:
                        if on_progress:
                            on_progress(total_size, total_size, 0.0)
                        return finished_id
                    offset = queried_offset or 0
                except SessionExpiredError:
                    upload_uri = None
                    offset = 0

            if not upload_uri:
                upload_uri = self._initiate_session(
                    client=client,
                    total_size=total_size,
                    mime_type=mime_type,
                    title=title,
                    description=description,
                    privacy_status=privacy_status,
                    tags=tags,
                )
                if on_session:
                    on_session(upload_uri)

            if on_progress:
                on_progress(offset, total_size, 0.0)

            retries = 0
            smoothed_speed = 0.0

            with open(path, "rb") as fh:
                while offset < total_size:
                    if cancel.is_set():
                        raise UploadPaused(offset)

                    fh.seek(offset)
                    chunk = fh.read(self.chunk_size)
                    if not chunk:
                        break

                    chunk_len = len(chunk)
                    end = offset + chunk_len - 1
                    headers = {
                        "Authorization": f"Bearer {self._get_token()}",
                        "Content-Type": mime_type,
                        "Content-Length": str(chunk_len),
                        "Content-Range": f"bytes {offset}-{end}/{total_size}",
                    }

                    t0 = time.monotonic()
                    try:
                        resp = client.put(upload_uri, headers=headers, content=chunk)
                    except httpx.TransportError as exc:
                        retries += 1
                        if retries > MAX_CHUNK_RETRIES:
                            raise RuntimeError(
                                f"Сетевая ошибка после {MAX_CHUNK_RETRIES} попыток: {exc}"
                            ) from exc
                        delay = min(60.0, (2 ** retries) * (0.5 + random.random() * 0.5))
                        if cancel.wait(delay):
                            raise UploadPaused(offset) from exc
                        # Re-sync exact byte offset with Google after a transport drop.
                        try:
                            queried_offset, finished_id = self._query_offset(
                                client, upload_uri, total_size
                            )
                            if finished_id is not None:
                                if on_progress:
                                    on_progress(total_size, total_size, smoothed_speed)
                                return finished_id
                            if queried_offset is not None:
                                offset = queried_offset
                        except SessionExpiredError:
                            upload_uri = self._initiate_session(
                                client,
                                total_size,
                                mime_type,
                                title,
                                description,
                                privacy_status,
                                tags=tags,
                            )
                            offset = 0
                            if on_session:
                                on_session(upload_uri)
                        continue

                    elapsed = max(0.001, time.monotonic() - t0)

                    if resp.status_code == 308:
                        retries = 0
                        range_end = _parse_range_end(
                            resp.headers.get("Range") or resp.headers.get("range")
                        )
                        new_offset = (
                            range_end + 1 if range_end is not None else offset + chunk_len
                        )
                        sent_now = max(0, new_offset - offset)
                        inst_speed = sent_now / elapsed
                        smoothed_speed = (
                            inst_speed
                            if smoothed_speed == 0.0
                            else 0.35 * inst_speed + 0.65 * smoothed_speed
                        )
                        offset = new_offset
                        if on_progress:
                            on_progress(offset, total_size, smoothed_speed)
                        continue

                    if resp.status_code in (200, 201):
                        data = resp.json()
                        video_id = data.get("id")
                        if not video_id:
                            raise RuntimeError(f"YouTube не вернул video_id: {data}")
                        inst_speed = chunk_len / elapsed
                        smoothed_speed = (
                            inst_speed
                            if smoothed_speed == 0.0
                            else 0.35 * inst_speed + 0.65 * smoothed_speed
                        )
                        if on_progress:
                            on_progress(total_size, total_size, smoothed_speed)
                        return video_id

                    reason, msg = _parse_api_error(resp)
                    if _is_upload_limit_error(resp.status_code, reason, msg):
                        raise UploadLimitExceededError(
                            msg or "Достигнут суточный лимит загрузок канала YouTube (скользящие 24 часа)."
                        )
                    if _is_quota_error(resp.status_code, reason, msg):
                        raise QuotaExceededError(msg or "Дневная квота YouTube API исчерпана.")

                    if resp.status_code in (404, 410):
                        # Session expired mid-upload: start fresh.
                        upload_uri = self._initiate_session(
                            client,
                            total_size,
                            mime_type,
                            title,
                            description,
                            privacy_status,
                            tags=tags,
                        )
                        offset = 0
                        retries = 0
                        if on_session:
                            on_session(upload_uri)
                        continue

                    if resp.status_code in RETRIABLE_STATUSES or resp.status_code == 401:
                        retries += 1
                        if retries > MAX_CHUNK_RETRIES:
                            raise RuntimeError(
                                f"HTTP {resp.status_code} после {MAX_CHUNK_RETRIES} попыток: {msg}"
                            )
                        delay = min(60.0, (2 ** retries) * (0.5 + random.random() * 0.5))
                        if cancel.wait(delay):
                            raise UploadPaused(offset)
                        continue

                    raise RuntimeError(f"HTTP {resp.status_code}: {msg}")

        raise RuntimeError("Загрузка завершилась без ответа YouTube.")
