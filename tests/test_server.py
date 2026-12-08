"""API integration tests for scanning, queueing, and safe local file deletion."""

import os
import time

from fastapi.testclient import TestClient

from ytexporter.auth import YouTubeAuth
from ytexporter.config import AppPaths, ConfigStore
from ytexporter.db import Database
from ytexporter.manager import UploadManager
from ytexporter.server import create_app


class FakeAuth(YouTubeAuth):
    def __init__(self, tmp_path):
        super().__init__(tmp_path / "secrets.json", tmp_path / "token.json")
        self.authed = True

    def status(self, fetch_channel: bool = False):
        return {
            "has_secrets": True,
            "authenticated": self.authed,
            "channel": {"id": "ch1", "title": "Archive Channel"} if self.authed else None,
            "error": None,
        }

    def get_access_token(self) -> str:
        return "test-token"


class FakeUploader:
    def upload(self, file_path, title, **kwargs):
        on_progress = kwargs.get("on_progress")
        size = file_path.stat().st_size
        if on_progress:
            on_progress(size, size, 10_000_000.0)
        return f"yt_{file_path.stem}"


def test_full_scan_upload_and_safe_delete_flow(tmp_path):
    paths = AppPaths.from_root(tmp_path / "app")
    cfg = ConfigStore(paths.config_file)
    db = Database(paths.db_file)
    auth = FakeAuth(tmp_path)
    manager = UploadManager(
        db=db,
        config_store=cfg,
        auth=auth,
        uploader_factory=lambda chunk_bytes: FakeUploader(),
    )
    app = create_app(paths=paths, db=db, config_store=cfg, auth=auth, manager=manager)

    videos_dir = tmp_path / "videos"
    videos_dir.mkdir()
    clip = videos_dir / "session_01.mp4"
    clip.write_bytes(b"video-bytes" * 200)
    old_t = time.time() - 600
    os.utime(clip, (old_t, old_t))

    try:
        with TestClient(app) as client:
            # 1. Scan folder
            r = client.post("/api/scan", json={"folder": str(videos_dir)})
            assert r.status_code == 200
            vids = r.json()["videos"]
            assert len(vids) == 1
            vid_id = vids[0]["id"]
            assert vids[0]["status"] == "new"

            # 2. Update metadata (title, description, tags)
            m = client.post(
                f"/api/videos/{vid_id}/metadata",
                json={
                    "title": "Session 01 Highlight",
                    "description": "Recorded in 4K60",
                    "tags": "archive, gameplay, uncut",
                },
            )
            assert m.status_code == 200
            assert m.json()["title"] == "Session 01 Highlight"
            assert m.json()["description"] == "Recorded in 4K60"
            assert m.json()["tags"] == "archive, gameplay, uncut"

            # 3. Deleting before upload must be rejected!
            del_early = client.post(f"/api/videos/{vid_id}/delete-local")
            assert del_early.status_code == 400
            assert clip.exists()

            # 3. Enqueue and wait for upload to complete
            q = client.post("/api/queue", json={"video_ids": [vid_id]})
            assert q.status_code == 200
            assert q.json()["queued"] == 1

            deadline = time.time() + 5.0
            uploaded_row = None
            while time.time() < deadline:
                v_resp = client.get("/api/videos").json()["videos"][0]
                if v_resp["status"] == "uploaded":
                    uploaded_row = v_resp
                    break
                time.sleep(0.05)

            assert uploaded_row is not None
            assert uploaded_row["youtube_id"] == "yt_session_01"

            # 4. Now deleting local file succeeds and frees disk space
            del_ok = client.post(f"/api/videos/{vid_id}/delete-local")
            assert del_ok.status_code == 200
            assert not clip.exists()
            assert del_ok.json()["freed_bytes"] == len(b"video-bytes" * 200)
    finally:
        manager.shutdown()
