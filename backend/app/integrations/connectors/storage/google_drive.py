"""
Google Drive Connector
Integrates with Google Drive API for document storage and sync.
"""
from typing import Dict, Any, List, Optional, BinaryIO
from datetime import datetime
from pathlib import Path
import aiohttp
import io
import structlog

from app.integrations.base import (
    OAuthConnector, ConnectorConfig, ConnectorStatus,
    DataDirection, register_connector
)

logger = structlog.get_logger()


@register_connector
class GoogleDriveConnector(OAuthConnector):
    """
    Google Drive API Connector.
    
    Capabilities:
    - List files and folders
    - Upload documents
    - Download documents
    - Watch for changes
    - Manage permissions
    """
    
    connector_type = "google_drive"
    display_name = "Google Drive"
    description = "Connect to Google Drive for document storage"
    supported_directions = [DataDirection.INBOUND, DataDirection.OUTBOUND]
    
    # OAuth settings
    auth_url = "https://accounts.google.com/o/oauth2/auth"
    token_url = "https://oauth2.googleapis.com/token"
    oauth_scopes = [
        "https://www.googleapis.com/auth/drive.readonly",
        "https://www.googleapis.com/auth/drive.file",
    ]
    
    # API settings
    BASE_URL = "https://www.googleapis.com/drive/v3"
    UPLOAD_URL = "https://www.googleapis.com/upload/drive/v3"
    
    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        self.folder_id = config.settings.get("folder_id")
    
    async def connect(self) -> bool:
        """Connect to Google Drive API."""
        self.status = ConnectorStatus.CONNECTING
        
        try:
            if self.config.credentials.get("access_token"):
                self._access_token = self.config.credentials["access_token"]
                self._refresh_token = self.config.credentials.get("refresh_token")
                
                if await self.ensure_valid_token():
                    self.status = ConnectorStatus.CONNECTED
                    return True
            
            self.logger.warning("no_valid_tokens", message="OAuth flow required")
            self.status = ConnectorStatus.DISCONNECTED
            return False
            
        except Exception as e:
            self.logger.error("connection_failed", error=str(e))
            self.status = ConnectorStatus.ERROR
            return False
    
    async def disconnect(self) -> bool:
        """Disconnect from Google Drive."""
        self._access_token = None
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test the Google Drive connection."""
        try:
            if not await self.connect():
                return {
                    "success": False,
                    "message": "Failed to connect. OAuth authorization required."
                }
            
            # Test by fetching about info
            about = await self._make_request("GET", "about", params={"fields": "user"})
            
            if about:
                return {
                    "success": True,
                    "message": "Connected successfully",
                    "user_email": about.get("user", {}).get("emailAddress"),
                    "user_name": about.get("user", {}).get("displayName"),
                }
            
            return {"success": False, "message": "Failed to fetch account info"}
            
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    async def fetch_data(
        self,
        resource_type: str,
        query: Optional[Dict[str, Any]] = None,
        cursor: Optional[str] = None,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch files from Google Drive."""
        params = {
            "pageSize": limit,
            "fields": "nextPageToken,files(id,name,mimeType,size,createdTime,modifiedTime,parents,webViewLink)",
        }
        
        if cursor:
            params["pageToken"] = cursor
        
        # Build query string
        q_parts = []
        
        if self.folder_id:
            q_parts.append(f"'{self.folder_id}' in parents")
        
        if query:
            if "mime_type" in query:
                q_parts.append(f"mimeType='{query['mime_type']}'")
            if "name_contains" in query:
                q_parts.append(f"name contains '{query['name_contains']}'")
            if "modified_after" in query:
                q_parts.append(f"modifiedTime > '{query['modified_after']}'")
        
        # Default: exclude trashed files
        q_parts.append("trashed=false")
        
        if q_parts:
            params["q"] = " and ".join(q_parts)
        
        result = await self._make_request("GET", "files", params=params)
        
        if not result:
            return [], None
        
        files = result.get("files", [])
        next_cursor = result.get("nextPageToken")
        
        return files, next_cursor
    
    async def get_syncable_resources(self) -> List[str]:
        """Get syncable resource types."""
        return ["files", "folders", "documents", "spreadsheets", "pdfs"]
    
    async def list_files(
        self,
        folder_id: Optional[str] = None,
        mime_type: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """List files in a folder."""
        query = {}
        if mime_type:
            query["mime_type"] = mime_type
        
        old_folder = self.folder_id
        if folder_id:
            self.folder_id = folder_id
        
        try:
            files = []
            cursor = None
            while True:
                batch, next_cursor = await self.fetch_data("files", query, cursor, limit)
                files.extend(batch)
                if not next_cursor or len(files) >= limit:
                    break
                cursor = next_cursor
            return files[:limit]
        finally:
            self.folder_id = old_folder
    
    async def get_file(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Get file metadata."""
        return await self._make_request(
            "GET",
            f"files/{file_id}",
            params={
                "fields": "id,name,mimeType,size,createdTime,modifiedTime,parents,webViewLink,description"
            }
        )
    
    async def download_file(self, file_id: str) -> Optional[bytes]:
        """Download file content."""
        if not await self.ensure_valid_token():
            raise Exception("No valid access token")
        
        url = f"{self.BASE_URL}/files/{file_id}"
        params = {"alt": "media"}
        
        headers = {
            "Authorization": f"Bearer {self._access_token}",
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, params=params) as response:
                if response.status == 200:
                    return await response.read()
                else:
                    self.logger.error(
                        "download_failed",
                        file_id=file_id,
                        status=response.status
                    )
                    return None
    
    async def upload_file(
        self,
        file_content: bytes,
        filename: str,
        mime_type: str = "application/octet-stream",
        folder_id: Optional[str] = None,
        description: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Upload a file to Google Drive."""
        if not await self.ensure_valid_token():
            raise Exception("No valid access token")
        
        # Metadata
        metadata = {
            "name": filename,
            "mimeType": mime_type,
        }
        
        if folder_id or self.folder_id:
            metadata["parents"] = [folder_id or self.folder_id]
        
        if description:
            metadata["description"] = description
        
        # Multipart upload
        import json
        
        boundary = "foo_bar_baz"
        
        body = (
            f"--{boundary}\r\n"
            f"Content-Type: application/json; charset=UTF-8\r\n\r\n"
            f"{json.dumps(metadata)}\r\n"
            f"--{boundary}\r\n"
            f"Content-Type: {mime_type}\r\n\r\n"
        ).encode() + file_content + f"\r\n--{boundary}--".encode()
        
        url = f"{self.UPLOAD_URL}/files?uploadType=multipart"
        
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": f"multipart/related; boundary={boundary}",
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=body) as response:
                if response.status in [200, 201]:
                    return await response.json()
                else:
                    error = await response.text()
                    self.logger.error(
                        "upload_failed",
                        filename=filename,
                        status=response.status,
                        error=error
                    )
                    return None
    
    async def create_folder(
        self,
        name: str,
        parent_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Create a folder."""
        metadata = {
            "name": name,
            "mimeType": "application/vnd.google-apps.folder",
        }
        
        if parent_id or self.folder_id:
            metadata["parents"] = [parent_id or self.folder_id]
        
        return await self._make_request("POST", "files", json_data=metadata)
    
    async def delete_file(self, file_id: str) -> bool:
        """Delete a file or folder."""
        if not await self.ensure_valid_token():
            raise Exception("No valid access token")
        
        url = f"{self.BASE_URL}/files/{file_id}"
        headers = {"Authorization": f"Bearer {self._access_token}"}
        
        async with aiohttp.ClientSession() as session:
            async with session.delete(url, headers=headers) as response:
                return response.status == 204
    
    async def watch_folder(self, folder_id: str, webhook_url: str) -> Dict[str, Any]:
        """Set up a webhook to watch for changes."""
        import uuid
        
        channel_id = str(uuid.uuid4())
        
        request_body = {
            "id": channel_id,
            "type": "web_hook",
            "address": webhook_url,
        }
        
        result = await self._make_request(
            "POST",
            f"files/{folder_id}/watch",
            json_data=request_body
        )
        
        return result or {}
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Optional[Dict]:
        """Make an API request to Google Drive."""
        if not await self.ensure_valid_token():
            raise Exception("No valid access token")
        
        url = f"{self.BASE_URL}/{endpoint}"
        
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Accept": "application/json",
        }
        
        if json_data:
            headers["Content-Type"] = "application/json"
        
        async with aiohttp.ClientSession() as session:
            async with session.request(
                method,
                url,
                headers=headers,
                params=params,
                json=json_data
            ) as response:
                if response.status in [200, 201]:
                    return await response.json()
                elif response.status == 401:
                    if await self.refresh_access_token():
                        return await self._make_request(
                            method, endpoint, params, json_data
                        )
                    raise Exception("Token refresh failed")
                else:
                    error = await response.text()
                    self.logger.error(
                        "drive_api_error",
                        status=response.status,
                        error=error
                    )
                    return None
