"""Google Drive connector with incremental sync and exponential backoff."""
from __future__ import annotations

import base64
import io
import json
import os
import time
from typing import Dict, Iterator, List, Optional

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from ..utils.logger import get_logger
from ..config import settings

logger = get_logger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/drive.metadata.readonly",
]

SUPPORTED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.google-apps.document",  # Google Docs → export as PDF
}


def _is_rate_limit_error(exc: Exception) -> bool:
    """Return True if the exception is a Google API rate-limit or server error."""
    from googleapiclient.errors import HttpError
    if isinstance(exc, HttpError):
        return exc.resp.status in (429, 500, 503)
    return False


def _build_credentials():
    """Build Google credentials from service account JSON (file or env base64)."""
    b64 = settings.google_service_account_json_b64
    if b64:
        sa_json = json.loads(base64.b64decode(b64).decode())
        return service_account.Credentials.from_service_account_info(sa_json, scopes=SCOPES)

    key_path = settings.google_service_account_key_path
    if os.path.exists(key_path):
        return service_account.Credentials.from_service_account_file(key_path, scopes=SCOPES)

    raise RuntimeError(
        "No Google credentials found. Set GOOGLE_SERVICE_ACCOUNT_JSON_B64 or "
        "GOOGLE_SERVICE_ACCOUNT_KEY_PATH."
    )


class DriveConnector:
    """Manages Google Drive API access with retry logic."""

    def __init__(self) -> None:
        credentials = _build_credentials()
        self._service = build("drive", "v3", credentials=credentials, cache_discovery=False)
        self._page_token: Optional[str] = None

    @retry(
        retry=retry_if_exception(_is_rate_limit_error),
        wait=wait_exponential(multiplier=1, min=2, max=60),
        stop=stop_after_attempt(7),
        reraise=True,
    )
    def list_files_in_folder(self, folder_id: str) -> List[Dict]:
        """List all supported files in a Drive folder (recursive)."""
        results = []
        page_token = None
        query = (
            f"'{folder_id}' in parents and trashed = false and ("
            + " or ".join(f"mimeType = '{m}'" for m in SUPPORTED_MIME_TYPES)
            + ")"
        )
        while True:
            resp = (
                self._service.files()
                .list(
                    q=query,
                    spaces="drive",
                    fields="nextPageToken, files(id, name, mimeType, modifiedTime, webViewLink, parents)",
                    pageToken=page_token,
                )
                .execute()
            )
            results.extend(resp.get("files", []))
            page_token = resp.get("nextPageToken")
            if not page_token:
                break
        return results

    @retry(
        retry=retry_if_exception(_is_rate_limit_error),
        wait=wait_exponential(multiplier=1, min=2, max=60),
        stop=stop_after_attempt(7),
        reraise=True,
    )
    def get_changes(self, start_page_token: Optional[str] = None) -> tuple[List[Dict], str]:
        """Fetch incremental changes since last page token. Returns (changes, new_token)."""
        if not start_page_token:
            resp = self._service.changes().getStartPageToken().execute()
            start_page_token = resp.get("startPageToken")

        changes = []
        page_token = start_page_token
        new_token = start_page_token

        while page_token:
            resp = (
                self._service.changes()
                .list(
                    pageToken=page_token,
                    spaces="drive",
                    fields=(
                        "nextPageToken, newStartPageToken, "
                        "changes(changeType, fileId, removed, file(id, name, mimeType, "
                        "modifiedTime, webViewLink, parents, trashed))"
                    ),
                )
                .execute()
            )
            changes.extend(resp.get("changes", []))
            new_token = resp.get("newStartPageToken", new_token)
            page_token = resp.get("nextPageToken")

        return changes, str(new_token)

    @retry(
        retry=retry_if_exception(_is_rate_limit_error),
        wait=wait_exponential(multiplier=1, min=2, max=60),
        stop=stop_after_attempt(7),
        reraise=True,
    )
    def download_file(self, file_id: str, mime_type: str) -> bytes:
        """Download file content as bytes. Exports Google Docs as PDF."""
        if mime_type == "application/vnd.google-apps.document":
            request = self._service.files().export_media(
                fileId=file_id, mimeType="application/pdf"
            )
        else:
            request = self._service.files().get_media(fileId=file_id)

        buf = io.BytesIO()
        downloader = MediaIoBaseDownload(buf, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()

        return buf.getvalue()

    def get_start_page_token(self) -> str:
        resp = self._service.changes().getStartPageToken().execute()
        return resp["startPageToken"]
