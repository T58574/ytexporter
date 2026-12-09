"""Tests for SQLite Database, resumable session state, and PT quota accounting."""

from datetime import datetime, timedelta, timezone

from ytexporter.db import (
    STATUS_NEW,
    STATUS_PAUSED,
    STATUS_QUEUED,
    STATUS_UPLOADED,
    STATUS_UPLOADING,
    Database,
    current_pt_day,
    seconds_until_pt_midnight,
)


def test_upsert_preserves_uploaded_state(tmp_path):
    db = Database(tmp_path / "test.db")
    row = db.upsert_scanned_file("/v/a.mp4", "a.mp4", "a", 1024, 100.0)
    assert row["status"] == STATUS_NEW

    db.queue_videos([row["id"]])
    claimed = db.dequeue_next()
    assert claimed is not None and claimed["status"] == STATUS_UPLOADING

    db.mark_uploaded(row["id"], "yt123", 1024)
    # Re-scanning the same file must never reset uploaded status back to new.
    again = db.upsert_scanned_file("/v/a.mp4", "a.mp4", "a", 1024, 100.0)
    assert again["status"] == STATUS_UPLOADED
    assert again["youtube_id"] == "yt123"


def test_dequeue_is_atomic_and_respects_order(tmp_path):
    db = Database(tmp_path / "test.db")
    r1 = db.upsert_scanned_file("/v/1.mp4", "1.mp4", "1", 100, 10.0)
    r2 = db.upsert_scanned_file("/v/2.mp4", "2.mp4", "2", 200, 20.0)
    db.queue_videos([r1["id"], r2["id"]])

    c1 = db.dequeue_next()
    c2 = db.dequeue_next()
    c3 = db.dequeue_next()
    assert {c1["id"], c2["id"]} == {r1["id"], r2["id"]}
    assert c3 is None


def test_interrupted_uploads_move_to_paused_keeping_session(tmp_path):
    db = Database(tmp_path / "test.db")
    row = db.upsert_scanned_file("/v/big.mp4", "big.mp4", "big", 10_000, 50.0)
    db.queue_videos([row["id"]])
    db.dequeue_next()
    db.save_upload_session(row["id"], "https://upload.example/session-1")
    db.update_progress(row["id"], 4096)

    count = db.reset_interrupted_uploads()
    assert count == 1
    restored = db.get_video(row["id"])
    assert restored["status"] == STATUS_PAUSED
    assert restored["upload_uri"] == "https://upload.example/session-1"
    assert restored["bytes_uploaded"] == 4096


def test_quota_and_pt_day_helpers(tmp_path):
    db = Database(tmp_path / "test.db")
    row = db.upsert_scanned_file("/v/q.mp4", "q.mp4", "q", 500, 10.0)
    db.mark_uploaded(row["id"], "yt999", 500)

    q = db.get_quota_info()
    assert q["uploads_today"] == 1
    assert q["units_used"] == 1600
    assert q["max_uploads_per_day"] == 6
    assert 0 <= q["seconds_to_reset"] <= 86400

    # Verify PT timezone conversion (2026-07-01 05:00 UTC is still 2026-06-30 22:00 PDT).
    utc_dt = datetime(2026, 7, 1, 5, 0, 0, tzinfo=timezone.utc)
    assert current_pt_day(utc_dt) == "2026-06-30"
    assert seconds_until_pt_midnight(utc_dt) == 2 * 3600


def test_unqueue_returns_to_paused_if_partial_progress(tmp_path):
    db = Database(tmp_path / "test.db")
    row = db.upsert_scanned_file("/v/p.mp4", "p.mp4", "p", 5000, 10.0)
    db.update_progress(row["id"], 1024)
    db.queue_videos([row["id"]])
    assert db.get_video(row["id"])["status"] == STATUS_QUEUED
    assert db.unqueue_video(row["id"]) is True
    assert db.get_video(row["id"])["status"] == STATUS_PAUSED


def test_rolling_upload_slot_wait_calculation(tmp_path):
    db = Database(tmp_path / "test.db")
    now = datetime(2026, 12, 9, 12, 0, 0, tzinfo=timezone.utc)

    # No uploads recorded locally -> fallback to 1 hour retry.
    assert db.seconds_until_rolling_upload_slot(now=now) == 3600

    # Record an upload 10 hours ago -> oldest slot unlocks in 14h + 120s buffer.
    row = db.upsert_scanned_file("/v/r1.mp4", "r1.mp4", "r1", 100, 1.0)
    db.mark_uploaded(row["id"], "yt_r1", 100)
    import sqlite3

    ten_hours_ago = (now - timedelta(hours=10)).isoformat()
    with sqlite3.connect(db.db_path) as conn:
        conn.execute(
            "UPDATE videos SET uploaded_at = ? WHERE id = ?",
            (ten_hours_ago, row["id"]),
        )
        conn.commit()

    wait = db.seconds_until_rolling_upload_slot(now=now)
    assert wait == 14 * 3600 + 120
