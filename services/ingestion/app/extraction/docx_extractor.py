"""DOCX text extraction with LibreOffice PDF conversion fallback."""
from __future__ import annotations

import subprocess
import tempfile
import os
from typing import List, Tuple

from ..utils.logger import get_logger
from .pdf_extractor import extract_pages as pdf_extract_pages

logger = get_logger(__name__)

_LIBREOFFICE_CMD = "soffice"


def _libreoffice_available() -> bool:
    try:
        result = subprocess.run(
            [_LIBREOFFICE_CMD, "--version"],
            capture_output=True,
            timeout=10,
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def _convert_docx_to_pdf(docx_bytes: bytes) -> bytes:
    """Convert DOCX bytes to PDF bytes using LibreOffice headless."""
    with tempfile.TemporaryDirectory() as tmpdir:
        in_path = os.path.join(tmpdir, "document.docx")
        with open(in_path, "wb") as f:
            f.write(docx_bytes)

        subprocess.run(
            [
                _LIBREOFFICE_CMD,
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                tmpdir,
                in_path,
            ],
            check=True,
            capture_output=True,
            timeout=60,
        )

        out_path = os.path.join(tmpdir, "document.pdf")
        with open(out_path, "rb") as f:
            return f.read()


def _virtual_page_extraction(docx_bytes: bytes, tokens_per_page: int = 512) -> List[Tuple[int, str]]:
    """
    Fallback: extract all text from DOCX and split into 'virtual pages'
    based on a fixed token window. Pages are labelled Page 1..N.
    LIMITATION: Page numbers are estimates, not real document pages.
    """
    from docx import Document
    import io

    doc = Document(io.BytesIO(docx_bytes))
    full_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    words = full_text.split()

    pages: List[Tuple[int, str]] = []
    page_num = 1
    step = tokens_per_page  # approximate: 1 word ≈ 1.3 tokens

    for i in range(0, len(words), step):
        chunk_words = words[i : i + step]
        if chunk_words:
            pages.append((page_num, " ".join(chunk_words)))
            page_num += 1

    return pages


def extract_pages(docx_bytes: bytes) -> List[Tuple[int, str]]:
    """
    Extract text from DOCX as (page_number, text) list.
    Primary: convert to PDF via LibreOffice, then per-page extract.
    Fallback: virtual pages (512-word windows, see _virtual_page_extraction).
    """
    if _libreoffice_available():
        try:
            logger.info("Converting DOCX to PDF via LibreOffice")
            pdf_bytes = _convert_docx_to_pdf(docx_bytes)
            return pdf_extract_pages(pdf_bytes)
        except Exception as exc:
            logger.warning("LibreOffice conversion failed, using virtual pages: %s", exc)

    logger.info("Using virtual page extraction (LibreOffice not available)")
    return _virtual_page_extraction(docx_bytes)
