import asyncio
import io
from datetime import datetime, timezone

from minio import Minio

from storage.base import StorageBackend, StoredObject


class MinIOStorage(StorageBackend):
    """S3-compatible storage backend using MinIO."""

    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        secure: bool = False,
    ):
        self.bucket = bucket
        self.client = Minio(
            endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure,
        )
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)

    async def upload(
        self, key: str, data: bytes, content_type: str = "application/octet-stream"
    ) -> StoredObject:
        def _upload():
            result = self.client.put_object(
                self.bucket,
                key,
                io.BytesIO(data),
                length=len(data),
                content_type=content_type,
            )
            return StoredObject(
                key=key,
                size=len(data),
                content_type=content_type,
                etag=result.etag,
                last_modified=datetime.now(timezone.utc),
            )

        return await asyncio.to_thread(_upload)

    async def download(self, key: str) -> bytes:
        def _download():
            response = self.client.get_object(self.bucket, key)
            try:
                return response.read()
            finally:
                response.close()
                response.release_conn()

        return await asyncio.to_thread(_download)

    async def delete(self, key: str) -> None:
        await asyncio.to_thread(self.client.remove_object, self.bucket, key)

    async def exists(self, key: str) -> bool:
        def _exists():
            try:
                self.client.stat_object(self.bucket, key)
                return True
            except Exception:
                return False

        return await asyncio.to_thread(_exists)

    async def list_objects(self, prefix: str = "") -> list[StoredObject]:
        def _list():
            objects = self.client.list_objects(self.bucket, prefix=prefix, recursive=True)
            return [
                StoredObject(
                    key=obj.object_name,
                    size=obj.size,
                    content_type="application/octet-stream",
                    last_modified=obj.last_modified,
                    etag=obj.etag,
                )
                for obj in objects
            ]

        return await asyncio.to_thread(_list)

    async def get_presigned_url(self, key: str, expires: int = 3600) -> str:
        from datetime import timedelta

        def _presign():
            return self.client.presigned_get_object(
                self.bucket, key, expires=timedelta(seconds=expires)
            )

        return await asyncio.to_thread(_presign)
