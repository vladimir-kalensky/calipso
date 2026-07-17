from pydantic import BaseModel, Field


class RetrievedChunk(BaseModel):
    chunk_id: str
    document_id: str
    content: str
    score: float
    metadata: dict = Field(default_factory=dict)


class Retriever:
    """Retrieves relevant document chunks via vector similarity search."""

    def __init__(self, top_k: int = 5):
        self.top_k = top_k

    def build_context(self, chunks: list[RetrievedChunk]) -> str:
        if not chunks:
            return ""

        parts = []
        for i, chunk in enumerate(chunks, 1):
            source = chunk.metadata.get("filename", chunk.document_id)
            parts.append(f"[{i}] (source: {source})\n{chunk.content}")

        return "\n\n---\n\n".join(parts)

    def build_rag_messages(
        self, query: str, chunks: list[RetrievedChunk], system_prompt: str | None = None
    ) -> list[dict]:
        context = self.build_context(chunks)
        system = system_prompt or (
            "You are a helpful assistant. Answer based on the provided context. "
            "Cite sources using [N] notation. If the context doesn't contain the answer, say so."
        )

        user_content = f"Context:\n{context}\n\nQuestion: {query}" if context else query

        return [
            {"role": "system", "content": system},
            {"role": "user", "content": user_content},
        ]
