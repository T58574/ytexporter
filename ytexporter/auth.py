"""Thread-safe Google OAuth2 management for YouTube Data API v3."""

from __future__ import annotations

import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]
CHANNELS_API_URL = "https://www.googleapis.com/youtube/v3/channels"


class AuthError(RuntimeError):
    """Raised when OAuth credentials are missing, expired, or revoked."""


class YouTubeAuth:
    """Manages OAuth2 credentials, token refresh, and channel metadata."""

    def __init__(self, client_secrets: Path, token_file: Path):
        self.client_secrets = Path(client_secrets)
        self.token_file = Path(token_file)
        self._lock = threading.RLock()
        self._creds: Credentials | None = None
        self._channel: dict[str, str] | None = None
        self._load_existing()

    def _load_existing(self) -> None:
        with self._lock:
            if not self.token_file.exists():
                self._creds = None
                return
            try:
                self._creds = Credentials.from_authorized_user_file(
                    str(self.token_file), YOUTUBE_SCOPES
                )
            except Exception:
                self._creds = None

    def _save_token_locked(self, creds: Credentials) -> None:
        self.token_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.token_file.with_suffix(".json.tmp")
        tmp.write_text(creds.to_json(), encoding="utf-8")
        tmp.replace(self.token_file)

    def _needs_refresh(self, creds: Credentials) -> bool:
        if not creds.valid:
            return True
        if creds.expiry is None:
            return False
        expiry = creds.expiry
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
        return expiry <= datetime.now(timezone.utc) + timedelta(minutes=5)

    def get_access_token(self) -> str:
        """Return a valid OAuth2 access token, refreshing if needed."""
        with self._lock:
            if self._creds is None:
                self._load_existing()
            if self._creds is None:
                raise AuthError("Не выполнен вход в Google-аккаунт.")

            if self._needs_refresh(self._creds):
                if not self._creds.refresh_token:
                    raise AuthError(
                        "Токен истёк и не содержит refresh_token. Войди заново."
                    )
                try:
                    self._creds.refresh(GoogleAuthRequest())
                    self._save_token_locked(self._creds)
                except RefreshError as exc:
                    raise AuthError(
                        "Refresh-токен истёк или отозван. Войди в Google заново."
                    ) from exc

            if not self._creds.token:
                raise AuthError("Пустой access_token. Войди в Google заново.")
            return self._creds.token

    def login_interactive(self) -> dict[str, Any]:
        """Open browser OAuth consent flow and persist credentials."""
        if not self.client_secrets.exists():
            raise AuthError(
                f"Файл {self.client_secrets.name} не найден рядом с программой."
            )
        flow = InstalledAppFlow.from_client_secrets_file(
            str(self.client_secrets), YOUTUBE_SCOPES
        )
        creds = flow.run_local_server(
            port=0,
            access_type="offline",
            prompt="consent",
            open_browser=True,
        )
        with self._lock:
            self._creds = creds
            self._save_token_locked(creds)
            self._channel = None
        return self.status(fetch_channel=True)

    def logout(self) -> None:
        with self._lock:
            self._creds = None
            self._channel = None
            if self.token_file.exists():
                self.token_file.unlink()

    def _fetch_channel_locked(self, token: str) -> dict[str, str] | None:
        try:
            resp = httpx.get(
                CHANNELS_API_URL,
                params={"part": "snippet", "mine": "true"},
                headers={"Authorization": f"Bearer {token}"},
                timeout=10.0,
            )
            if resp.status_code != 200:
                return None
            items = resp.json().get("items") or []
            if not items:
                return None
            item = items[0]
            return {
                "id": item.get("id", ""),
                "title": item.get("snippet", {}).get("title", "YouTube канал"),
            }
        except httpx.HTTPError:
            return None

    def status(self, fetch_channel: bool = False) -> dict[str, Any]:
        with self._lock:
            has_secrets = self.client_secrets.exists()
            if self._creds is None:
                self._load_existing()
            if self._creds is None:
                return {
                    "has_secrets": has_secrets,
                    "authenticated": False,
                    "channel": None,
                    "error": None,
                }
            try:
                token = self.get_access_token()
            except AuthError as exc:
                return {
                    "has_secrets": has_secrets,
                    "authenticated": False,
                    "channel": None,
                    "error": str(exc),
                }
            if fetch_channel or self._channel is None:
                self._channel = self._fetch_channel_locked(token)
            return {
                "has_secrets": has_secrets,
                "authenticated": True,
                "channel": self._channel,
                "error": None,
            }
