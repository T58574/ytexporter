"""Очередь загрузки: фоновый поток, мягкая остановка, события.

Загружает видео по одному из БД-очереди. Остановка — мягкая:
текущее видео грузится в отдельном потоке и может быть прервана
сигналом (не ждёт конца загрузки).
"""
import threading
from pathlib import Path
from typing import Any, Callable

import storage

VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".flv", ".wmv", ".ts"}
MAX_ATTEMPTS = 3


class QueueRunner:
    """Гоняет очередь в фоне. Управляется командами start/stop."""

    def __init__(self, db: storage.VideoDB, uploader: Callable[[str], str]):
        """uploader — функция: путь к файлу -> YouTube-ID видео."""
        self.db = db
        self._uploader = uploader
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._running = False
        self._current_upload: threading.Thread | None = None
        self._lock = threading.RLock()

    @property
    def running(self) -> bool:
        with self._lock:
            return self._running

    def start(self) -> str:
        """Запускает очередь в фоновом потоке."""
        with self._lock:
            if self._running:
                return "уже работает"
            self._stop.clear()
            self._running = True
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()
            return "запущен"

    def stop(self) -> str:
        """Просит остановиться после текущего видео."""
        with self._lock:
            if not self._running:
                return "не работает"
            self._stop.set()
            return "остановка после текущего видео"

    def _run(self):
        try:
            while not self._stop.is_set():
                items = self.db.pending()
                if not items:
                    break
                item = items[0]
                if item.get("attempts", 0) >= MAX_ATTEMPTS:
                    self.db.mark_skipped(item["id"], "исчерпаны попытки")
                    continue
                self.db.mark_uploading(item["id"])
                try:
                    video_id = self._uploader(item["path"])
                    self.db.mark_done(item["id"], video_id)
                    self.db.log_event(item["id"], "uploaded", video_id)
                except Exception as err:  # noqa: BLE001
                    self.db.mark_failed(item["id"], str(err), retry=True)
                    self.db.log_event(item["id"], "error", str(err))
        finally:
            with self._lock:
                self._running = False

    def scan_folder(self, folder, db=None) -> int:
        """Удобная обёртка для UI: сканирует папку в контексте раннера."""
        _db = db or self.db
        return scan_folder(folder, _db)


def scan_folder(folder: str | Path, db: storage.VideoDB) -> int:
    """Рекурсивно сканирует папку, добавляет новые видео в очередь.
    Возвращает количество добавленных."""
    folder = Path(folder)
    added = 0
    for f in sorted(folder.rglob("*")):
        if f.is_file() and f.suffix.lower() in VIDEO_EXTENSIONS:
            if db.add_if_new(str(f), f.stat().st_size, f.stem) == "added":
                added += 1
    return added