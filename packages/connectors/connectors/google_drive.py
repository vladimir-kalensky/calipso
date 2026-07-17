import io
from datetime import datetime, timezone

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from connectors.base import ConnectorBackend, RemoteFile

SCOPES = [
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/drive.metadata.readonly",
]

EXPORT_MIME_MAP = {
    "application/vnd.google-apps.document": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".docx",
    ),
    "application/vnd.google-apps.spreadsheet": (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".xlsx",
    ),
    "application/vnd.google-apps.presentation": (
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".pptx",
    ),
}


class GoogleDriveConnector(ConnectorBackend):
    name = "google_drive"

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
    ):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri

    def _client_config(self) -> dict:
        return {
            "web": {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [self.redirect_uri],
            }
        }

    def get_auth_url(self, state: str) -> str:
        flow = Flow.from_client_config(
            self._client_config(),
            scopes=SCOPES,
            redirect_uri=self.redirect_uri,
        )
        auth_url, _ = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent",
            state=state,
        )
        return auth_url

    async def handle_callback(self, code: str) -> dict:
        flow = Flow.from_client_config(
            self._client_config(),
            scopes=SCOPES,
            redirect_uri=self.redirect_uri,
        )
        flow.fetch_token(code=code)
        creds = flow.credentials
        return {
            "token": creds.token,
            "refresh_token": creds.refresh_token,
            "token_uri": creds.token_uri,
            "client_id": creds.client_id,
            "client_secret": creds.client_secret,
            "scopes": list(creds.scopes) if creds.scopes else SCOPES,
        }

    def _build_service(self, token_data: dict):
        creds = Credentials(
            token=token_data["token"],
            refresh_token=token_data.get("refresh_token"),
            token_uri=token_data.get("token_uri", "https://oauth2.googleapis.com/token"),
            client_id=token_data.get("client_id", self.client_id),
            client_secret=token_data.get("client_secret", self.client_secret),
            scopes=token_data.get("scopes", SCOPES),
        )
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        return build("drive", "v3", credentials=creds), creds

    async def list_files(
        self, token_data: dict, folder_id: str | None = None
    ) -> list[RemoteFile]:
        service, _ = self._build_service(token_data)
        query = "trashed = false"
        if folder_id:
            query += f" and '{folder_id}' in parents"

        results = (
            service.files()
            .list(
                q=query,
                pageSize=100,
                fields="files(id, name, mimeType, size, modifiedTime, parents)",
            )
            .execute()
        )

        files = []
        for f in results.get("files", []):
            is_folder = f["mimeType"] == "application/vnd.google-apps.folder"
            files.append(
                RemoteFile(
                    id=f["id"],
                    name=f["name"],
                    mime_type=f["mimeType"],
                    size=int(f["size"]) if f.get("size") else None,
                    modified_at=datetime.fromisoformat(
                        f["modifiedTime"].replace("Z", "+00:00")
                    )
                    if f.get("modifiedTime")
                    else None,
                    parent_id=f["parents"][0] if f.get("parents") else None,
                    is_folder=is_folder,
                )
            )
        return files

    async def download_file(self, token_data: dict, file_id: str) -> tuple[bytes, str, str]:
        service, _ = self._build_service(token_data)

        meta = service.files().get(fileId=file_id, fields="name,mimeType").execute()
        mime_type = meta["mimeType"]
        filename = meta["name"]

        buffer = io.BytesIO()

        if mime_type in EXPORT_MIME_MAP:
            export_mime, ext = EXPORT_MIME_MAP[mime_type]
            if not filename.endswith(ext):
                filename += ext
            request = service.files().export_media(fileId=file_id, mimeType=export_mime)
            mime_type = export_mime
        else:
            request = service.files().get_media(fileId=file_id)

        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()

        return buffer.getvalue(), filename, mime_type

    async def sync_changes(
        self, token_data: dict, page_token: str | None = None
    ) -> tuple[list[RemoteFile], str]:
        service, _ = self._build_service(token_data)

        if not page_token:
            token_resp = service.changes().getStartPageToken().execute()
            page_token = token_resp["startPageToken"]

        results = (
            service.changes()
            .list(
                pageToken=page_token,
                spaces="drive",
                fields="nextPageToken, newStartPageToken, changes(fileId, removed, file(id, name, mimeType, size, modifiedTime, parents))",
            )
            .execute()
        )

        changed_files = []
        for change in results.get("changes", []):
            if change.get("removed"):
                continue
            f = change.get("file")
            if not f:
                continue
            is_folder = f["mimeType"] == "application/vnd.google-apps.folder"
            changed_files.append(
                RemoteFile(
                    id=f["id"],
                    name=f["name"],
                    mime_type=f["mimeType"],
                    size=int(f["size"]) if f.get("size") else None,
                    modified_at=datetime.fromisoformat(
                        f["modifiedTime"].replace("Z", "+00:00")
                    )
                    if f.get("modifiedTime")
                    else None,
                    parent_id=f["parents"][0] if f.get("parents") else None,
                    is_folder=is_folder,
                )
            )

        new_token = results.get("newStartPageToken") or results.get("nextPageToken", page_token)
        return changed_files, new_token
