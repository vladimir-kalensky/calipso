from abc import ABC, abstractmethod
from datetime import datetime

from pydantic import BaseModel


class StoredObject(BaseModel):
    key: str
    size: int
    content_type: str
    last_modified: datetime | None = None
    etag: str | None = None


class StorageBackend(ABC):
    @abstractmethod
    async def upload(
        self, key: str, data: bytes, content_type: str = "application/octet-stream"
    ) -> StoredObject:
        ...

    @abstractmethod
    async def download(self, key: str) -> bytes:
        ...

    @abstractmethod
    async def delete(self, key: str) -> None:
        ...

    @abstractmethod
    async def exists(self, key: str) -> bool:
        ...

    @abstractmethod
    async def list_objects(self, prefix: str = "") -> list[StoredObject]:
        ...

    @abstractmethod
    async def get_presigned_url(self, key: str, expires: int = 3600) -> str:
        ...
