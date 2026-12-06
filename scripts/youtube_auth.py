"""
Scale & Ruin Cloud — Cross-Platform YouTube OAuth Loader (`youtube_auth.py`)
Supports both GitHub Actions Secrets (`YOUTUBE_TOKEN_JSON`, `YOUTUBE_CLIENT_SECRET_JSON`)
and local development (`../scale-and-ruin/credentials/`), NEVER writing secrets into tracked files.
"""
import json
import os
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

CLOUD_ROOT = Path(__file__).resolve().parent.parent
LOCAL_CRED_FALLBACK = CLOUD_ROOT.parent / "scale-and-ruin" / "credentials" / "youtube_token.json"


def get_credentials() -> Credentials:
    env_tok = os.environ.get("YOUTUBE_TOKEN_JSON", "").strip()
    if env_tok:
        info = json.loads(env_tok)
        creds = Credentials.from_authorized_user_info(info, SCOPES)
        if not creds.valid and creds.refresh_token:
            creds.refresh(Request())
        return creds

    local_tok = CLOUD_ROOT / "credentials" / "youtube_token.json"
    tok_path = local_tok if local_tok.exists() else LOCAL_CRED_FALLBACK
    if not tok_path.exists():
        raise RuntimeError(
            "Missing YouTube OAuth token! Set YOUTUBE_TOKEN_JSON secret in GitHub Actions "
            f"or provide local {tok_path}."
        )
    creds = Credentials.from_authorized_user_file(str(tok_path), SCOPES)
    if not creds.valid and creds.refresh_token:
        creds.refresh(Request())
        tok_path.write_text(creds.to_json(), encoding="utf-8")
    return creds


def get_services():
    creds = get_credentials()
    yt = build("youtube", "v3", credentials=creds)
    yta = build("youtubeAnalytics", "v2", credentials=creds)
    return yt, yta
