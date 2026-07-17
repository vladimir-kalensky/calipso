from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


# ── Auth ───────────────────────────────────────────────────

class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = ""


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    is_admin: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Workspace ──────────────────────────────────────────────

class WorkspaceCreate(BaseModel):
    name: str
    slug: str
    description: str = ""


class WorkspaceResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    description: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Document ───────────────────────────────────────────────

class DocumentResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    filename: str
    content_type: str
    size: int
    source: str
    index_status: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Chat ───────────────────────────────────────────────────

class ChatCreate(BaseModel):
    workspace_id: UUID
    title: str = "New Chat"
    skill_id: UUID | None = None
    llm_provider: str | None = None
    llm_model: str | None = None
    use_rag: bool = True


class ChatMessageCreate(BaseModel):
    content: str


class ChatMessageResponse(BaseModel):
    id: UUID
    role: str
    content: str
    created_at: datetime
    metadata: dict = Field(default_factory=dict, validation_alias="metadata_")

    model_config = {"from_attributes": True}


class ChatResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    title: str
    llm_provider: str
    llm_model: str
    use_rag: bool
    created_at: datetime
    messages: list[ChatMessageResponse] = []

    model_config = {"from_attributes": True}


# ── Skill ──────────────────────────────────────────────────

class SkillCreate(BaseModel):
    name: str
    description: str = ""
    definition: str  # YAML
    workspace_id: UUID | None = None
    scope: str = "personal"


class SkillResponse(BaseModel):
    id: UUID
    name: str
    description: str
    definition: str
    scope: str
    is_active: bool
    version: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Connector ──────────────────────────────────────────────

class ConnectorResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    type: str
    name: str
    is_active: bool
    last_sync_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class GoogleDriveAuthResponse(BaseModel):
    auth_url: str


# ── LLM ────────────────────────────────────────────────────

class LLMProvidersResponse(BaseModel):
    providers: dict[str, list[str]]
