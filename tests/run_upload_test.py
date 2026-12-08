"""Тест загрузки одного видео — изолированно от main."""
import os
import sys
import time
from pathlib import Path

os.environ["BROWSER"] = ""
sys.path.insert(0, str(Path(__file__).parent.parent))

import uploader
import sqlite3

# Токен
creds_path = Path(__file__).parent.parent / "token.json"
secrets_path = Path(__file__).parent.parent / "client_secrets.json"

print("Проверяю токен...")
yt = uploader.get_authenticated_service(secrets_path, creds_path)
print("[OK] Токен загружен")

# Берём одно видео из БД
conn = sqlite3.connect("yt_uploader.db")
row = conn.execute("SELECT path FROM videos WHERE status = 'pending' LIMIT 1").fetchone()
conn.close()

if not row:
    print("Очередь пуста — нечего проверять")
    sys.exit(0)

path = row[0]
p = Path(path)
print(f"Загружаю: {p.name} ({p.stat().st_size / 1024 / 1024:.0f} MB)")

# Загружаем
try:
    vid_id = uploader.upload_video(
        yt, path,
        title=p.stem,
        description=p.stem,
        privacy_status="private",
    )
    print(f"[OK] Загружено! YouTube-ID: {vid_id}")
except Exception as err:
    print(f"[ОШИБКА] {err}")