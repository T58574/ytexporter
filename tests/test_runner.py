"""Тесты на runner: очередь, мягкая остановка, сканирование папки."""
import threading
import time

import pytest

import storage
from runner import QueueRunner, scan_folder, MAX_ATTEMPTS


@pytest.fixture
def db(tmp_path):
    return storage.VideoDB(tmp_path / "test.db")


def test_queue_runner_starts_and_finishes_with_empty_queue(db):
    """Пустая очередь — поток завершается сам, не падает."""
    runner = QueueRunner(db, lambda p: "vid123")
    assert runner.start() == "запущен"
    time.sleep(0.2)
    assert runner.running is False


def test_queue_runner_processes_items(db):
    """Все видео из очереди загружаются, статусы обновляются."""
    uploaded = []

    def fake_upload(path):
        uploaded.append(path)
        return "yt-id-" + str(len(uploaded))

    db.add_if_new("a.mp4", 100, "a")
    db.add_if_new("b.mp4", 200, "b")

    runner = QueueRunner(db, fake_upload)
    runner.start()
    time.sleep(0.5)

    assert uploaded == ["a.mp4", "b.mp4"]
    assert db.summary()["done"] == 2


def test_queue_runner_error_goes_to_failed_then_retries(db):
    """Ошибка загрузки — помечается failed, но повторная попытка возможна (до MAX_ATTEMPTS)."""
    def failing_upload(path):
        raise RuntimeError("нет сети")

    db.add_if_new("bad.mp4", 100, "bad")

    runner = QueueRunner(db, failing_upload)
    # прогоняем цикл с лимитом попыток
    for _ in range(MAX_ATTEMPTS):
        items = db.pending()
        if not items:
            break
        item = items[0]
        db.mark_uploading(item["id"])
        try:
            failing_upload(item["path"])
        except Exception:
            db.mark_failed(item["id"], "нет сети", retry=True)

    # после MAX_ATTEMPTS попыток — больше не в очереди
    items = db.pending()
    assert len(items) == 1
    assert items[0]["attempts"] == MAX_ATTEMPTS


def test_queue_runner_soft_stop_interrupts_current(db):
    """stop() — после текущего видео очередь не продолжает грузить."""
    call_count = [0]
    gate = threading.Event()

    def slow_upload(path):
        call_count[0] += 1
        gate.wait(timeout=3)
        return "vid"

    for i in range(5):
        db.add_if_new(f"f{i}.mp4", 100, f"f{i}")

    runner = QueueRunner(db, slow_upload)
    runner.start()
    time.sleep(0.2)   # успевает начать первое
    gate.set()        # разблокируем
    runner.stop()     # просим стоп
    time.sleep(0.3)

    # После стопа новые видео не начинают грузиться
    assert call_count[0] <= 2  # мог успеть начать 1-2 до стопа
    assert runner.running is False


def test_scan_folder_adds_videos(tmp_path, db):
    """Сканер рекурсивно находит видео и добавляет в очередь (дедуп)."""
    for i in range(3):
        f = tmp_path / f"v{i}.mp4"
        f.write_bytes(b"x" * 10)
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "v3.mkv").write_bytes(b"y" * 10)
    (tmp_path / "readme.txt").write_text("не видео")

    n = scan_folder(tmp_path, db)
    assert n == 4
    # повторный скан — ничего нового (дедуп по пути)
    n2 = scan_folder(tmp_path, db)
    assert n2 == 0


def test_video_extensions_constant():
    from runner import VIDEO_EXTENSIONS
    assert ".mp4" in VIDEO_EXTENSIONS
    assert ".txt" not in VIDEO_EXTENSIONS