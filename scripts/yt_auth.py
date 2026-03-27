"""Gemeinsame OAuth-Konfiguration für YouTube Data + Analytics."""
from __future__ import annotations

import json
import os
import sys

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.readonly",
]

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIENT_SECRETS = os.path.join(PROJECT_ROOT, "credentials", "client-secret.json")
TOKEN_FILE = os.path.join(PROJECT_ROOT, "credentials", "token.json")


def _granted_scopes_from_file(path: str) -> set[str]:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return set(data.get("scopes") or [])
    except (OSError, json.JSONDecodeError):
        return set()


def get_credentials() -> Credentials:
    creds: Credentials | None = None
    if os.path.exists(TOKEN_FILE):
        granted = _granted_scopes_from_file(TOKEN_FILE)
        if not set(SCOPES).issubset(granted):
            os.remove(TOKEN_FILE)
        else:
            creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.isfile(CLIENT_SECRETS):
                print(f"Fehlend: {CLIENT_SECRETS}", file=sys.stderr)
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
    return creds
