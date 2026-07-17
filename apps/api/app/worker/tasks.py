import asyncio
import uuid
from datetime import UTC, datetime

from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.models import Connector, Document, DocumentChunk
from app.worker.celery_app import celery_app
from connectors import GoogleDriveConnector
from rag_engine import DocumentIndexer
from storage import MinIOStorage
from llm_router import LLMRouter


def _get_sync_session() -> Session:
    sync_url = settings.database_url.replace("+asyncpg", "")
    engine = create_engine(sync_url)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()


def _get_storage() -> MinIOStorage:
    return MinIOStorage(
        endpoint=settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        bucket=settings.minio_bucket,
        secure=settings.minio_secure,
    )


def _get_indexer() -> DocumentIndexer:
    router = LLMRouter(
        openai_api_key=settings.openai_api_key or None,
        anthropic_api_key=settings.anthropic_api_key or None,
        deepseek_api_key=settings.deepseek_api_key or None,
        deepseek_base_url=settings.deepseek_base_url,
        ollama_base_url=settings.ollama_base_url,
    )
    return DocumentIndexer(
        llm_router=router,
        embedding_provider=settings.default_embedding_provider,
        embedding_model=settings.default_embedding_model,
        chunk_size=settings.rag_chunk_size,
        chunk_overlap=settings.rag_chunk_overlap,
    )


@celery_app.task(name="index_document")
def index_document_task(document_id: str):
    asyncio.run(_index_document(document_id))


async def _index_document(document_id: str):
    db = _get_sync_session()
    try:
        doc = db.execute(select(Document).where(Document.id == uuid.UUID(document_id))).scalar_one_or_none()
        if not doc:
            return

        doc.index_status = "indexing"
        db.commit()

        storage = _get_storage()
        content = await storage.download(doc.storage_key)

        indexer = _get_indexer()
        chunk_records, result = await indexer.process(
            document_id=str(doc.id),
            content=content,
            filename=doc.filename,
            content_type=doc.content_type,
        )

        db.execute(
            text("DELETE FROM document_chunks WHERE document_id = :doc_id"),
            {"doc_id": str(doc.id)},
        )

        for record in chunk_records:
            chunk = DocumentChunk(
                document_id=doc.id,
                chunk_index=record["chunk_index"],
                content=record["content"],
                embedding=record["embedding"],
                metadata_=record["metadata"],
            )
            db.add(chunk)

        doc.index_status = result.status if result.chunks_count > 0 else "empty"
        doc.index_error = None
        db.commit()
    except Exception as e:
        doc = db.execute(select(Document).where(Document.id == uuid.UUID(document_id))).scalar_one_or_none()
        if doc:
            doc.index_status = "failed"
            doc.index_error = str(e)
            db.commit()
        raise
    finally:
        db.close()


@celery_app.task(name="sync_google_drive")
def sync_google_drive_task(connector_id: str):
    asyncio.run(_sync_google_drive(connector_id))


async def _sync_google_drive(connector_id: str):
    db = _get_sync_session()
    try:
        connector = db.execute(
            select(Connector).where(Connector.id == uuid.UUID(connector_id))
        ).scalar_one_or_none()
        if not connector or connector.type != "google_drive":
            return

        gdrive = GoogleDriveConnector(
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            redirect_uri=settings.google_redirect_uri,
        )

        changed_files, new_token = await gdrive.sync_changes(
            connector.credentials, connector.sync_token
        )
        connector.sync_token = new_token
        connector.last_sync_at = datetime.now(UTC)

        storage = _get_storage()

        for remote_file in changed_files:
            if remote_file.is_folder:
                continue

            existing = db.execute(
                select(Document).where(
                    Document.source == "google_drive",
                    Document.source_id == remote_file.id,
                    Document.workspace_id == connector.workspace_id,
                )
            ).scalar_one_or_none()

            content, filename, mime_type = await gdrive.download_file(
                connector.credentials, remote_file.id
            )

            if existing:
                await storage.delete(existing.storage_key)
                storage_key = f"{connector.workspace_id}/{uuid.uuid4()}/{filename}"
                await storage.upload(storage_key, content, mime_type)
                existing.filename = filename
                existing.content_type = mime_type
                existing.size = len(content)
                existing.storage_key = storage_key
                existing.index_status = "pending"
                db.commit()
                index_document_task.delay(str(existing.id))
            else:
                storage_key = f"{connector.workspace_id}/{uuid.uuid4()}/{filename}"
                await storage.upload(storage_key, content, mime_type)
                doc = Document(
                    workspace_id=connector.workspace_id,
                    owner_id=connector.owner_id,
                    filename=filename,
                    content_type=mime_type,
                    size=len(content),
                    storage_key=storage_key,
                    source="google_drive",
                    source_id=remote_file.id,
                    index_status="pending",
                )
                db.add(doc)
                db.commit()
                index_document_task.delay(str(doc.id))

        db.commit()
    finally:
        db.close()
