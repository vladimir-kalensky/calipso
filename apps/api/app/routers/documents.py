import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, get_storage
from app.models import Document, User, WorkspaceMember
from app.schemas import DocumentResponse
from app.worker.tasks import index_document_task
from storage import MinIOStorage

router = APIRouter(prefix="/documents", tags=["documents"])


async def _check_workspace_access(db: AsyncSession, user_id, workspace_id) -> None:
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.user_id == user_id,
            WorkspaceMember.workspace_id == workspace_id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    workspace_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    storage: MinIOStorage = Depends(get_storage),
):
    await _check_workspace_access(db, current_user.id, workspace_id)

    content = await file.read()
    storage_key = f"{workspace_id}/{uuid.uuid4()}/{file.filename}"

    await storage.upload(storage_key, content, file.content_type or "application/octet-stream")

    doc = Document(
        workspace_id=workspace_id,
        owner_id=current_user.id,
        filename=file.filename or "unnamed",
        content_type=file.content_type or "application/octet-stream",
        size=len(content),
        storage_key=storage_key,
        source="upload",
        index_status="pending",
    )
    db.add(doc)
    await db.flush()

    index_document_task.delay(str(doc.id))

    return doc


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    workspace_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_workspace_access(db, current_user.id, workspace_id)

    result = await db.execute(
        select(Document)
        .where(Document.workspace_id == workspace_id)
        .order_by(Document.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    await _check_workspace_access(db, current_user.id, doc.workspace_id)
    return doc


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    storage: MinIOStorage = Depends(get_storage),
):
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    await _check_workspace_access(db, current_user.id, doc.workspace_id)
    await storage.delete(doc.storage_key)
    await db.delete(doc)
