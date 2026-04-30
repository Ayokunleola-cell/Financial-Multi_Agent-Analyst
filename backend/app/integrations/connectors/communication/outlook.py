"""
Microsoft Outlook Connector
Integrates with Microsoft Graph API for email and calendar.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import aiohttp
import base64
import structlog

from app.integrations.base import (
    OAuthConnector, ConnectorConfig, ConnectorStatus,
    DataDirection, register_connector
)

logger = structlog.get_logger()


@register_connector
class OutlookConnector(OAuthConnector):
    """
    Microsoft Outlook (Graph API) Connector.
    
    Capabilities:
    - Read emails
    - Send emails
    - Manage calendar
    - Access contacts
    - Manage folders
    """
    
    connector_type = "outlook"
    display_name = "Microsoft Outlook"
    description = "Connect to Outlook via Microsoft Graph"
    supported_directions = [DataDirection.INBOUND, DataDirection.OUTBOUND]
    
    # OAuth settings (Azure AD)
    auth_url = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
    token_url = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
    oauth_scopes = [
        "https://graph.microsoft.com/Mail.Read",
        "https://graph.microsoft.com/Mail.Send",
        "https://graph.microsoft.com/Calendars.ReadWrite",
        "https://graph.microsoft.com/Contacts.Read",
        "offline_access",
    ]
    
    # API settings
    BASE_URL = "https://graph.microsoft.com/v1.0"
    
    async def connect(self) -> bool:
        """Connect to Microsoft Graph API."""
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
        """Disconnect from Outlook."""
        self._access_token = None
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test the Outlook connection."""
        try:
            if not await self.connect():
                return {
                    "success": False,
                    "message": "Failed to connect. OAuth authorization required."
                }
            
            # Get user profile
            profile = await self._make_request("GET", "me")
            
            if profile:
                return {
                    "success": True,
                    "message": "Connected successfully",
                    "email": profile.get("mail") or profile.get("userPrincipalName"),
                    "name": profile.get("displayName"),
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
        """Fetch data from Outlook/Graph."""
        endpoint_map = {
            "messages": "me/messages",
            "calendar_events": "me/calendar/events",
            "contacts": "me/contacts",
            "folders": "me/mailFolders",
        }
        
        endpoint = endpoint_map.get(resource_type)
        if not endpoint:
            raise ValueError(f"Unknown resource type: {resource_type}")
        
        # Build query parameters
        params = {"$top": limit}
        
        if cursor:
            # Graph API uses skiptoken for pagination
            params["$skiptoken"] = cursor
        
        # Build filter query
        filters = []
        if query:
            if "since" in query:
                filters.append(f"receivedDateTime ge {query['since']}")
            if "from" in query:
                filters.append(f"from/emailAddress/address eq '{query['from']}'")
            if "is_unread" in query and query["is_unread"]:
                filters.append("isRead eq false")
            if "has_attachment" in query and query["has_attachment"]:
                filters.append("hasAttachments eq true")
        
        if filters:
            params["$filter"] = " and ".join(filters)
        
        # Add select for efficiency
        if resource_type == "messages":
            params["$select"] = "id,subject,from,toRecipients,ccRecipients,receivedDateTime,bodyPreview,hasAttachments,isRead"
        
        result = await self._make_request("GET", endpoint, params=params)
        
        if not result:
            return [], None
        
        records = result.get("value", [])
        
        # Get next page token from @odata.nextLink
        next_link = result.get("@odata.nextLink", "")
        next_cursor = None
        if next_link and "$skiptoken=" in next_link:
            next_cursor = next_link.split("$skiptoken=")[1].split("&")[0]
        
        return records, next_cursor
    
    async def get_syncable_resources(self) -> List[str]:
        """Get syncable resources."""
        return ["messages", "calendar_events", "contacts", "folders"]
    
    async def get_message(self, message_id: str) -> Optional[Dict[str, Any]]:
        """Get full message details."""
        return await self._make_request(
            "GET",
            f"me/messages/{message_id}",
            params={"$expand": "attachments"}
        )
    
    async def send_message(
        self,
        to: List[str],
        subject: str,
        body: str,
        cc: Optional[List[str]] = None,
        html: bool = True,
        attachments: Optional[List[Dict[str, Any]]] = None,
        save_to_sent: bool = True
    ) -> Optional[Dict[str, Any]]:
        """Send an email."""
        message = {
            "subject": subject,
            "body": {
                "contentType": "HTML" if html else "Text",
                "content": body
            },
            "toRecipients": [{"emailAddress": {"address": addr}} for addr in to],
        }
        
        if cc:
            message["ccRecipients"] = [{"emailAddress": {"address": addr}} for addr in cc]
        
        if attachments:
            message["attachments"] = [
                {
                    "@odata.type": "#microsoft.graph.fileAttachment",
                    "name": att["filename"],
                    "contentBytes": base64.b64encode(att["data"]).decode()
                }
                for att in attachments
            ]
        
        endpoint = "me/sendMail" if save_to_sent else "me/messages"
        payload = {"message": message, "saveToSentItems": str(save_to_sent).lower()}
        
        return await self._make_request("POST", endpoint, json_data=payload)
    
    async def get_calendar_events(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get calendar events for a date range."""
        params = {}
        if start_date and end_date:
            params["$filter"] = f"start/dateTime ge '{start_date}' and end/dateTime le '{end_date}'"
        
        result = await self._make_request("GET", "me/calendar/events", params=params)
        return result.get("value", []) if result else []
    
    async def create_calendar_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a calendar event."""
        return await self._make_request("POST", "me/calendar/events", json_data=event_data)
    
    async def get_attachment(
        self,
        message_id: str,
        attachment_id: str
    ) -> Optional[bytes]:
        """Download an attachment."""
        result = await self._make_request(
            "GET",
            f"me/messages/{message_id}/attachments/{attachment_id}"
        )
        
        if result and result.get("contentBytes"):
            return base64.b64decode(result["contentBytes"])
        return None
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Optional[Dict]:
        """Make an API request to Microsoft Graph."""
        if not await self.ensure_valid_token():
            raise Exception("No valid access token")
        
        url = f"{self.BASE_URL}/{endpoint}"
        
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.request(
                method,
                url,
                headers=headers,
                params=params,
                json=json_data
            ) as response:
                if response.status in [200, 201, 202, 204]:
                    if response.status == 204:
                        return {}
                    return await response.json()
                elif response.status == 401:
                    if await self.refresh_access_token():
                        return await self._make_request(method, endpoint, params, json_data)
                    raise Exception("Token refresh failed")
                else:
                    error = await response.text()
                    self.logger.error(
                        "graph_api_error",
                        status=response.status,
                        error=error
                    )
                    return None
