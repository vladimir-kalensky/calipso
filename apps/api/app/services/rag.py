from uuid import UUID

from llm_router import LLMRouter
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from rag_engine import DocumentIndexer, Retriever, RetrievedChunk


def get_llm_router() -> LLMRouter:
    return LLMRouter(
        openai_api_key=settings.openai_api_key or None,
        anthropic_api_key=settings.anthropic_api_key or None,
        deepseek_api_key=settings.deepseek_api_key or None,
        deepseek_base_url=settings.deepseek_base_url,
        ollama_base_url=settings.ollama_base_url,
    )


def get_indexer() -> DocumentIndexer:
    return DocumentIndexer(
        llm_router=get_llm_router(),
        embedding_provider=settings.default_embedding_provider,
        embedding_model=settings.default_embedding_model,
        chunk_size=settings.rag_chunk_size,
        chunk_overlap=settings.rag_chunk_overlap,
    )


async def search_chunks(
    db: AsyncSession,
    query_embedding: list[float],
    workspace_id: UUID,
    top_k: int | None = None,
) -> list[RetrievedChunk]:
    k = top_k or settings.rag_top_k
    embedding_str = "[" + ",".join(str(v) for v in query_embedding) + "]"

    sql = text("""
        SELECT dc.id, dc.document_id, dc.content, dc.metadata,
               1 - (dc.embedding <=> :embedding::vector) AS score
        FROM document_chunks dc
        JOIN documents d ON d.id = dc.document_id
        WHERE d.workspace_id = :workspace_id
          AND d.index_status = 'indexed'
        ORDER BY dc.embedding <=> :embedding::vector
        LIMIT :top_k
    """)

    result = await db.execute(
        sql,
        {"embedding": embedding_str, "workspace_id": str(workspace_id), "top_k": k},
    )

    chunks = []
    for row in result:
        chunks.append(
            RetrievedChunk(
                chunk_id=str(row.id),
                document_id=str(row.document_id),
                content=row.content,
                score=float(row.score),
                metadata=row.metadata or {},
            )
        )
    return chunks


async def embed_query(query: str) -> list[float]:
    router = get_llm_router()
    response = await router.embed(
        [query], settings.default_embedding_provider, settings.default_embedding_model
    )
    return response.embeddings[0]
