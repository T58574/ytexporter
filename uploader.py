"""Модуль загрузки на YouTube: OAuth, очередь, обработчики ошибок.

Использует официальную библиотеку google-api-python-client.
"""
import http.client
import random
import time
from pathlib import Path
from typing import Any

import httplib2
from google.auth.transport import requests as google_requests
from google.oauth2 import credentials as oauth2_credentials
from google_auth_oauthlib import flow as oauth_flow
from googleapiclient import discovery, errors
from googleapiclient import http as media_http
from googleapiclient.errors import HttpError

# Не ретраим сами — сами обрабатываем повторы
httplib2.RETRIES = 1
MAX_RETRIES = 10
RETRIABLE_EXCEPTIONS = (
    httplib2.HttpLib2Error,
    OSError,
    http.client.NotConnected,
    http.client.IncompleteRead,
    http.client.ImproperConnectionState,
    http.client.CannotSendRequest,
    http.client.CannotSendHeader,
    http.client.ResponseNotReady,
    http.client.BadStatusLine,
)
RETRIABLE_STATUS_CODES = (500, 502, 503, 504)

YOUTUBE_SCOPES = ["https://www.googleapis.com/auth/youtube"]
VALID_PRIVACY_STATUSES = ("public", "private", "unlisted")


def get_authenticated_service(client_secrets: Path, token_file: Path) -> Any:
    """Авторизуется и возвращает API-клиент. Сохраняет токен на диск."""
    creds = None
    if token_file.exists():
        creds = oauth2_credentials.Credentials.from_authorized_user_file(
            str(token_file), YOUTUBE_SCOPES
        )

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(google_requests.Request())
            token_file.write_text(creds.to_json())
        else:
            if not client_secrets.exists():
                raise FileNotFoundError(
                    f"Нет {client_secrets}. Скачай OAuth-клиент из Google Cloud Console."
                )
            app_flow = oauth_flow.InstalledAppFlow.from_client_secrets_file(
                str(client_secrets), YOUTUBE_SCOPES
            )
            creds = app_flow.run_local_server(port=0)
            token_file.write_text(creds.to_json())

    return discovery.build("youtube", "v3", credentials=creds)


def resumable_upload(insert_request: media_http.HttpRequest) -> dict:
    """Выполняет загрузку с экспоненциальным откатом при сбоях."""
    upload_response = None
    retry = 0
    while upload_response is None:
        error_message = None
        try:
            _, upload_response = insert_request.next_chunk()
            if upload_response is not None and "id" in upload_response:
                return upload_response
            elif upload_response is not None:
                raise ValueError(f"Неожиданный ответ: {upload_response}")
        except HttpError as err:
            if err.resp.status in RETRIABLE_STATUS_CODES:
                error_message = f"HTTP {err.resp.status}: {err.content}"
            else:
                raise
        except RETRIABLE_EXCEPTIONS as err:
            error_message = f"Сетевая ошибка: {err}"

        if error_message is not None:
            retry += 1
            if retry > MAX_RETRIES:
                raise RuntimeError(f"Исчерпаны попытки ({retry}): {error_message}")
            max_sleep = 2**retry
            sleep_seconds = random.random() * max_sleep
            time.sleep(sleep_seconds)
    raise RuntimeError("Загрузка не удалась")


def upload_video(
    youtube: Any,
    file_path: str,
    title: str,
    description: str = "",
    tags: list[str] | None = None,
    category: str = "22",
    privacy_status: str = "private",
) -> str:
    """Загружает одно видео, возвращает его YouTube-ID."""
    tags = tags if tags is not None else []
    if privacy_status not in VALID_PRIVACY_STATUSES:
        raise ValueError(f"Неверный privacyStatus: {privacy_status}")

    request_body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": category,
        },
        "status": {"privacyStatus": privacy_status},
    }

    # chunksize=-1: весь файл одним запросом, но с возможностью продолжить
    insert_request = youtube.videos().insert(
        part="snippet,status",
        body=request_body,
        media_body=media_http.MediaFileUpload(
            file_path, chunksize=-1, resumable=True
        ),
    )

    response = resumable_upload(insert_request)
    return response["id"]


def get_channel_info(youtube: Any) -> dict:
    """Информация о своём канале (название, ID, подписчики)."""
    resp = youtube.channels().list(part="snippet,statistics", mine=True).execute()
    if not resp.get("items"):
        return {}
    item = resp["items"][0]
    return {
        "title": item["snippet"]["title"],
        "id": item["id"],
        "subscribers": item["statistics"].get("subscriberCount", "?"),
    }


def quota_status(youtube: Any) -> dict:
    """Информация о квоте проекта (тратит ли запрос квоту)."""
    # videos.insert имеет свой отдельный бакет (100/день) по данным Google
    # Напрямую спросить квоту нельзя — только косвенно по счётчикам в БД
    return {
        "videos_insert_per_day": 100,
        "search_per_day": 100,
        "other_per_day": 10000,
        "note": "Лимиты сбрасываются в полночь по PT (пacific time).",
    }