"""SQLite persistence for video catalog, resumable upload state, quota, and events."""

from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

PT_TZ = ZoneInfo("America/Los_Angeles")
DAILY_QUOTA_UNITS = 10_000
UPLOAD_QUOTA_COST = 1_600
MAX_UPLOADS_PER_DAY = DAILY_QUOTA_UNITS // UPLOAD_QUOTA_COST  # 6

STATUS_NEW = "new"
STATUS_QUEUED = "queued"
STATUS_UPLOADING = "uploading"
STATUS_PAUSED = "paused"
STATUS_UPLOADED = "uploaded"
STATUS_ERROR = "error"

ALL_STATUSES = (
    STATUS_NEW,
    STATUS_QUEUED,
    STATUS_UPLOADING,
    STATUS_PAUSED,
    STATUS_UPLOADED,
    STATUS_ERROR,
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def current_pt_day(now: datetime | None = None) -> str:
    dt = (now or datetime.now(timezone.utc)).astimezone(PT_TZ)
    return dt.date().isoformat()


def seconds_until_pt_midnight(now: datetime | None = None) -> int:
    dt = (now or datetime.now(timezone.utc)).astimezone(PT_TZ)
    next_midnight = (dt + timedelta(days=1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return max(0, int((next_midnight - dt).total_seconds()))


def _connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=30)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=10000")
    conn.row_factory = sqlite3.Row
    return conn


class Database:
    """Thread-safe SQLite wrapper."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            conn = _connect(self.db_path)
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS videos (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        path TEXT NOT NULL UNIQUE,
                        filename TEXT NOT NULL,
                        title TEXT NOT NULL,
                        description TEXT NOT NULL DEFAULT '',
                        tags TEXT NOT NULL DEFAULT '',
                        size INTEGER NOT NULL DEFAULT 0,
                        mtime REAL NOT NULL DEFAULT 0,
                        status TEXT NOT NULL DEFAULT 'new',
                        bytes_uploaded INTEGER NOT NULL DEFAULT 0,
                        upload_uri TEXT,
                        upload_uri_created_at TEXT,
                        youtube_id TEXT,
                        privacy_status TEXT NOT NULL DEFAULT 'private',
                        error TEXT,
                        local_deleted INTEGER NOT NULL DEFAULT 0,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        uploaded_at TEXT
                    );
                    CREATE INDEX IF NOT EXISTS idx_videos_status ON videos(status);
                    CREATE INDEX IF NOT EXISTS idx_videos_path ON videos(path);

                    CREATE TABLE IF NOT EXISTS daily_quota (
                        pt_day TEXT PRIMARY KEY,
                        uploads INTEGER NOT NULL DEFAULT 0,
                        units_used INTEGER NOT NULL DEFAULT 0
                    );

                    CREATE TABLE IF NOT EXISTS events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        video_id INTEGER,
                        ts TEXT NOT NULL,
                        level TEXT NOT NULL,
                        message TEXT NOT NULL
                    );
                    """
                )
                # Lightweight schema migration for existing DBs.
                cols = {
                    row["name"]
                    for row in conn.execute("PRAGMA table_info(videos)").fetchall()
                }
                if "description" not in cols:
                    conn.execute(
                        "ALTER TABLE videos ADD COLUMN description TEXT NOT NULL DEFAULT ''"
                    )
                if "tags" not in cols:
                    conn.execute(
                        "ALTER TABLE videos ADD COLUMN tags TEXT NOT NULL DEFAULT ''"
                    )
                conn.commit()
            finally:
                conn.close()

    def upsert_scanned_file(
        self,
        path: str,
        filename: str,
        title: str,
        size: int,
        mtime: float,
    ) -> dict[str, Any]:
        """Insert a discovered file or update metadata without clobbering upload state."""
        now = utc_now_iso()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                row = conn.execute(
                    "SELECT * FROM videos WHERE path = ?", (path,)
                ).fetchone()
                if row is None:
                    cur = conn.execute(
                        """
                        INSERT INTO videos (
                            path, filename, title, size, mtime, status,
                            created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (path, filename, title, size, mtime, STATUS_NEW, now, now),
                    )
                    conn.commit()
                    inserted = conn.execute(
                        "SELECT * FROM videos WHERE id = ?", (cur.lastrowid,)
                    ).fetchone()
                    return dict(inserted)

                existing = dict(row)
                status = existing["status"]
                if status == STATUS_UPLOADED:
                    if existing["local_deleted"]:
                        conn.execute(
                            "UPDATE videos SET local_deleted = 0, updated_at = ? WHERE id = ?",
                            (now, existing["id"]),
                        )
                        conn.commit()
                        existing["local_deleted"] = 0
                    return existing

                # If file changed on disk while idle (new/error/paused), invalidate old upload session.
                file_changed = (
                    existing["size"] != size or abs(existing["mtime"] - mtime) > 1.0
                )
                if file_changed and status in (STATUS_NEW, STATUS_ERROR, STATUS_PAUSED):
                    conn.execute(
                        """
                        UPDATE videos
                        SET filename = ?, size = ?, mtime = ?,
                            bytes_uploaded = 0, upload_uri = NULL,
                            upload_uri_created_at = NULL, updated_at = ?
                        WHERE id = ?
                        """,
                        (filename, size, mtime, now, existing["id"]),
                    )
                    conn.commit()
                    updated = conn.execute(
                        "SELECT * FROM videos WHERE id = ?", (existing["id"],)
                    ).fetchone()
                    return dict(updated)

                return existing
            finally:
                conn.close()

    def get_video(self, video_id: int) -> dict[str, Any] | None:
        with self._lock:
            conn = _connect(self.db_path)
            try:
                row = conn.execute(
                    "SELECT * FROM videos WHERE id = ?", (video_id,)
                ).fetchone()
                return dict(row) if row else None
            finally:
                conn.close()

    def list_videos(self) -> list[dict[str, Any]]:
        with self._lock:
            conn = _connect(self.db_path)
            try:
                rows = conn.execute(
                    "SELECT * FROM videos ORDER BY mtime DESC, id DESC"
                ).fetchall()
                return [dict(r) for r in rows]
            finally:
                conn.close()

    def queue_videos(
        self, video_ids: list[int], privacy_status: str | None = None
    ) -> int:
        if not video_ids:
            return 0
        now = utc_now_iso()
        queued = 0
        with self._lock:
            conn = _connect(self.db_path)
            try:
                for vid in video_ids:
                    row = conn.execute(
                        "SELECT id, status FROM videos WHERE id = ?", (vid,)
                    ).fetchone()
                    if not row:
                        continue
                    if row["status"] not in (STATUS_NEW, STATUS_PAUSED, STATUS_ERROR):
                        continue
                    if privacy_status:
                        conn.execute(
                            """
                            UPDATE videos
                            SET status = ?, privacy_status = ?, error = NULL, updated_at = ?
                            WHERE id = ?
                            """,
                            (STATUS_QUEUED, privacy_status, now, vid),
                        )
                    else:
                        conn.execute(
                            """
                            UPDATE videos
                            SET status = ?, error = NULL, updated_at = ?
                            WHERE id = ?
                            """,
                            (STATUS_QUEUED, now, vid),
                        )
                    queued += 1
                conn.commit()
                return queued
            finally:
                conn.close()

    def unqueue_video(self, video_id: int) -> bool:
        now = utc_now_iso()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                row = conn.execute(
                    "SELECT status, bytes_uploaded FROM videos WHERE id = ?",
                    (video_id,),
                ).fetchone()
                if not row or row["status"] != STATUS_QUEUED:
                    return False
                next_status = STATUS_PAUSED if row["bytes_uploaded"] > 0 else STATUS_NEW
                conn.execute(
                    "UPDATE videos SET status = ?, updated_at = ? WHERE id = ?",
                    (next_status, now, video_id),
                )
                conn.commit()
                return True
            finally:
                conn.close()

    def dequeue_next(self) -> dict[str, Any] | None:
        """Atomically claim the next queued video and mark it uploading."""
        now = utc_now_iso()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                row = conn.execute(
                    """
                    SELECT * FROM videos
                    WHERE status = ?
                    ORDER BY updated_at ASC, id ASC
                    LIMIT 1
                    """,
                    (STATUS_QUEUED,),
                ).fetchone()
                if row is None:
                    return None
                conn.execute(
                    "UPDATE videos SET status = ?, error = NULL, updated_at = ? WHERE id = ?",
                    (STATUS_UPLOADING, now, row["id"]),
                )
                conn.commit()
                claimed = dict(row)
                claimed["status"] = STATUS_UPLOADING
                claimed["error"] = None
                claimed["updated_at"] = now
                return claimed
            finally:
                conn.close()

    def save_upload_session(self, video_id: int, upload_uri: str) -> None:
        now = utc_now_iso()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                conn.execute(
                    """
                    UPDATE videos
                    SET upload_uri = ?, upload_uri_created_at = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (upload_uri, now, now, video_id),
                )
                conn.commit()
            finally:
                conn.close()

    def update_progress(self, video_id: int, bytes_uploaded: int) -> None:
        now = utc_now_iso()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                conn.execute(
                    "UPDATE videos SET bytes_uploaded = ?, updated_at = ? WHERE id = ?",
                    (bytes_uploaded, now, video_id),
                )
                conn.commit()
            finally:
                conn.close()

    def mark_uploaded(self, video_id: int, youtube_id: str, total_size: int) -> None:
        now = utc_now_iso()
        pt_day = current_pt_day()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                conn.execute(
                    """
                    UPDATE videos
                    SET status = ?, youtube_id = ?, bytes_uploaded = ?,
                        upload_uri = NULL, upload_uri_created_at = NULL,
                        error = NULL, uploaded_at = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (STATUS_UPLOADED, youtube_id, total_size, now, now, video_id),
                )
                conn.execute(
                    """
                    INSERT INTO daily_quota (pt_day, uploads, units_used)
                    VALUES (?, 1, ?)
                    ON CONFLICT(pt_day) DO UPDATE SET
                        uploads = uploads + 1,
                        units_used = units_used + excluded.units_used
                    """,
                    (pt_day, UPLOAD_QUOTA_COST),
                )
                conn.commit()
            finally:
                conn.close()

    def mark_paused(
        self,
        video_id: int,
        bytes_uploaded: int | None = None,
        clear_session: bool = False,
        message: str | None = None,
    ) -> None:
        now = utc_now_iso()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                if clear_session:
                    conn.execute(
                        """
                        UPDATE videos
                        SET status = ?, bytes_uploaded = 0, upload_uri = NULL,
                            upload_uri_created_at = NULL, error = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (STATUS_PAUSED, message, now, video_id),
                    )
                elif bytes_uploaded is not None:
                    conn.execute(
                        """
                        UPDATE videos
                        SET status = ?, bytes_uploaded = ?, error = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (STATUS_PAUSED, bytes_uploaded, message, now, video_id),
                    )
                else:
                    conn.execute(
                        "UPDATE videos SET status = ?, error = ?, updated_at = ? WHERE id = ?",
                        (STATUS_PAUSED, message, now, video_id),
                    )
                conn.commit()
            finally:
                conn.close()

    def mark_error(
        self,
        video_id: int,
        error: str,
        clear_session: bool = False,
    ) -> None:
        now = utc_now_iso()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                if clear_session:
                    conn.execute(
                        """
                        UPDATE videos
                        SET status = ?, error = ?, bytes_uploaded = 0,
                            upload_uri = NULL, upload_uri_created_at = NULL,
                            updated_at = ?
                        WHERE id = ?
                        """,
                        (STATUS_ERROR, error, now, video_id),
                    )
                else:
                    conn.execute(
                        "UPDATE videos SET status = ?, error = ?, updated_at = ? WHERE id = ?",
                        (STATUS_ERROR, error, now, video_id),
                    )
                conn.commit()
            finally:
                conn.close()

    def requeue_from_uploading(self, video_id: int, message: str | None = None) -> None:
        """Put an uploading video back into queued (e.g., on quota pause)."""
        now = utc_now_iso()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                conn.execute(
                    "UPDATE videos SET status = ?, error = ?, updated_at = ? WHERE id = ?",
                    (STATUS_QUEUED, message, now, video_id),
                )
                conn.commit()
            finally:
                conn.close()

    def update_metadata(
        self,
        video_id: int,
        title: str | None = None,
        description: str | None = None,
        tags: str | None = None,
    ) -> dict[str, Any] | None:
        now = utc_now_iso()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                row = conn.execute(
                    "SELECT * FROM videos WHERE id = ?", (video_id,)
                ).fetchone()
                if not row:
                    return None
                new_title = title if title is not None else row["title"]
                new_desc = description if description is not None else row["description"]
                new_tags = tags if tags is not None else row["tags"]
                conn.execute(
                    """
                    UPDATE videos
                    SET title = ?, description = ?, tags = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (new_title, new_desc, new_tags, now, video_id),
                )
                conn.commit()
                updated = conn.execute(
                    "SELECT * FROM videos WHERE id = ?", (video_id,)
                ).fetchone()
                return dict(updated) if updated else None
            finally:
                conn.close()

    def update_title(self, video_id: int, title: str) -> bool:
        return self.update_metadata(video_id, title=title) is not None

    def mark_local_deleted(self, video_id: int) -> None:
        now = utc_now_iso()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                conn.execute(
                    "UPDATE videos SET local_deleted = 1, updated_at = ? WHERE id = ?",
                    (now, video_id),
                )
                conn.commit()
            finally:
                conn.close()

    def reset_interrupted_uploads(self) -> int:
        """On startup, move any stale 'uploading' rows to 'paused' so they can resume."""
        now = utc_now_iso()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                cur = conn.execute(
                    """
                    UPDATE videos
                    SET status = ?, updated_at = ?
                    WHERE status = ?
                    """,
                    (STATUS_PAUSED, now, STATUS_UPLOADING),
                )
                conn.commit()
                return cur.rowcount
            finally:
                conn.close()

    def seconds_until_rolling_upload_slot(
        self,
        now: datetime | None = None,
        window_hours: int = 24,
        fallback_seconds: int = 3600,
    ) -> int:
        """Estimate seconds until the oldest upload in the rolling 24h window ages out.

        Falls back to `fallback_seconds` (1h) when no local uploads exist in the window
        (e.g. videos were uploaded manually in YouTube Studio).
        """
        current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        cutoff = (current - timedelta(hours=window_hours)).isoformat()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                row = conn.execute(
                    """
                    SELECT MIN(uploaded_at) AS oldest
                    FROM videos
                    WHERE status = ? AND uploaded_at IS NOT NULL AND uploaded_at >= ?
                    """,
                    (STATUS_UPLOADED, cutoff),
                ).fetchone()
            finally:
                conn.close()

        oldest_raw = row["oldest"] if row else None
        if not oldest_raw:
            return fallback_seconds
        try:
            oldest_dt = datetime.fromisoformat(oldest_raw).astimezone(timezone.utc)
        except ValueError:
            return fallback_seconds

        unlock_at = oldest_dt + timedelta(hours=window_hours)
        wait_sec = int((unlock_at - current).total_seconds()) + 120
        return max(300, min(window_hours * 3600 + 120, wait_sec))

    def get_quota_info(self) -> dict[str, Any]:
        pt_day = current_pt_day()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                row = conn.execute(
                    "SELECT uploads, units_used FROM daily_quota WHERE pt_day = ?",
                    (pt_day,),
                ).fetchone()
                uploads = int(row["uploads"]) if row else 0
                units_used = int(row["units_used"]) if row else 0
                return {
                    "pt_day": pt_day,
                    "uploads_today": uploads,
                    "max_uploads_per_day": MAX_UPLOADS_PER_DAY,
                    "units_used": units_used,
                    "max_units_per_day": DAILY_QUOTA_UNITS,
                    "seconds_to_reset": seconds_until_pt_midnight(),
                }
            finally:
                conn.close()

    def get_stats(self) -> dict[str, Any]:
        with self._lock:
            conn = _connect(self.db_path)
            try:
                counts = {s: 0 for s in ALL_STATUSES}
                for row in conn.execute(
                    "SELECT status, COUNT(*) AS cnt FROM videos GROUP BY status"
                ):
                    if row["status"] in counts:
                        counts[row["status"]] = int(row["cnt"])
                freed = conn.execute(
                    "SELECT COALESCE(SUM(size), 0) AS total FROM videos WHERE local_deleted = 1"
                ).fetchone()["total"]
                uploaded_bytes = conn.execute(
                    "SELECT COALESCE(SUM(size), 0) AS total FROM videos WHERE status = ?",
                    (STATUS_UPLOADED,),
                ).fetchone()["total"]
                return {
                    "counts": counts,
                    "freed_bytes": int(freed),
                    "uploaded_bytes": int(uploaded_bytes),
                }
            finally:
                conn.close()

    def log_event(self, level: str, message: str, video_id: int | None = None) -> None:
        with self._lock:
            conn = _connect(self.db_path)
            try:
                conn.execute(
                    "INSERT INTO events (video_id, ts, level, message) VALUES (?, ?, ?, ?)",
                    (video_id, utc_now_iso(), level, message),
                )
                conn.commit()
            finally:
                conn.close()

    def recent_events(self, limit: int = 30) -> list[dict[str, Any]]:
        with self._lock:
            conn = _connect(self.db_path)
            try:
                rows = conn.execute(
                    "SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)
                ).fetchall()
                return [dict(r) for r in rows]
            finally:
                conn.close()
