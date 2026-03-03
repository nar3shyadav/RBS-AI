"""Recursive/semantic chunker targeting 512 tokens with 50 token overlap."""
from __future__ import annotations

import re
from typing import List, Tuple

import tiktoken

from ..utils.logger import get_logger

logger = get_logger(__name__)

_ENCODING = tiktoken.get_encoding("cl100k_base")

TARGET_TOKENS = 512
OVERLAP_TOKENS = 50
SEPARATORS = ["\n\n", "\n", ". ", "! ", "? ", "; ", ", ", " ", ""]


def _count_tokens(text: str) -> int:
    return len(_ENCODING.encode(text))


def _split_text(text: str, sep: str) -> List[str]:
    parts = text.split(sep)
    return [p for p in parts if p.strip()]


def _recursive_split(text: str, separators: List[str], target: int) -> List[str]:
    """Recursively split text until each chunk is <= target tokens."""
    if _count_tokens(text) <= target:
        return [text]

    if not separators:
        # Force split by tokens when no separators left
        tokens = _ENCODING.encode(text)
        chunks = []
        for i in range(0, len(tokens), target):
            chunks.append(_ENCODING.decode(tokens[i : i + target]))
        return chunks

    sep = separators[0]
    remaining_seps = separators[1:]
    parts = _split_text(text, sep)

    result: List[str] = []
    current = ""
    for part in parts:
        candidate = current + sep + part if current else part
        if _count_tokens(candidate) <= target:
            current = candidate
        else:
            if current:
                result.append(current)
            if _count_tokens(part) <= target:
                current = part
            else:
                result.extend(_recursive_split(part, remaining_seps, target))
                current = ""
    if current:
        result.append(current)

    return result


def chunk_pages(
    pages: List[Tuple[int, str]],
    target_tokens: int = TARGET_TOKENS,
    overlap_tokens: int = OVERLAP_TOKENS,
) -> List[dict]:
    """
    Chunk text from page-extraction output.
    Each chunk: {text, page, chunk_index, offset_start, offset_end, token_count}.
    Overlap is applied across chunks from the same page.
    """
    all_chunks: List[dict] = []
    global_index = 0

    for page_num, page_text in pages:
        page_text = page_text.strip()
        if not page_text:
            continue

        raw_chunks = _recursive_split(page_text, SEPARATORS, target_tokens)

        # Apply overlap: carry last OVERLAP_TOKENS tokens from previous chunk
        overlap_text = ""
        for raw_chunk in raw_chunks:
            text_with_overlap = (overlap_text + " " + raw_chunk).strip() if overlap_text else raw_chunk

            # Trim if overlap made it too long
            while _count_tokens(text_with_overlap) > target_tokens + overlap_tokens:
                tokens = _ENCODING.encode(text_with_overlap)
                text_with_overlap = _ENCODING.decode(tokens[overlap_tokens:])

            token_count = _count_tokens(text_with_overlap)
            offset_start = page_text.find(raw_chunk[:50]) if len(raw_chunk) >= 50 else 0
            offset_end = offset_start + len(raw_chunk)

            all_chunks.append({
                "text": text_with_overlap,
                "page": page_num,
                "chunk_index": global_index,
                "offset_start": max(0, offset_start),
                "offset_end": offset_end,
                "token_count": token_count,
            })
            global_index += 1

            # Carry overlap into next chunk
            enc_tokens = _ENCODING.encode(raw_chunk)
            overlap_tokens_slice = enc_tokens[-overlap_tokens:] if len(enc_tokens) > overlap_tokens else enc_tokens
            overlap_text = _ENCODING.decode(overlap_tokens_slice)

    return all_chunks
