"""SQLite-хранилище: очередь видео, статусы, счётчики, журнал.

Единственный модуль, который знает про БД. Все пути — относительные
(папка проекта), чтобы тесты могли использовать временную папку.
"""
import sqlite3
import threading
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

# Статусы очереди:
#   pending  — ждёт в очереди (ручной запуск/остановка)
#   uploading — прямо сейчас грузится
#   done     — загружено (в БД хранится video_id)
#   failed   — ошибка загрузки (попытка не исчерпана / лимит)
STATUS_PENDING = "pending"
STATUS_UPLOADING = "uploading"
STATUS_DONE = "done"
STATUS_FAILED = "failed"
STATUS_SKIPPED = "skipped"

VALID_STATUSES = (STATUS_PENDING, STATUS_UPLOADING, STATUS_DONE, STATUS_FAILED, STATUS_SKIPPED)


def _connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=30)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.row_factory = sqlite3.Row
    return conn


class VideoDB:
    """Тонкая обёртка над SQLite. Все операции — через метод с блокировкой."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self._lock = threading.RLock()
        self._init_schema()

    def _init_schema(self):
        with self._lock:
            conn = _connect(self.db_path)
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS videos (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        path TEXT NOT NULL UNIQUE,
                        size INTEGER,
                        title TEXT,
                        status TEXT NOT NULL DEFAULT 'pending',
                        attempts INTEGER NOT NULL DEFAULT 0,
                        error TEXT,
                        video_id TEXT,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_videos_status ON videos(status);
                    CREATE TABLE IF NOT EXISTS events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        video_id INTEGER,
                        ts TEXT NOT NULL,
                        kind TEXT NOT NULL,
                        message TEXT
                    );
                    CREATE TABLE IF NOT EXISTS daily_counters (
                        day TEXT PRIMARY KEY,
                        uploads INTEGER NOT NULL DEFAULT 0
                    );
                    """
                )
                conn.commit()
            finally:
                conn.close()

    # --- очереди ---

    def add_if_new(self, path: str, size: int, title: str = "") -> str:
        """Добавляет видео в очередь, если его ещё нет (дедуп по пути).
        Возвращает 'added' или 'exists'."""
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            conn = _connect(self.db_path)
            try:
                row = conn.execute(
                    "SELECT id, status, video_id FROM videos WHERE path = ?", (path,)
                ).fetchone()
                if row is not None:
                    return "exists"
                conn.execute(
                    "INSERT INTO videos (path, size, title, status, created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (path, size, title, STATUS_PENDING, now, now),
                )
                conn.commit()
                return "added"
            finally:
                conn.close()

    def pending(self) -> list[dict]:
        """Список видео в очереди (pending + failed), по дате добавления."""
        with self._lock:
            conn = _connect(self.db_path)
            try:
                rows = conn.execute(
                    "SELECT * FROM videos WHERE status IN (?, ?) ORDER BY created_at",
                    (STATUS_PENDING, STATUS_FAILED),
                ).fetchall()
                return [dict(r) for r in rows]
            finally:
                conn.close()

    def mark_uploading(self, vid_id: int):
        with self._lock:
            conn = _connect(self.db_path)
            try:
                conn.execute(
                    "UPDATE videos SET status = ?, updated_at = ? WHERE id = ?",
                    (STATUS_UPLOADING, datetime.now(timezone.utc).isoformat(), vid_id),
                )
                conn.commit()
            finally:
                conn.close()

    def mark_done(self, vid_id: int, video_id: str):
        with self._lock:
            conn = _connect(self.db_path)
            try:
                conn.execute(
                    "UPDATE videos SET status = ?, video_id = ?, error = NULL,"
                    " updated_at = ? WHERE id = ?",
                    (STATUS_DONE, video_id, datetime.now(timezone.utc).isoformat(), vid_id),
                )
                conn.commit()
                self._bump_uploads(conn)
                conn.commit()
            finally:
                conn.close()

    def mark_failed(self, vid_id: int, error: str, retry: bool = False):
        with self._lock:
            conn = _connect(self.db_path)
            try:
                if retry:
                    conn.execute(
                        "UPDATE videos SET status = ?, error = ?,"
                        " attempts = attempts + 1, updated_at = ? WHERE id = ?",
                        (STATUS_PENDING, error, datetime.now(timezone.utc).isoformat(), vid_id),
                    )
                else:
                    conn.execute(
                        "UPDATE videos SET status = ?, error = ?,"
                        " attempts = attempts + 1, updated_at = ? WHERE id = ?",
                        (STATUS_FAILED, error, datetime.now(timezone.utc).isoformat(), vid_id),
                    )
                conn.commit()
            finally:
                conn.close()

    def mark_skipped(self, vid_id: int, reason: str = ""):
        """Помечает видео как пропущенное (исчерпаны попытки)."""
        with self._lock:
            conn = _connect(self.db_path)
            try:
                conn.execute(
                    "UPDATE videos SET status = ?, error = ?, updated_at = ? WHERE id = ?",
                    (STATUS_SKIPPED, reason, datetime.now(timezone.utc).isoformat(), vid_id),
                )
                conn.commit()
            finally:
                conn.close()

    def _bump_uploads(self, conn: sqlite3.Connection):
        """Счётчик успешных загрузок за сегодня (сброс в полночь по PT)."""
        day = date.today().isoformat()
        conn.execute(
            "INSERT OR REPLACE INTO daily_counters (day, uploads) VALUES (?, COALESCE((SELECT uploads FROM daily_counters WHERE day = ?), 0) + 1)",
            (day, day),
        )

    # --- сводка для UI ---

    def summary(self) -> dict:
        with self._lock:
            conn = _connect(self.db_path)
            try:
                counts = {
                    s: conn.execute(
                        "SELECT COUNT(*) FROM videos WHERE status = ?", (s,)
                    ).fetchone()[0]
                    for s in VALID_STATUSES
                }
                uploads_today = conn.execute(
                    "SELECT uploads FROM daily_counters WHERE day = ?",
                    (date.today().isoformat(),),
                ).fetchone()
                return {
                    "pending": counts[STATUS_PENDING],
                    "uploading": counts[STATUS_UPLOADING],
                    "done": counts[STATUS_DONE],
                    "failed": counts[STATUS_FAILED],
                    "skipped": counts[STATUS_SKIPPED],
                    "uploads_today": uploads_today["uploads"] if uploads_today else 0,
                }
            finally:
                conn.close()

    def recent(self, limit: int = 20) -> list[dict]:
        """Последние события (для журнала в UI)."""
        with self._lock:
            conn = _connect(self.db_path)
            try:
                rows = conn.execute(
                    "SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)
                ).fetchall()
                return [dict(r) for r in rows]
            finally:
                conn.close()

    def log_event(self, video_id: int | None, kind: str, message: str = ""):
        with self._lock:
            conn = _connect(self.db_path)
            try:
                conn.execute(
                    "INSERT INTO events (video_id, ts, kind, message) VALUES (?, ?, ?, ?)",
                    (video_id, datetime.now(timezone.utc).isoformat(), kind, message),
                )
                conn.commit()
            finally:
                conn.close()

    def get_current_uploading(self) -> dict | None:
        with self._lock:
            conn = _connect(self.db_path)
            try:
                row = conn.execute(
                    "SELECT * FROM videos WHERE status = ? LIMIT 1", (STATUS_UPLOADING,)
                ).fetchone()
                return dict(row) if row else None
            finally:
                conn.close()

    def reset_uploading_to_pending(self):
        """После перезапуска приложения: всё 'uploading' -> 'pending'."""
        with self._lock:
            conn = _connect(self.db_path)
            try:
                conn.execute(
                    "UPDATE videos SET status = ?, updated_at = ? WHERE status = ?",
                    (STATUS_PENDING, datetime.now(timezone.utc).isoformat(), STATUS_UPLOADING),
                )
                conn.commit()
            finally:
                conn.close()