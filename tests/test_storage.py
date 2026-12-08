"""Тесты для storage и базовой логики очереди.

Запуск: .venv\\Scripts\\python -m pytest tests/ -v
"""
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pytest

import storage
from storage import VideoDB


@pytest.fixture
def db():
    """БД в отдельном временном файле — чистый тест каждый раз."""
    with tempfile.TemporaryDirectory() as tmp:
        yield VideoDB(Path(tmp) / "test.db")


class TestVideoDB:
    """Базовые операции с БД."""

    def test_add_if_new(self, db: VideoDB):
        """Дедуп: второй вызов с тем же путём возвращает 'exists'."""
        assert db.add_if_new("C:/video.mp4", 100, "My Video") == "added"
        assert db.add_if_new("C:/video.mp4", 100, "My Video") == "exists"

    def test_pending_empty(self, db: VideoDB):
        assert db.pending() == []

    def test_pending_has_items(self, db: VideoDB):
        db.add_if_new("C:/video1.mp4", 100)
        db.add_if_new("C:/video2.mp4", 200)
        assert len(db.pending()) == 2

    def test_mark_uploading_done(self, db: VideoDB):
        db.add_if_new("C:/video.mp4", 100)
        row = db.pending()[0]
        db.mark_uploading(row["id"])
        assert db.get_current_uploading() is not None
        assert db.get_current_uploading()["status"] == "uploading"

    def test_mark_done(self, db: VideoDB):
        db.add_if_new("C:/video.mp4", 100)
        row = db.pending()[0]
        db.mark_uploading(row["id"])
        db.mark_done(row["id"], "yt_video_id_123")
        assert db.get_current_uploading() is None
        assert db.pending() == []  # больше не в очереди

    def test_mark_failed_retry(self, db: VideoDB):
        db.add_if_new("C:/video.mp4", 100)
        row = db.pending()[0]
        db.mark_uploading(row["id"])
        db.mark_failed(row["id"], "HTTP 500", retry=True)
        # после повторной попытки он снова в очереди
        assert len(db.pending()) == 1

    def test_mark_failed_no_retry(self, db: VideoDB):
        db.add_if_new("C:/video.mp4", 100)
        row = db.pending()[0]
        db.mark_uploading(row["id"])
        db.mark_failed(row["id"], "HTTP 403", retry=False)
        # без повторной попытки он не в очереди (статус failed)
        # но запись есть в БД со статусом failed
        conn = sqlite3.connect(db.db_path)
        row = conn.execute(
            "SELECT status, attempts FROM videos WHERE path = 'C:/video.mp4'"
        ).fetchone()
        assert row is not None
        assert row[0] == "failed"
        assert row[1] == 1
        conn.close()

    def test_summary_counts(self, db: VideoDB):
        db.add_if_new("C:/v1.mp4", 100)
        db.add_if_new("C:/v2.mp4", 200)
        db.add_if_new("C:/v3.mp4", 300)
        row = db.pending()[0]
        db.mark_uploading(row["id"])
        row = db.pending()[1]
        db.mark_uploading(row["id"])
        db.mark_done(row["id"], "yt_id")
        summary = db.summary()
        # v2 -> uploading, v3 -> done. v1 остался pending.
        assert summary["pending"] == 1
        assert summary["uploading"] == 1
        assert summary["done"] == 1
        assert summary["uploads_today"] == 1

    def test_reset_uploading_to_pending(self, db: VideoDB):
        """После перезапуска приложения зависшие 'uploading' -> 'pending'."""
        db.add_if_new("C:/v1.mp4", 100)
        row = db.pending()[0]
        db.mark_uploading(row["id"])
        db.reset_uploading_to_pending()
        assert db.get_current_uploading() is None
        assert len(db.pending()) == 1

    def test_log_and_recent(self, db: VideoDB):
        db.log_event(None, "test", "hello")
        assert len(db.recent()) == 1
        assert db.recent()[0]["kind"] == "test"