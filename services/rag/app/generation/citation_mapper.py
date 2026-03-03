"""
Citation mapper: assigns inline [N] citations to every sentence in the LLM output.

Algorithm:
1. Parse LLM output into sentences.
2. Check if each sentence already has a [N] citation.
3. For uncited sentences:
   a. Try to find the most relevant chunk by keyword overlap.
   b. If found, append [N] to the sentence.
   c. If not found, replace with "Not supported by available documents."
4. Return annotated answer + structured citations list.

Security note: citation numbers are assigned from our retrieved chunks list,
not from the LLM output — the LLM cannot fabricate new source references.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from ..utils.logger import get_logger

logger = get_logger(__name__)

# Match inline citations like [1], [2], [12]
_CITATION_RE = re.compile(r"\[(\d+)\]")
# Split into sentences (simplified)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")

UNSUPPORTED_PLACEHOLDER = "Not supported by available documents."


def _sentence_chunk_overlap(sentence: str, chunk_text: str) -> float:
    """Simple word-overlap score between sentence and chunk text."""
    s_words = set(sentence.lower().split())
    c_words = set(chunk_text.lower().split())
    if not s_words:
        return 0.0
    return len(s_words & c_words) / len(s_words)


def _find_best_chunk(sentence: str, chunks: List[Dict[str, Any]]) -> int | None:
    """Return 1-indexed chunk index with highest word overlap, or None."""
    best_score = 0.1  # minimum threshold
    best_idx = None
    for i, chunk in enumerate(chunks, start=1):
        text = chunk.get("metadata", {}).get("text", "")
        score = _sentence_chunk_overlap(sentence, text)
        if score > best_score:
            best_score = score
            best_idx = i
    return best_idx


def map_citations(
    llm_output: str,
    chunks: List[Dict[str, Any]],
) -> Tuple[str, List[Dict]]:
    """
    Process LLM output:
    - Ensure every sentence has an inline [N] citation.
    - Replace uncitable sentences with a placeholder.
    - Return (annotated_answer, citations_list).

    Security: Citation indices are bounded to [1..len(chunks)].
    The LLM cannot reference chunks that weren't retrieved (would be out of range).
    """
    if not chunks:
        # General chat mode — no citations to map
        return llm_output, []

    # Split into sentences
    raw_sentences = _SENTENCE_SPLIT_RE.split(llm_output.strip())
    annotated: List[str] = []
    used_citation_indices: set[int] = set()

    for sentence in raw_sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        # Check if sentence already has valid citation
        cited = _CITATION_RE.findall(sentence)
        valid_cited = [int(c) for c in cited if 1 <= int(c) <= len(chunks)]

        if valid_cited:
            # Remove citations referencing out-of-range chunks
            invalid = [c for c in cited if int(c) > len(chunks)]
            for bad in invalid:
                sentence = sentence.replace(f"[{bad}]", "")
            annotated.append(sentence.strip())
            used_citation_indices.update(valid_cited)
        else:
            # Repair: find best matching chunk
            best_idx = _find_best_chunk(sentence, chunks)
            if best_idx:
                # Append citation
                sentence_clean = _CITATION_RE.sub("", sentence).strip()
                annotated.append(f"{sentence_clean} [{best_idx}]")
                used_citation_indices.add(best_idx)
            else:
                logger.debug("No chunk found for sentence — replacing with placeholder")
                annotated.append(UNSUPPORTED_PLACEHOLDER)

    annotated_answer = " ".join(annotated)

    # Build structured citations for only the chunks actually referenced
    citations = []
    for idx in sorted(used_citation_indices):
        chunk = chunks[idx - 1]
        meta = chunk.get("metadata", {})
        citations.append({
            "n": idx,
            "title": meta.get("source_title", "Unknown"),
            "url": meta.get("source_url", ""),
            "page": meta.get("source_page", 0),
            "snippet": (meta.get("text", "")[:200] + "...") if meta.get("text") else "",
            "doc_id": meta.get("source_doc_id", ""),
        })

    return annotated_answer, citations
