"""Per-page PDF text extraction using PyMuPDF."""
from __future__ import annotations

from typing import List, Tuple

import fitz  # pymupdf

from ..utils.logger import get_logger

logger = get_logger(__name__)


def extract_pages(pdf_bytes: bytes) -> List[Tuple[int, str]]:
    """
    Extract text from PDF, one entry per page.
    Returns list of (page_number, text) tuples where page numbers are 1-indexed.
    """
    pages: List[Tuple[int, str]] = []
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        for i, page in enumerate(doc):
            text = page.get_text("text") or ""
            text = text.strip()
            if text:
                pages.append((i + 1, text))
        doc.close()
    except Exception as exc:
        logger.error("PDF extraction error: %s", exc)
        raise
    return pages
