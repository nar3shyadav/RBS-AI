"""FastAPI entry point for the Ingestion Service."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Any, Dict, List

from fastapi import FastAPI, Depends, Header, HTTPException, BackgroundTasks, UploadFile, File, Form
from fastapi.responses import JSONResponse

from .config import settings
from .workers.sync_worker import get_worker
from .workers.pipeline import run_full_sync, process_upload
from .drive.connector import DriveConnector
from .utils.logger import get_logger

logger = get_logger(__name__)


def _verify_internal_request(
    x_user_role: str = Header(..., alias="X-User-Role"),
) -> str:
    """Verify that the caller is ADMIN or MANAGER (set by API gateway)."""
    if x_user_role not in ("ADMIN", "MANAGER", "AGENT"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return x_user_role


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start background sync worker on startup."""
    worker = get_worker()
    task = asyncio.create_task(worker.run_loop())
    logger.info("Background sync worker started")
    yield
    worker.stop()
    task.cancel()
    logger.info("Background sync worker stopped")


app = FastAPI(
    title="R.B.S.AI Ingestion Service",
    version="1.0.0",
    description="Google Drive ingestion pipeline — extract, chunk, embed, index",
    lifespan=lifespan,
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "ingestion"}


@app.post("/sync")
async def trigger_full_sync(
    background_tasks: BackgroundTasks,
    role: str = Depends(_verify_internal_request),
):
    """Trigger a full Drive sync (admin/manager only)."""
    def _sync():
        connector = DriveConnector()
        results = run_full_sync(connector)
        logger.info("Manual full sync complete: %d files", len(results))

    background_tasks.add_task(_sync)
    return {"message": "Full sync triggered", "status": "accepted"}


@app.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    roles: str = Form("AGENT,MANAGER,ADMIN"), # Comma separated list
    req_role: str = Depends(_verify_internal_request),
):
    """Manually upload and index a file (admin/manager only)."""
    if file.content_type not in (
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ):
        raise HTTPException(status_code=400, detail="Unsupported file type. Use PDF or DOCX.")

    content = await file.read()
    role_list = [r.strip() for r in roles.split(",")]
    
    result = process_upload(
        content=content,
        filename=file.filename or "uploaded_file",
        mime_type=file.content_type,
        roles=role_list
    )

    if result["status"] == "error":
        raise HTTPException(status_code=500, detail=result["error"])

    return result


@app.get("/status")
def get_status(role: str = Depends(_verify_internal_request)):
    """Return sync worker status."""
    worker = get_worker()
    return {
        "running": worker._running,
        "is_first_run": worker._is_first_run,
        "page_token": worker._page_token,
        "poll_interval_seconds": settings.drive_poll_interval_seconds,
    }
