"""
Ingestion pipeline: Drive connector → extractor → chunker → Pinecone upsert.
Also handles de-indexing on file deletion/trashing.
"""
from __future__ import annotations

import asyncio
import datetime
import json
from typing import Any, Dict, List, Optional

from ..config import settings
from ..drive.connector import DriveConnector
from ..extraction.pdf_extractor import extract_pages as pdf_extract
from ..extraction.docx_extractor import extract_pages as docx_extract
from ..chunking.chunker import chunk_pages
from ..indexing.pinecone_client import upsert_chunks, delete_by_doc_id
from ..utils.logger import get_logger

logger = get_logger(__name__)

PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
GDOC_MIME = "application/vnd.google-apps.document"


def _get_access_roles_for_file(file_metadata: Dict) -> List[str]:
    """Determine access roles for a file based on its parent folder mapping."""
    folder_map = settings.folder_role_map
    parent_ids = file_metadata.get("parents", [])

    roles_set = set()
    for parent_id in parent_ids:
        if parent_id in folder_map:
            roles_set.update(folder_map[parent_id])

    # Default to PUBLIC if no folder mapping found
    return list(roles_set) if roles_set else ["PUBLIC"]


def _extract_pages(content: bytes, mime_type: str):
    """Dispatch extraction based on MIME type."""
    if mime_type in (PDF_MIME, GDOC_MIME):
        return pdf_extract(content)
    elif mime_type == DOCX_MIME:
        return docx_extract(content)
    else:
        raise ValueError(f"Unsupported MIME type: {mime_type}")


def process_file(connector: DriveConnector, file_meta: Dict) -> Dict:
    """
    Full pipeline for a single file:
    1. download → 2. extract pages → 3. chunk → 4. embed + upsert
    Returns a status dict.
    """
    file_id = file_meta["id"]
    title = file_meta.get("name", "Unknown")
    url = file_meta.get("webViewLink", "")
    mime_type = file_meta.get("mimeType", "")
    modified_time = file_meta.get("modifiedTime", datetime.datetime.utcnow().isoformat())
    access_roles = _get_access_roles_for_file(file_meta)

    logger.info("Processing file: %s (%s) roles=%s", title, file_id, access_roles)

    try:
        content = connector.download_file(file_id, mime_type)
        pages = _extract_pages(content, mime_type)

        if not pages:
            logger.warning("No text extracted from %s", file_id)
            return {"file_id": file_id, "status": "skipped", "reason": "no_text"}

        chunks = chunk_pages(pages)
        count = upsert_chunks(
            chunks=chunks,
            file_id=file_id,
            title=title,
            url=url,
            access_roles=access_roles,
            timestamp=modified_time,
        )

        return {
            "file_id": file_id,
            "title": title,
            "status": "indexed",
            "chunks": count,
            "pages": len(pages),
        }
    except Exception as exc:
        logger.error("Failed to process file %s: %s", file_id, exc)
        return {"file_id": file_id, "status": "error", "error": str(exc)}


def process_upload(content: bytes, filename: str, mime_type: str, roles: List[str]) -> Dict:
    """
    Process a manually uploaded file: extraction → chunking → indexing.
    """
    file_id = f"upload_{datetime.datetime.utcnow().timestamp()}"
    modified_time = datetime.datetime.utcnow().isoformat()
    
    logger.info("Processing manual upload: %s (%s) roles=%s", filename, mime_type, roles)

    try:
        pages = _extract_pages(content, mime_type)
        if not pages:
            return {"status": "error", "error": "No text extracted from file"}

        chunks = chunk_pages(pages)
        count = upsert_chunks(
            chunks=chunks,
            file_id=file_id,
            title=filename,
            url="manual_upload",
            access_roles=roles,
            timestamp=modified_time,
        )

        return {
            "file_id": file_id,
            "title": filename,
            "status": "indexed",
            "chunks": count,
            "pages": len(pages),
        }
    except Exception as exc:
        logger.error("Failed to process upload %s: %s", filename, exc)
        return {"status": "error", "error": str(exc)}


def run_full_sync(connector: DriveConnector) -> List[Dict]:
    """Trigger a full sync across all configured Drive folders."""
    folder_map = settings.folder_role_map
    if not folder_map:
        logger.warning("No Drive folder mappings configured (DRIVE_FOLDER_ROLE_MAP is empty)")
        return []

    results = []
    for folder_id in folder_map:
        logger.info("Full sync for folder: %s", folder_id)
        files = connector.list_files_in_folder(folder_id)
        for file_meta in files:
            result = process_file(connector, file_meta)
            results.append(result)

    return results


def run_incremental_sync(connector: DriveConnector, page_token: Optional[str]) -> tuple[List[Dict], str]:
    """
    Process incremental Drive changes.
    Returns (results, new_page_token).
    """
    changes, new_token = connector.get_changes(page_token)
    results = []

    for change in changes:
        file_id = change.get("fileId")
        removed = change.get("removed", False)
        file_meta = change.get("file", {})

        if not file_id:
            continue

        # De-index deleted/trashed files (FR5.0)
        if removed or file_meta.get("trashed", False):
            logger.info("De-indexing deleted file: %s", file_id)
            delete_by_doc_id(file_id)
            results.append({"file_id": file_id, "status": "deindexed"})
            continue

        mime_type = file_meta.get("mimeType", "")
        if mime_type not in (PDF_MIME, DOCX_MIME, GDOC_MIME):
            continue

        # Re-index updated file (delete old vectors first)
        delete_by_doc_id(file_id)
        result = process_file(connector, file_meta)
        results.append(result)

    return results, new_token
