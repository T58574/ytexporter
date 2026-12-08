"""Folder scanner with safe detection of actively recorded video files."""

from __future__ import annotations

import os
import re
import time
from pathlib import Path
from typing import Any

from ytexporter.db import Database

VIDEO_EXTENSIONS = frozenset(
    {".mp4", ".mkv", ".mov", ".avi", ".webm", ".flv", ".wmv", ".ts", ".m4v"}
)
MAX_TITLE_LEN = 100
RECORDING_GRACE_SECONDS = 10.0


def sanitize_title(raw_name: str) -> str:
    """Clean filename stem to satisfy YouTube title constraints (<=100 chars, no < or >)."""
    cleaned = raw_name.replace("<", "").replace(">", "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return "Untitled video"
    if len(cleaned) > MAX_TITLE_LEN:
        cleaned = cleaned[:MAX_TITLE_LEN].rstrip()
    return cleaned


def is_file_busy(path: Path, mtime: float | None = None, now: float | None = None) -> bool:
    """Heuristic check: True if file was modified very recently or cannot be exclusively opened."""
    current = now if now is not None else time.time()
    file_mtime = mtime if mtime is not None else path.stat().st_mtime
    if current - file_mtime < RECORDING_GRACE_SECONDS:
        return True
    # On Windows, opening a file that Radeon ReLive / OBS is actively writing with r+b
    # or exclusive access often fails with PermissionError.
    if os.name == "nt":
        try:
            with open(path, "r+b"):
                pass
        except PermissionError:
            return True
        except OSError:
            pass
    return False


def scan_folder(
    folder: Path,
    db: Database,
    recursive: bool = True,
    now: float | None = None,
) -> list[dict[str, Any]]:
    """Scan a directory for videos, sync with SQLite, and return enriched rows."""
    root = Path(folder).expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"Папка не найдена: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Указан файл вместо папки: {root}")

    iterator = root.rglob("*") if recursive else root.iterdir()
    discovered: list[dict[str, Any]] = []
    seen_paths: set[str] = set()

    for entry in iterator:
        try:
            if not entry.is_file():
                continue
            if entry.suffix.lower() not in VIDEO_EXTENSIONS:
                continue
            stat = entry.stat()
        except OSError:
            continue

        resolved = str(entry.resolve())
        seen_paths.add(resolved)
        row = db.upsert_scanned_file(
            path=resolved,
            filename=entry.name,
            title=sanitize_title(entry.stem),
            size=stat.st_size,
            mtime=stat.st_mtime,
        )
        row["exists_on_disk"] = True
        row["is_recording"] = is_file_busy(entry, mtime=stat.st_mtime, now=now)
        try:
            row["rel_path"] = str(entry.resolve().relative_to(root))
        except ValueError:
            row["rel_path"] = entry.name
        discovered.append(row)

    # Also include already uploaded/deleted records that belong to this folder
    # so the user can see their archive history inside the scanned folder.
    folder_prefix = str(root) + os.sep
    for existing in db.list_videos():
        if existing["path"] in seen_paths:
            continue
        if existing["path"].startswith(folder_prefix):
            p = Path(existing["path"])
            exists = p.exists()
            existing["exists_on_disk"] = exists
            existing["is_recording"] = False
            try:
                existing["rel_path"] = str(p.relative_to(root))
            except ValueError:
                existing["rel_path"] = existing["filename"]
            discovered.append(existing)

    discovered.sort(key=lambda r: (r["mtime"], r["id"]), reverse=True)
    return discovered
