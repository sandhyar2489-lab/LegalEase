"""Smart clause-aware text chunker for legal contracts."""

import re
from typing import List


def chunk_text(text: str, max_chunk_size: int = 1500, overlap: int = 150) -> List[str]:
    text = text.strip()
    text = re.sub(r'\n{3,}', '\n\n', text)

    clause_pattern = re.compile(
        r'(?=\n(?:\d+\.|Section\s+\d+|Article\s+[IVX\d]+|CLAUSE\s+\d+)\s)',
        re.IGNORECASE
    )
    splits = clause_pattern.split(text)

    if len(splits) > 3:
        return _merge(splits, max_chunk_size, overlap)

    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    if paragraphs:
        return _merge(paragraphs, max_chunk_size, overlap)

    return _hard_split(text, max_chunk_size, overlap)


def _merge(parts, max_size, overlap):
    chunks, current = [], ""
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if len(current) + len(part) + 2 <= max_size:
            current = (current + "\n\n" + part).strip()
        else:
            if current:
                chunks.append(current)
            tail = current[-overlap:] if len(current) > overlap else current
            current = (tail + "\n\n" + part).strip()
    if current:
        chunks.append(current)
    return chunks


def _hard_split(text, max_size, overlap):
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start:start + max_size])
        start += max_size - overlap
    return chunks
