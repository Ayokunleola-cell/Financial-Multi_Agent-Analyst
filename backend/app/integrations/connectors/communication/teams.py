"""
Microsoft Teams Connector
Integrates with Microsoft Graph API for Teams messaging.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import aiohttp
import structlog

from app.integrations.base import (
    OAuthConnector, ConnectorConfig, ConnectorStatus,
    DataDirection, register_connector
)

logger = structlog.get_logger()


@register_connector
class TeamsConnector(OAuthConnector):
    """
    Microsoft Teams (Graph API) Connector.
    
    Capabilities:
    - Send channel messages
    - Send chat messages
    - Create and manage teams
    - Access team files
    - Schedule meetings
    """
    
    connector_type = "teams"
    display_name = "Microsoft Teams"
    description = "Connect to Microsoft Teams"
    supported_directions = [DataDirection.INBOUND, DataDirection.OUTBOUND]
    
    # OAuth settings (Azure AD)
    auth_url = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
    token_url = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
    oauth_scopes = [
        "https://graph.microsoft.com/Team.ReadBasic.All",
        "https://graph.microsoft.com/Channel.ReadBasic.All",
        "https://graph.microsoft.com/ChannelMessage.Send",
        "https://graph.microsoft.com/Chat.ReadWrite",
        "https://graph.microsoft.com/User.Read",
        "offline_access",
    ]
    
    # API settings
    BASE_URL = "https://graph.microsoft.com/v1.0"
    
    async def connect(self) -> bool:
        """Connect to Microsoft Graph API for Teams."""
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
        """Disconnect from Teams."""
        self._access_token = None
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test the Teams connection."""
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
                    "user": profile.get("displayName"),
                    "email": profile.get("mail") or profile.get("userPrincipalName"),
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
        """Fetch data from Teams."""
        query = query or {}
        
        if resource_type == "teams":
            return await self._fetch_teams(cursor, limit)
        elif resource_type == "channels":
            team_id = query.get("team_id")
            if not team_id:
                raise ValueError("team_id required for fetching channels")
            return await self._fetch_channels(team_id, cursor, limit)
        elif resource_type == "messages":
            team_id = query.get("team_id")
            channel_id = query.get("channel_id")
            if not team_id or not channel_id:
                raise ValueError("team_id and channel_id required for fetching messages")
            return await self._fetch_messages(team_id, channel_id, cursor, limit)
        elif resource_type == "chats":
            return await self._fetch_chats(cursor, limit)
        else:
            raise ValueError(f"Unknown resource type: {resource_type}")
    
    async def get_syncable_resources(self) -> List[str]:
        """Get syncable resources."""
        return ["teams", "channels", "messages", "chats"]
    
    async def _fetch_teams(
        self,
        cursor: Optional[str],
        limit: int
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch user's teams."""
        params = {"$top": limit}
        if cursor:
            params["$skiptoken"] = cursor
        
        result = await self._make_request("GET", "me/joinedTeams", params=params)
        
        if not result:
            return [], None
        
        teams = result.get("value", [])
        next_link = result.get("@odata.nextLink", "")
        next_cursor = None
        if next_link and "$skiptoken=" in next_link:
            next_cursor = next_link.split("$skiptoken=")[1].split("&")[0]
        
        return teams, next_cursor
    
    async def _fetch_channels(
        self,
        team_id: str,
        cursor: Optional[str],
        limit: int
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch team channels."""
        result = await self._make_request("GET", f"teams/{team_id}/channels")
        
        if not result:
            return [], None
        
        return result.get("value", []), None
    
    async def _fetch_messages(
        self,
        team_id: str,
        channel_id: str,
        cursor: Optional[str],
        limit: int
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch channel messages."""
        params = {"$top": limit}
        if cursor:
            params["$skiptoken"] = cursor
        
        result = await self._make_request(
            "GET",
            f"teams/{team_id}/channels/{channel_id}/messages",
            params=params
        )
        
        if not result:
            return [], None
        
        messages = result.get("value", [])
        next_link = result.get("@odata.nextLink", "")
        next_cursor = None
        if next_link and "$skiptoken=" in next_link:
            next_cursor = next_link.split("$skiptoken=")[1].split("&")[0]
        
        return messages, next_cursor
    
    async def _fetch_chats(
        self,
        cursor: Optional[str],
        limit: int
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch user's chats."""
        params = {"$top": limit}
        if cursor:
            params["$skiptoken"] = cursor
        
        result = await self._make_request("GET", "me/chats", params=params)
        
        if not result:
            return [], None
        
        chats = result.get("value", [])
        next_link = result.get("@odata.nextLink", "")
        next_cursor = None
        if next_link and "$skiptoken=" in next_link:
            next_cursor = next_link.split("$skiptoken=")[1].split("&")[0]
        
        return chats, next_cursor
    
    async def send_channel_message(
        self,
        team_id: str,
        channel_id: str,
        content: str,
        content_type: str = "html"
    ) -> Optional[Dict[str, Any]]:
        """Send a message to a team channel."""
        payload = {
            "body": {
                "contentType": content_type,
                "content": content
            }
        }
        
        return await self._make_request(
            "POST",
            f"teams/{team_id}/channels/{channel_id}/messages",
            json_data=payload
        )
    
    async def send_chat_message(
        self,
        chat_id: str,
        content: str,
        content_type: str = "html"
    ) -> Optional[Dict[str, Any]]:
        """Send a message to a chat."""
        payload = {
            "body": {
                "contentType": content_type,
                "content": content
            }
        }
        
        return await self._make_request(
            "POST",
            f"chats/{chat_id}/messages",
            json_data=payload
        )
    
    async def send_notification_card(
        self,
        team_id: str,
        channel_id: str,
        title: str,
        message: str,
        color: str = "0076D7",
        facts: Optional[List[Dict[str, str]]] = None,
        actions: Optional[List[Dict[str, str]]] = None
    ) -> Optional[Dict[str, Any]]:
        """Send an adaptive card notification."""
        card = {
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "type": "AdaptiveCard",
            "version": "1.2",
            "body": [
                {
                    "type": "TextBlock",
                    "size": "Medium",
                    "weight": "Bolder",
                    "text": title,
                    "wrap": True
                },
                {
                    "type": "TextBlock",
                    "text": message,
                    "wrap": True
                }
            ]
        }
        
        if facts:
            card["body"].append({
                "type": "FactSet",
                "facts": [{"title": f["title"], "value": f["value"]} for f in facts]
            })
        
        if actions:
            card["actions"] = [
                {
                    "type": "Action.OpenUrl",
                    "title": a["title"],
                    "url": a["url"]
                }
                for a in actions
            ]
        
        payload = {
            "body": {
                "contentType": "html",
                "content": f'<attachment id="card"></attachment>'
            },
            "attachments": [
                {
                    "id": "card",
                    "contentType": "application/vnd.microsoft.card.adaptive",
                    "content": card
                }
            ]
        }
        
        return await self._make_request(
            "POST",
            f"teams/{team_id}/channels/{channel_id}/messages",
            json_data=payload
        )
    
    async def create_online_meeting(
        self,
        subject: str,
        start_time: datetime,
        end_time: datetime,
        attendees: Optional[List[str]] = None
    ) -> Optional[Dict[str, Any]]:
        """Create an online meeting."""
        payload = {
            "subject": subject,
            "startDateTime": start_time.isoformat(),
            "endDateTime": end_time.isoformat(),
        }
        
        if attendees:
            payload["participants"] = {
                "attendees": [
                    {"upn": email} for email in attendees
                ]
            }
        
        return await self._make_request("POST", "me/onlineMeetings", json_data=payload)
    
    async def get_team_members(self, team_id: str) -> List[Dict[str, Any]]:
        """Get members of a team."""
        result = await self._make_request("GET", f"teams/{team_id}/members")
        return result.get("value", []) if result else []
    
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
                        "teams_api_error",
                        status=response.status,
                        error=error
                    )
                    return None
