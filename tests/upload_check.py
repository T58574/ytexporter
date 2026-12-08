"""Проверка: грузит одно видео, не задерживаясь."""
import os
import sys
import time
from pathlib import Path

os.environ["BROWSER"] = ""
sys.path.insert(0, str(Path(__file__).parent.parent))

import uploader
import sqlite3

creds_path = Path(__file__).parent.parent / "token.json"
secrets_path = Path(__file__).parent.parent / "client_secrets.json"

yt = uploader.get_authenticated_service(secrets_path, creds_path)
print("Токен загружен")

# Тестовый файл (1 KB)
test_path = Path("test_upload.mp4")
test_path.write_bytes(b"x" * 1024)
print(f"Тестовый файл: {test_path}")

# Загружаем
vid_id = uploader.upload_video(
    yt, str(test_path),
    title="Тест загрузки",
    description="Тест",
    privacy_status="private",
)
print(f"ID: {vid_id}")

# Удаляем
test_path.unlink()