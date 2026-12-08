"""Проверка: грузит одно реальное видео и возвращает YouTube-ID."""
import os
import sqlite3
import sys
from pathlib import Path

os.environ["BROWSER"] = ""
sys.path.insert(0, str(Path(__file__).parent.parent))

import main

yt = main._get_youtube()
print("[OK] Токен загружен")

conn = sqlite3.connect("yt_uploader.db")
row = conn.execute(
    "SELECT path FROM videos WHERE status = 'pending' LIMIT 1"
).fetchone()
conn.close()

if not row:
    print("Очередь пуста — нечего проверять")
    sys.exit(0)

path = row[0]
print(f"Пробую загрузить: {Path(path).name}")

try:
    vid_id = main.upload_fn(path)
    print(f"[OK] Загружено! YouTube-ID: {vid_id}")
except Exception as err:
    print(f"[ОШИБКА] {err}")