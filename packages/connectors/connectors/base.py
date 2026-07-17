from abc import ABC, abstractmethod
from datetime import datetime

from pydantic import BaseModel


class RemoteFile(BaseModel):
    id: str
    name: str
    mime_type: str
    size: int | None = None
    modified_at: datetime | None = None
    parent_id: str | None = None
    is_folder: bool = False


class ConnectorBackend(ABC):
    name: str = "base"

    @abstractmethod
    def get_auth_url(self, state: str) -> str:
        ...

    @abstractmethod
    async def handle_callback(self, code: str) -> dict:
        """Returns token data to persist."""

    @abstractmethod
    async def list_files(self, folder_id: str | None = None) -> list[RemoteFile]:
        ...

    @abstractmethod
    async def download_file(self, file_id: str) -> tuple[bytes, str, str]:
        """Returns (content, filename, mime_type)."""

    @abstractmethod
    async def sync_changes(self, page_token: str | None = None) -> tuple[list[RemoteFile], str]:
        """Returns changed files and new page token."""
