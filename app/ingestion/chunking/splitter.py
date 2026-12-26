import re
from typing import List
import logfire


def _split_recursive(
    text: str, chunk_size: int, separators: tuple[str, ...]
) -> List[str]:
    """Splits text using progressively smaller separators until chunks fit chunk_size."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    if not separators:
        return [
            text[i : i + chunk_size].strip()
            for i in range(0, len(text), chunk_size)
            if text[i : i + chunk_size].strip()
        ]

    sep = separators[0]
    rest_seps = separators[1:]

    if sep == "sentence":
        parts = re.split(r"(?<=[.!?])\s+", text)
        joiner = " "
    else:
        parts = text.split(sep)
        joiner = sep

    if len(parts) == 1:
        return _split_recursive(text, chunk_size, rest_seps)

    chunks: List[str] = []
    current = ""

    for part in parts:
        part = part.strip()
        if not part:
            continue

        if len(part) > chunk_size:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(_split_recursive(part, chunk_size, rest_seps))
            continue

        candidate = f"{current}{joiner}{part}" if current else part
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                chunks.append(current)
            current = part

    if current:
        chunks.append(current)

    return chunks


def _apply_overlap(
    chunks: List[str], chunk_size: int, chunk_overlap: int
) -> List[str]:
    """Prepends a short tail from the previous chunk while staying within chunk_size."""
    if chunk_overlap <= 0 or len(chunks) <= 1:
        return chunks

    overlapped = [chunks[0]]
    for prev, curr in zip(chunks, chunks[1:]):
        max_tail = min(chunk_overlap, chunk_size - len(curr) - 1)
        if max_tail <= 0:
            overlapped.append(curr)
            continue

        tail = prev[-max_tail:]
        if len(prev) > max_tail and not prev[-max_tail - 1].isspace():
            match = re.search(r"\s+", tail)
            if not match:
                overlapped.append(curr)
                continue
            tail = tail[match.end() :]

        tail = tail.strip()
        if not tail:
            overlapped.append(curr)
            continue

        overlapped.append(f"{tail}\n{curr}")

    return overlapped


def chunk_text(
    text: str,
    chunk_size: int = 1500,
    chunk_overlap: int = 150,
) -> List[str]:
    """
    Splits text by paragraphs, lines, sentences, and spaces,
    enforcing chunk_size across PDF, DOCX, PPTX, HTML, and TXT inputs.
    """
    with logfire.span("✂️ Text Chunking", text_length=len(text)):
        if not text or not text.strip():
            return []

        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be between 0 and chunk_size - 1")

        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        separators = ("\n\n", "\n", "sentence", " ")

        chunks = _split_recursive(normalized, chunk_size, separators)
        chunks = _apply_overlap(chunks, chunk_size, chunk_overlap)

        valid_chunks = [c for c in chunks if c.strip()]
        logfire.info(f"✅ Generated {len(valid_chunks)} chunks")
        return valid_chunks