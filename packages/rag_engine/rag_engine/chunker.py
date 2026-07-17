from pydantic import BaseModel


class TextChunk(BaseModel):
    text: str
    index: int
    start_char: int
    end_char: int
    metadata: dict = {}


def chunk_text(
    text: str,
    chunk_size: int = 512,
    chunk_overlap: int = 64,
    metadata: dict | None = None,
) -> list[TextChunk]:
    """Split text into overlapping chunks by character count with word-boundary awareness."""
    if not text.strip():
        return []

    meta = metadata or {}
    chunks: list[TextChunk] = []
    start = 0
    index = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        if end < len(text):
            boundary = text.rfind(" ", start, end)
            if boundary > start + chunk_size // 2:
                end = boundary

        chunk_content = text[start:end].strip()
        if chunk_content:
            chunks.append(
                TextChunk(
                    text=chunk_content,
                    index=index,
                    start_char=start,
                    end_char=end,
                    metadata={**meta, "chunk_index": index},
                )
            )
            index += 1

        if end >= len(text):
            break
        start = max(end - chunk_overlap, start + 1)

    return chunks
