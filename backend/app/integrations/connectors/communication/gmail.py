"""
Gmail Connector
Integrates with Gmail API for email processing and automation.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import base64
import aiohttp
import structlog
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

from app.integrations.base import (
    OAuthConnector, ConnectorConfig, ConnectorStatus,
    DataDirection, register_connector
)

logger = structlog.get_logger()


@register_connector
class GmailConnector(OAuthConnector):
    """
    Gmail API Connector.
    
    Capabilities:
    - Read emails
    - Send emails
    - Search emails
    - Manage labels
    - Process attachments
    """
    
    connector_type = "gmail"
    display_name = "Gmail"
    description = "Connect to Gmail for email processing"
    supported_directions = [DataDirection.INBOUND, DataDirection.OUTBOUND]
    
    # OAuth settings
    auth_url = "https://accounts.google.com/o/oauth2/auth"
    token_url = "https://oauth2.googleapis.com/token"
    oauth_scopes = [
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.send",
        "https://www.googleapis.com/auth/gmail.labels",
    ]
    
    # API settings
    BASE_URL = "https://gmail.googleapis.com/gmail/v1"
    
    async def connect(self) -> bool:
        """Connect to Gmail API."""
        self.status = ConnectorStatus.CONNECTING
        
        try:
            if self.config.credentials.get("access_token"):
                self._access_token = self.config.credentials["access_token"]
                self._refresh_token = self.config.credentials.get("refresh_token")
                
                if await self.ensure_valid_token():
                    self.status = ConnectorStatus.CONNECTED
                    return True
            
            self.status = ConnectorStatus.DISCONNECTED
            return False
            
        except Exception as e:
            self.logger.error("connection_failed", error=str(e))
            self.status = ConnectorStatus.ERROR
            return False
    
    async def disconnect(self) -> bool:
        """Disconnect from Gmail."""
        self._access_token = None
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test the Gmail connection."""
        try:
            if not await self.connect():
                return {
                    "success": False,
                    "message": "Failed to connect. OAuth authorization required."
                }
            
            # Get profile
            profile = await self._make_request("GET", "users/me/profile")
            
            if profile:
                return {
                    "success": True,
                    "message": "Connected successfully",
                    "email": profile.get("emailAddress"),
                    "messages_total": profile.get("messagesTotal"),
                }
            
            return {"success": False, "message": "Failed to fetch profile"}
            
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    async def fetch_data(
        self,
        resource_type: str,
        query: Optional[Dict[str, Any]] = None,
        cursor: Optional[str] = None,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch emails from Gmail."""
        params = {
            "maxResults": min(limit, 100),
        }
        
        if cursor:
            params["pageToken"] = cursor
        
        # Build query string
        q_parts = []
        
        if query:
            if "from" in query:
                q_parts.append(f"from:{query['from']}")
            if "to" in query:
                q_parts.append(f"to:{query['to']}")
            if "subject" in query:
                q_parts.append(f"subject:{query['subject']}")
            if "after" in query:
                q_parts.append(f"after:{query['after']}")
            if "before" in query:
                q_parts.append(f"before:{query['before']}")
            if "has_attachment" in query and query["has_attachment"]:
                q_parts.append("has:attachment")
            if "label" in query:
                q_parts.append(f"label:{query['label']}")
            if "is_unread" in query and query["is_unread"]:
                q_parts.append("is:unread")
            if "search" in query:
                q_parts.append(query["search"])
        
        if q_parts:
            params["q"] = " ".join(q_parts)
        
        result = await self._make_request("GET", "users/me/messages", params=params)
        
        if not result:
            return [], None
        
        messages = result.get("messages", [])
        next_cursor = result.get("nextPageToken")
        
        # Fetch full message details if needed
        if query and query.get("full_details", False):
            detailed_messages = []
            for msg in messages:
                full_msg = await self.get_message(msg["id"])
                if full_msg:
                    detailed_messages.append(full_msg)
            return detailed_messages, next_cursor
        
        return messages, next_cursor
    
    async def get_syncable_resources(self) -> List[str]:
        """Get syncable resources."""
        return ["messages", "threads", "labels"]
    
    async def get_message(
        self,
        message_id: str,
        format: str = "full"
    ) -> Optional[Dict[str, Any]]:
        """Get a single message with full details."""
        result = await self._make_request(
            "GET",
            f"users/me/messages/{message_id}",
            params={"format": format}
        )
        
        if result:
            return self._parse_message(result)
        return None
    
    async def search_messages(
        self,
        query: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Search for messages using Gmail query syntax."""
        messages = []
        cursor = None
        
        while len(messages) < limit:
            batch, next_cursor = await self.fetch_data(
                "messages",
                {"search": query},
                cursor,
                min(100, limit - len(messages))
            )
            
            # Get full details
            for msg in batch:
                full = await self.get_message(msg.get("id", msg))
                if full:
                    messages.append(full)
            
            if not next_cursor or len(messages) >= limit:
                break
            cursor = next_cursor
        
        return messages
    
    async def send_message(
        self,
        to: str,
        subject: str,
        body: str,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        html: bool = False,
        attachments: Optional[List[Dict[str, Any]]] = None
    ) -> Optional[Dict[str, Any]]:
        """Send an email."""
        # Build MIME message
        if attachments:
            message = MIMEMultipart()
            if html:
                message.attach(MIMEText(body, "html"))
            else:
                message.attach(MIMEText(body, "plain"))
            
            for attachment in attachments:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(attachment["data"])
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f"attachment; filename={attachment['filename']}"
                )
                message.attach(part)
        else:
            if html:
                message = MIMEText(body, "html")
            else:
                message = MIMEText(body, "plain")
        
        message["to"] = to
        message["subject"] = subject
        
        if cc:
            message["cc"] = ", ".join(cc)
        if bcc:
            message["bcc"] = ", ".join(bcc)
        
        # Encode and send
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        
        result = await self._make_request(
            "POST",
            "users/me/messages/send",
            json_data={"raw": raw}
        )
        
        return result
    
    async def get_labels(self) -> List[Dict[str, Any]]:
        """Get all labels."""
        result = await self._make_request("GET", "users/me/labels")
        return result.get("labels", []) if result else []
    
    async def add_label(
        self,
        message_id: str,
        label_ids: List[str]
    ) -> Optional[Dict[str, Any]]:
        """Add labels to a message."""
        return await self._make_request(
            "POST",
            f"users/me/messages/{message_id}/modify",
            json_data={"addLabelIds": label_ids}
        )
    
    async def get_attachment(
        self,
        message_id: str,
        attachment_id: str
    ) -> Optional[bytes]:
        """Download an attachment."""
        result = await self._make_request(
            "GET",
            f"users/me/messages/{message_id}/attachments/{attachment_id}"
        )
        
        if result and result.get("data"):
            return base64.urlsafe_b64decode(result["data"])
        return None
    
    def _parse_message(self, raw_message: Dict[str, Any]) -> Dict[str, Any]:
        """Parse a raw Gmail message into a structured format."""
        headers = {}
        payload = raw_message.get("payload", {})
        
        for header in payload.get("headers", []):
            name = header.get("name", "").lower()
            headers[name] = header.get("value")
        
        # Get body
        body = ""
        if "parts" in payload:
            for part in payload["parts"]:
                if part.get("mimeType") == "text/plain":
                    data = part.get("body", {}).get("data", "")
                    if data:
                        body = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
                        break
        else:
            data = payload.get("body", {}).get("data", "")
            if data:
                body = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
        
        # Get attachments info
        attachments = []
        if "parts" in payload:
            for part in payload["parts"]:
                if part.get("filename"):
                    attachments.append({
                        "filename": part["filename"],
                        "mimeType": part.get("mimeType"),
                        "size": part.get("body", {}).get("size", 0),
                        "attachmentId": part.get("body", {}).get("attachmentId"),
                    })
        
        return {
            "id": raw_message.get("id"),
            "thread_id": raw_message.get("threadId"),
            "from": headers.get("from"),
            "to": headers.get("to"),
            "cc": headers.get("cc"),
            "subject": headers.get("subject"),
            "date": headers.get("date"),
            "body": body,
            "snippet": raw_message.get("snippet"),
            "labels": raw_message.get("labelIds", []),
            "attachments": attachments,
        }
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Optional[Dict]:
        """Make an API request to Gmail."""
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
                        "gmail_api_error",
                        status=response.status,
                        error=error
                    )
                    return None
