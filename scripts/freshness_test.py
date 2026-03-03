"""
Data Freshness Test (NFR3.0)
Uploads a test file to Google Drive and measures time until it's queryable.
Target: <= 60 seconds from upload to queryable.

Usage:
  python scripts/freshness_test.py

Requires:
  - GOOGLE_SERVICE_ACCOUNT_JSON_B64 or GOOGLE_SERVICE_ACCOUNT_KEY_PATH
  - DRIVE_TEST_FOLDER_ID (a monitored folder)
  - JWT_TOKEN (valid API token for /rag/query)
  - RAG_BASE_URL (e.g. http://localhost:4000)
"""
from __future__ import annotations

import base64
import datetime
import io
import json
import os
import time
import uuid

import httpx
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload

SCOPES = ["https://www.googleapis.com/auth/drive"]
TEST_FOLDER_ID = os.environ.get("DRIVE_TEST_FOLDER_ID", "")
JWT_TOKEN = os.environ.get("JWT_TOKEN", "")
RAG_BASE_URL = os.environ.get("RAG_BASE_URL", "http://localhost:4000")
MAX_WAIT_SECONDS = 120
POLL_INTERVAL = 5


def build_drive_service():
    b64 = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON_B64", "")
    if b64:
        sa_json = json.loads(base64.b64decode(b64))
        creds = service_account.Credentials.from_service_account_info(sa_json, scopes=SCOPES)
    else:
        key_path = os.environ.get("GOOGLE_SERVICE_ACCOUNT_KEY_PATH", "credentials/service_account.json")
        creds = service_account.Credentials.from_service_account_file(key_path, scopes=SCOPES)
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def upload_test_file(service, folder_id: str) -> tuple[str, str]:
    """Upload a test PDF-like text file to Drive. Returns (file_id, test_keyword)."""
    test_keyword = f"rbsai-freshness-{uuid.uuid4().hex[:8]}"
    content = f"""FRESHNESS TEST DOCUMENT
Unique identifier: {test_keyword}
Timestamp: {datetime.datetime.utcnow().isoformat()}

This is a test document for R.B.S.AI data freshness validation.
The {test_keyword} keyword should be retrievable within 60 seconds of upload.
Real estate data freshness is critical for agents to have up-to-date information.
""".encode()

    media = MediaIoBaseUpload(io.BytesIO(content), mimetype="text/plain", resumable=False)
    file_meta = {
        "name": f"freshness-test-{test_keyword}.txt",
        "parents": [folder_id],
    }
    result = service.files().create(body=file_meta, media_body=media, fields="id,name").execute()
    return result["id"], test_keyword


def query_rag(keyword: str) -> bool:
    """Query RAG for the unique keyword. Returns True if found in answer."""
    try:
        response = httpx.post(
            f"{RAG_BASE_URL}/rag/query",
            json={"query": f"What is {keyword}?"},
            headers={"Authorization": f"Bearer {JWT_TOKEN}"},
            timeout=15.0,
        )
        if response.status_code == 200:
            body = response.json()
            answer = body.get("answer", "")
            citations = body.get("citations", [])
            # Check if keyword appears in answer or any snippet
            if keyword in answer:
                return True
            for c in citations:
                if keyword in c.get("snippet", ""):
                    return True
    except Exception as e:
        print(f"  Query error: {e}")
    return False


def delete_test_file(service, file_id: str):
    try:
        service.files().delete(fileId=file_id).execute()
        print(f"Cleaned up test file: {file_id}")
    except Exception as e:
        print(f"Could not delete test file {file_id}: {e}")


def main():
    if not TEST_FOLDER_ID:
        print("ERROR: Set DRIVE_TEST_FOLDER_ID environment variable")
        raise SystemExit(1)
    if not JWT_TOKEN:
        print("ERROR: Set JWT_TOKEN environment variable")
        raise SystemExit(1)

    print("=" * 60)
    print("R.B.S.AI Data Freshness Test")
    print("=" * 60)

    service = build_drive_service()

    print("\n[1] Uploading test file to Drive...")
    t_upload = time.time()
    file_id, keyword = upload_test_file(service, TEST_FOLDER_ID)
    print(f"  Uploaded file_id={file_id}, keyword={keyword}")
    print(f"  Upload time: {time.time() - t_upload:.2f}s")

    print(f"\n[2] Polling RAG every {POLL_INTERVAL}s (max {MAX_WAIT_SECONDS}s)...")
    t_start = time.time()
    found = False
    elapsed = 0.0

    while elapsed < MAX_WAIT_SECONDS:
        time.sleep(POLL_INTERVAL)
        elapsed = time.time() - t_start
        print(f"  [{elapsed:.0f}s] Querying for '{keyword}'...")
        if query_rag(keyword):
            found = True
            break

    print("\n" + "=" * 60)
    if found:
        print(f"✅ PASS: Document indexed and queryable in {elapsed:.1f}s")
        print(f"   Target: <= {MAX_WAIT_SECONDS // 2}s — {'WITHIN TARGET' if elapsed <= 60 else 'OVER TARGET'}")
    else:
        print(f"❌ FAIL: Document not queryable within {MAX_WAIT_SECONDS}s")

    print("\n[3] Cleaning up test file...")
    delete_test_file(service, file_id)
    print("=" * 60)

    return 0 if found else 1


if __name__ == "__main__":
    raise SystemExit(main())
