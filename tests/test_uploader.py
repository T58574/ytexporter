"""Tests for Google Resumable Upload protocol handling (chunking, resume, pause, quota)."""

import json
import threading

import httpx
import pytest

from ytexporter.uploader import (
    QuotaExceededError,
    ResumableUploader,
    UploadLimitExceededError,
    UploadPaused,
)


def test_chunked_upload_and_resume_from_saved_uri(tmp_path):
    chunk_size = 256 * 1024  # 256 KiB
    payload = b"A" * chunk_size + b"B" * chunk_size + b"C" * 1000
    video_file = tmp_path / "movie.mp4"
    video_file.write_bytes(payload)

    received = bytearray()
    session_uri = "https://upload.example/resumable/abc"

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            return httpx.Response(200, headers={"Location": session_uri})

        assert str(request.url) == session_uri
        cr = request.headers["Content-Range"]
        if cr.startswith("bytes */"):
            if not received:
                return httpx.Response(308)
            return httpx.Response(308, headers={"Range": f"bytes=0-{len(received) - 1}"})

        # Parse "bytes start-end/total"
        byte_range = cr.split(" ")[1].split("/")[0]
        start, end = [int(x) for x in byte_range.split("-")]
        assert start == len(received)
        received.extend(request.content)
        if len(received) < len(payload):
            return httpx.Response(308, headers={"Range": f"bytes=0-{len(received) - 1}"})
        return httpx.Response(200, json={"id": "yt_final_42"})

    transport = httpx.MockTransport(handler)
    uploader = ResumableUploader(
        get_token=lambda: "fake-token",
        chunk_size=chunk_size,
        client_factory=lambda: httpx.Client(transport=transport),
    )

    # First run: pause right after the first chunk completes.
    cancel = threading.Event()
    saved_uri = []

    def on_progress(uploaded, total, speed):
        if uploaded >= chunk_size:
            cancel.set()

    with pytest.raises(UploadPaused) as exc_info:
        uploader.upload(
            video_file,
            title="Movie",
            cancel_event=cancel,
            on_session=saved_uri.append,
            on_progress=on_progress,
        )

    assert saved_uri == [session_uri]
    assert exc_info.value.bytes_uploaded == chunk_size
    assert len(received) == chunk_size

    # Second run: resume from saved_uri and finish the remaining chunks.
    yt_id = uploader.upload(
        video_file,
        title="Movie",
        existing_uri=session_uri,
    )
    assert yt_id == "yt_final_42"
    assert bytes(received) == payload


def test_quota_exceeded_raises_specific_error(tmp_path):
    video_file = tmp_path / "clip.mp4"
    video_file.write_bytes(b"x" * 1024)

    def handler(request: httpx.Request) -> httpx.Response:
        body = {
            "error": {
                "code": 403,
                "message": "The request cannot be completed because you have exceeded your quota.",
                "errors": [{"reason": "quotaExceeded"}],
            }
        }
        return httpx.Response(403, content=json.dumps(body).encode("utf-8"))

    uploader = ResumableUploader(
        get_token=lambda: "fake-token",
        client_factory=lambda: httpx.Client(transport=httpx.MockTransport(handler)),
    )
    with pytest.raises(QuotaExceededError) as exc_info:
        uploader.upload(video_file, title="Clip")
    assert not isinstance(exc_info.value, UploadLimitExceededError)


@pytest.mark.parametrize("status_code", [400, 403])
def test_upload_limit_exceeded_raises_channel_limit_error(tmp_path, status_code):
    video_file = tmp_path / "clip2.mp4"
    video_file.write_bytes(b"y" * 1024)

    def handler(request: httpx.Request) -> httpx.Response:
        body = {
            "error": {
                "code": status_code,
                "message": "The user has exceeded the number of videos they may upload.",
                "errors": [{"reason": "uploadLimitExceeded"}],
            }
        }
        return httpx.Response(status_code, content=json.dumps(body).encode("utf-8"))

    uploader = ResumableUploader(
        get_token=lambda: "fake-token",
        client_factory=lambda: httpx.Client(transport=httpx.MockTransport(handler)),
    )
    with pytest.raises(UploadLimitExceededError):
        uploader.upload(video_file, title="Clip 2")
