"""Tests for folder scanner, title sanitization, and active recording detection."""

import os
import time

from ytexporter.db import Database
from ytexporter.scanner import sanitize_title, scan_folder


def test_sanitize_title_limits_and_strips_brackets():
    assert sanitize_title("  <Game>   Recording  ") == "Game Recording"
    assert sanitize_title("<>") == "Untitled video"
    long_name = "A" * 150
    assert len(sanitize_title(long_name)) == 100


def test_scan_folder_detects_recording_and_keeps_archive_history(tmp_path):
    db = Database(tmp_path / "test.db")
    videos_dir = tmp_path / "captures"
    videos_dir.mkdir()
    sub = videos_dir / "game"
    sub.mkdir()

    old_file = videos_dir / "old_clip.mp4"
    old_file.write_bytes(b"0" * 1024)
    old_time = time.time() - 3600
    os.utime(old_file, (old_time, old_time))

    fresh_file = sub / "recording_now.mkv"
    fresh_file.write_bytes(b"1" * 2048)

    ignored = videos_dir / "notes.txt"
    ignored.write_text("not a video", encoding="utf-8")

    rows = scan_folder(videos_dir, db, recursive=True)
    by_name = {r["filename"]: r for r in rows}

    assert set(by_name.keys()) == {"old_clip.mp4", "recording_now.mkv"}
    assert by_name["old_clip.mp4"]["is_recording"] is False
    assert by_name["recording_now.mkv"]["is_recording"] is True

    # Mark old_clip uploaded and remove it from disk -> still visible in history.
    db.mark_uploaded(by_name["old_clip.mp4"]["id"], "yt_old", 1024)
    old_file.unlink()
    db.mark_local_deleted(by_name["old_clip.mp4"]["id"])

    rows_after = scan_folder(videos_dir, db, recursive=True)
    by_name_after = {r["filename"]: r for r in rows_after}
    assert by_name_after["old_clip.mp4"]["status"] == "uploaded"
    assert by_name_after["old_clip.mp4"]["exists_on_disk"] is False
    assert by_name_after["old_clip.mp4"]["local_deleted"] == 1
