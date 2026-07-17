from pydantic import BaseModel, Field

from llm_router import LLMRouter
from rag_engine.chunker import chunk_text
from rag_engine.parser import parse_document


class IndexResult(BaseModel):
    document_id: str
    chunks_count: int
    status: str = "indexed"


class DocumentIndexer:
    """Orchestrates document parsing, chunking, and embedding generation."""

    def __init__(
        self,
        llm_router: LLMRouter,
        embedding_provider: str = "openai",
        embedding_model: str = "text-embedding-3-small",
        chunk_size: int = 512,
        chunk_overlap: int = 64,
    ):
        self.llm_router = llm_router
        self.embedding_provider = embedding_provider
        self.embedding_model = embedding_model
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    async def process(
        self,
        document_id: str,
        content: bytes,
        filename: str,
        content_type: str,
    ) -> tuple[list[dict], IndexResult]:
        parsed = parse_document(content, filename, content_type)
        chunks = chunk_text(
            parsed.text,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            metadata={"document_id": document_id, "filename": filename, **parsed.metadata},
        )

        if not chunks:
            return [], IndexResult(document_id=document_id, chunks_count=0, status="empty")

        texts = [c.text for c in chunks]
        embedding_response = await self.llm_router.embed(
            texts, self.embedding_provider, self.embedding_model
        )

        chunk_records = []
        for chunk, embedding in zip(chunks, embedding_response.embeddings):
            chunk_records.append(
                {
                    "document_id": document_id,
                    "chunk_index": chunk.index,
                    "content": chunk.text,
                    "embedding": embedding,
                    "metadata": chunk.metadata,
                }
            )

        return chunk_records, IndexResult(
            document_id=document_id,
            chunks_count=len(chunk_records),
            status="indexed",
        )
