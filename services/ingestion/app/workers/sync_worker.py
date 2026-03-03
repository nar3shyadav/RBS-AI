"""Background sync worker — polls Drive at configured interval."""
from __future__ import annotations

import asyncio
import time
from typing import Optional

from ..config import settings
from ..drive.connector import DriveConnector
from ..workers.pipeline import run_full_sync, run_incremental_sync
from ..utils.logger import get_logger

logger = get_logger(__name__)


class SyncWorker:
    """Manages the background Drive sync loop."""

    def __init__(self) -> None:
        self._page_token: Optional[str] = None
        self._running = False
        self._connector: Optional[DriveConnector] = None
        self._is_first_run = True

    def start(self) -> None:
        """Initialize connector and mark as running."""
        self._connector = DriveConnector()
        self._running = True
        logger.info("Sync worker initialized (interval=%ds)", settings.drive_poll_interval_seconds)

    def stop(self) -> None:
        self._running = False

    async def run_loop(self) -> None:
        """Async loop that runs full sync on first start, then incremental."""
        self.start()

        while self._running:
            try:
                if self._is_first_run:
                    logger.info("Running initial full sync...")
                    results = run_full_sync(self._connector)  # type: ignore[arg-type]
                    self._page_token = self._connector.get_start_page_token()  # type: ignore[union-attr]
                    self._is_first_run = False
                    logger.info("Full sync complete: %d files processed", len(results))
                else:
                    results, new_token = run_incremental_sync(
                        self._connector, self._page_token  # type: ignore[arg-type]
                    )
                    self._page_token = new_token
                    if results:
                        logger.info("Incremental sync: %d changes processed", len(results))
            except Exception as exc:
                logger.error("Sync loop error: %s", exc)

            await asyncio.sleep(settings.drive_poll_interval_seconds)


# Global worker instance
_worker = SyncWorker()


def get_worker() -> SyncWorker:
    return _worker
