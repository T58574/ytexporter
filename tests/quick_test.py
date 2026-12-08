"""Быстрый тест: проверить токен и загрузку."""
import os
import sys
import time
from pathlib import Path

os.environ["BROWSER"] = ""

import uploader

creds_path = Path("token.json")
secrets_path = Path("client_secrets.json")

# Токен
yt = uploader.get_authenticated_service(secrets_path, creds_path)
print("Токен загружен")

# Тестовый файл
test_path = Path("test_upload.mp4")
test_path.write_bytes(b"x" * 1024)  # 1 KB
print(f"Тестовый файл: {test_path}")

# Загружаем
vid_id = uploader.upload_video(
    yt, str(test_path),
    title="Тест загрузки",
    description="Тест",
    privacy_status="private",
)
print(f"ID: {vid_id}")

# Удаляем тестовый файл
test_path.unlink()