"""YouTube Uploader — консольный интерфейс.
Запуск: python main.py (или ярлык на рабочем столе)
"""
import os
import sys
import time
import threading
import uploader
from pathlib import Path

# --- Конфигурация ---
APP_DIR = Path(__file__).parent
CLIENT_SECRETS = APP_DIR / "client_secrets.json"
TOKEN_FILE = APP_DIR / "token.json"
DB_FILE = APP_DIR / "yt_uploader.db"
LOG_FILE = APP_DIR / "uploader.log"
WATCH_FOLDER = Path(r"C:\Users\user\Videos\Radeon ReLive")

_yt_service = None


def _get_youtube():
    """Ленивая инициализация YouTube API (один раз за сессию)."""
    global _yt_service
    if _yt_service is None:
        import uploader
        _yt_service = uploader.get_authenticated_service(CLIENT_SECRETS, TOKEN_FILE)
    return _yt_service


def upload_fn(path):
    """Загружает одно видео: заголовок — имя файла, приватка."""
    p = Path(path)
    return uploader.upload_video(
        _get_youtube(), path,
        title=p.stem,
        description=p.stem,
        privacy_status="private",
    )


def _status(db, runner):
    s = db.summary()
    print(f"\n  В очереди (pending):  {s['pending']}")
    print(f"  Загружается сейчас:   {s['uploading']}")
    print(f"  Загружено (done):     {s['done']}")
    print(f"  Ошибки (failed):      {s['failed']}")
    print(f"  Пропущено (skipped):  {s['skipped']}")
    print(f"  Загрузок за сегодня:  {s['uploads_today']}")
    print(f"  Приватка:             все видео грузятся в приватке")
    print()
    print("  Очередь (до 10):")
    for v in db.pending()[:10]:
        print(f"    [{v['status']}] {Path(v['path']).name} — {v.get('attempts',0)} попыт." + (f" | ошибка: {v['error'][:40]}" if v.get('error') else ""))
    print()


def _retry_skipped(db, runner):
    """Сбрасывает skipped обратно в pending с нулём попыток."""
    conn = sqlite3.connect(str(DB_FILE))
    conn.execute("UPDATE videos SET status = ?, attempts = 0, error = NULL WHERE status = ?",
                 (storage.STATUS_PENDING, storage.STATUS_SKIPPED))
    conn.commit()
    conn.close()
    print(f"[OK] Сброшены в очередь — введи 'start' для загрузки")


def _progress(db, runner):
    """Показывает что грузится прямо сейчас."""
    cur = db.get_current_uploading()
    if cur:
        print(f"\n  Сейчас грузится: {Path(cur['path']).name}")
    else:
        print("\n  Ничего не грузится")
    print()
    recent = db.recent(5)
    if recent:
        print("  Последние события:")
        for e in recent:
            print(f"    {e['kind']}: {e['message'][:80] if e['message'] else ''}")
    print()


def _scan(db, runner):
    print("\nСканирую папку...")
    added = runner.scan_folder(WATCH_FOLDER, db)
    if added:
        print(f"[OK] Добавлено новых: {added}")
    else:
        print("[OK] Новых видео нет — всё уже в очереди или загружено")


def _start_upload(db, runner):
    s = db.summary()
    if s["pending"] == 0 and s["failed"] == 0:
        print("\n[ИНФО] Очередь пуста — сначала выполни 'scan'")
        return
    msg = runner.start()
    print(f"\n[OK] Очередь {msg}")


def _stop_upload(runner):
    msg = runner.stop()
    print(f"\n[OK] Остановка: {msg}")


HELP_TEXT = """
Доступные команды:
  status     — показать статус очереди
  scan       — просканировать папку и добавить новые видео
  start      — запустить очередь загрузки
  stop       — остановить очередь (после текущего видео)
  retry      — сбросить пропущенные (skipped) обратно в очередь
  progress   — что грузится прямо сейчас + последние события
  help       — эта справка
  q          — выход
"""


def main():
    # --- Проверки при старте ---
    if not CLIENT_SECRETS.exists():
        print(f"[ОШИБКА] {CLIENT_SECRETS} не найден!")
        print("Положи OAuth-клиент (client_secrets.json) в папку проекта.")
        return 1

    print("=== YouTube Uploader ===")
    print(f"Рабочая папка: {APP_DIR}")
    print(f"Токен: {TOKEN_FILE}")
    print(f"БД: {DB_FILE}")
    print(f"Логи: {LOG_FILE}")
    print(f"Папка видео: {WATCH_FOLDER}")
    print()

    # --- Зависимости ---
    try:
        import google.oauth2.credentials  # noqa: F401
        import google_auth_oauthlib  # noqa: F401
        import googleapiclient  # noqa: F401
    except ImportError:
        print("[ОШИБКА] Не хватает пакетов: .venv\\Scripts\\pip install -r requirements.txt")
        return 1
    print("[OK] Зависимости загружены")

    # --- Токен ---
    if not TOKEN_FILE.exists():
        print("[ИНФО] Токен не найден — откроется браузер для авторизации...")
    _get_youtube()
    print("[OK] YouTube API подключён")

    # --- Инициализация БД и раннера ---
    import storage
    import runner as runner_mod
    db = storage.VideoDB(DB_FILE)
    db.reset_uploading_to_pending()

    r = runner_mod.QueueRunner(db, upload_fn)

    print()
    print("Введи 'help' для списка команд, 'q' для выхода.")

    # --- Цикл меню ---
    while True:
        try:
            cmd = input("> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if cmd in ("q", "quit", "выход"):
            break
        elif cmd == "status":
            _status(db, r)
        elif cmd == "scan":
            _scan(db, r)
        elif cmd == "start":
            _start_upload(db, r)
        elif cmd == "stop":
            _stop_upload(r)
        elif cmd == "retry":
            _retry_skipped(db, r)
        elif cmd == "progress":
            _progress(db, r)
        elif cmd == "help":
            print(HELP_TEXT)
        elif cmd == "":
            continue
        else:
            print(f"Неизвестная команда: '{cmd}'. Введи 'help' для списка команд.")

    print("Пока!")
    return 0


if __name__ == "__main__":
    sys.exit(main())