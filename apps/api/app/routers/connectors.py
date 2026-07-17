import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user, get_storage
from app.models import Connector, Document, User, WorkspaceMember
from app.schemas import ConnectorResponse, GoogleDriveAuthResponse
from app.worker.tasks import index_document_task, sync_google_drive_task
from connectors import GoogleDriveConnector
from storage import MinIOStorage

router = APIRouter(prefix="/connectors", tags=["connectors"])


def _get_google_connector() -> GoogleDriveConnector:
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(status_code=503, detail="Google Drive connector is not configured")
    return GoogleDriveConnector(
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        redirect_uri=settings.google_redirect_uri,
    )


@router.get("/google-drive/auth", response_model=GoogleDriveAuthResponse)
async def google_drive_auth(
    workspace_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.user_id == current_user.id,
            WorkspaceMember.workspace_id == workspace_id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")

    connector = _get_google_connector()
    state = f"{workspace_id}:{current_user.id}"
    return GoogleDriveAuthResponse(auth_url=connector.get_auth_url(state))


@router.get("/google-drive/callback")
async def google_drive_callback(
    code: str = Query(...),
    state: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    try:
        workspace_id_str, user_id_str = state.split(":")
        workspace_id = uuid.UUID(workspace_id_str)
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid state")

    connector = _get_google_connector()
    token_data = await connector.handle_callback(code)

    record = Connector(
        workspace_id=workspace_id,
        owner_id=user_id,
        type="google_drive",
        name="Google Drive",
        credentials=token_data,
        is_active=True,
    )
    db.add(record)
    await db.flush()

    sync_google_drive_task.delay(str(record.id))

    return RedirectResponse(url=f"{settings.web_url}/connectors?connected=google_drive")


@router.get("", response_model=list[ConnectorResponse])
async def list_connectors(
    workspace_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.user_id == current_user.id,
            WorkspaceMember.workspace_id == workspace_id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")

    connectors = await db.execute(
        select(Connector)
        .where(Connector.workspace_id == workspace_id, Connector.is_active.is_(True))
        .order_by(Connector.created_at.desc())
    )
    return connectors.scalars().all()


@router.post("/{connector_id}/sync", status_code=status.HTTP_202_ACCEPTED)
async def sync_connector(
    connector_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Connector).where(Connector.id == connector_id))
    connector = result.scalar_one_or_none()
    if not connector:
        raise HTTPException(status_code=404, detail="Connector not found")

    sync_google_drive_task.delay(str(connector.id))
    return {"status": "sync_started"}


@router.get("/google-drive/files")
async def list_google_drive_files(
    connector_id: uuid.UUID,
    folder_id: str | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Connector).where(Connector.id == connector_id))
    connector_record = result.scalar_one_or_none()
    if not connector_record or connector_record.type != "google_drive":
        raise HTTPException(status_code=404, detail="Connector not found")

    gdrive = _get_google_connector()
    files = await gdrive.list_files(connector_record.credentials, folder_id)
    return [f.model_dump() for f in files]


@router.post("/google-drive/import/{file_id}", status_code=status.HTTP_201_CREATED)
async def import_google_drive_file(
    connector_id: uuid.UUID,
    file_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    storage: MinIOStorage = Depends(get_storage),
):
    result = await db.execute(select(Connector).where(Connector.id == connector_id))
    connector_record = result.scalar_one_or_none()
    if not connector_record:
        raise HTTPException(status_code=404, detail="Connector not found")

    gdrive = _get_google_connector()
    content, filename, mime_type = await gdrive.download_file(
        connector_record.credentials, file_id
    )

    storage_key = f"{connector_record.workspace_id}/{uuid.uuid4()}/{filename}"
    await storage.upload(storage_key, content, mime_type)

    doc = Document(
        workspace_id=connector_record.workspace_id,
        owner_id=current_user.id,
        filename=filename,
        content_type=mime_type,
        size=len(content),
        storage_key=storage_key,
        source="google_drive",
        source_id=file_id,
        index_status="pending",
    )
    db.add(doc)
    await db.flush()

    index_document_task.delay(str(doc.id))
    return {"document_id": str(doc.id), "filename": filename}
