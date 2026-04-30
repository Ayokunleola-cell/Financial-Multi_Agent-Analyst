"""
Slack Connector
Integrates with Slack API for messaging and notifications.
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
class SlackConnector(OAuthConnector):
    """
    Slack API Connector.
    
    Capabilities:
    - Send messages to channels
    - Send direct messages
    - Read channel history
    - Upload files
    - Manage reactions
    - Post rich messages with blocks
    """
    
    connector_type = "slack"
    display_name = "Slack"
    description = "Connect to Slack for messaging"
    supported_directions = [DataDirection.INBOUND, DataDirection.OUTBOUND]
    
    # OAuth settings
    auth_url = "https://slack.com/oauth/v2/authorize"
    token_url = "https://slack.com/api/oauth.v2.access"
    oauth_scopes = [
        "channels:read", "channels:history",
        "chat:write", "chat:write.public",
        "files:read", "files:write",
        "users:read", "groups:read", "groups:history",
        "im:read", "im:history", "im:write",
    ]
    
    # API settings
    BASE_URL = "https://slack.com/api"
    
    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        self.bot_token = config.credentials.get("bot_token")
        self.default_channel = config.settings.get("default_channel")
    
    async def connect(self) -> bool:
        """Connect to Slack API."""
        self.status = ConnectorStatus.CONNECTING
        
        try:
            # Slack can use bot token directly
            if self.bot_token:
                self._access_token = self.bot_token
            elif self.config.credentials.get("access_token"):
                self._access_token = self.config.credentials["access_token"]
                self._refresh_token = self.config.credentials.get("refresh_token")
            
            if self._access_token:
                # Verify token
                result = await self.test_connection()
                if result.get("success"):
                    self.status = ConnectorStatus.CONNECTED
                    return True
            
            self.status = ConnectorStatus.DISCONNECTED
            return False
            
        except Exception as e:
            self.logger.error("connection_failed", error=str(e))
            self.status = ConnectorStatus.ERROR
            return False
    
    async def disconnect(self) -> bool:
        """Disconnect from Slack."""
        self._access_token = None
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test the Slack connection."""
        try:
            result = await self._make_request("POST", "auth.test")
            
            if result and result.get("ok"):
                return {
                    "success": True,
                    "message": "Connected successfully",
                    "team": result.get("team"),
                    "user": result.get("user"),
                    "bot_id": result.get("bot_id"),
                }
            
            return {
                "success": False,
                "message": result.get("error", "Authentication failed")
            }
            
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    async def fetch_data(
        self,
        resource_type: str,
        query: Optional[Dict[str, Any]] = None,
        cursor: Optional[str] = None,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch data from Slack."""
        query = query or {}
        
        if resource_type == "channels":
            return await self._fetch_channels(cursor, limit)
        elif resource_type == "messages":
            channel = query.get("channel") or self.default_channel
            if not channel:
                raise ValueError("Channel required for fetching messages")
            return await self._fetch_messages(channel, cursor, limit, query)
        elif resource_type == "users":
            return await self._fetch_users(cursor, limit)
        else:
            raise ValueError(f"Unknown resource type: {resource_type}")
    
    async def get_syncable_resources(self) -> List[str]:
        """Get syncable resources."""
        return ["channels", "messages", "users"]
    
    async def _fetch_channels(
        self,
        cursor: Optional[str],
        limit: int
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch channels list."""
        params = {"limit": limit}
        if cursor:
            params["cursor"] = cursor
        
        result = await self._make_request("GET", "conversations.list", params=params)
        
        if not result or not result.get("ok"):
            return [], None
        
        channels = result.get("channels", [])
        next_cursor = result.get("response_metadata", {}).get("next_cursor")
        
        return channels, next_cursor if next_cursor else None
    
    async def _fetch_messages(
        self,
        channel: str,
        cursor: Optional[str],
        limit: int,
        query: Dict[str, Any]
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch channel messages."""
        params = {"channel": channel, "limit": limit}
        
        if cursor:
            params["cursor"] = cursor
        if query.get("oldest"):
            params["oldest"] = query["oldest"]
        if query.get("latest"):
            params["latest"] = query["latest"]
        
        result = await self._make_request("GET", "conversations.history", params=params)
        
        if not result or not result.get("ok"):
            return [], None
        
        messages = result.get("messages", [])
        next_cursor = result.get("response_metadata", {}).get("next_cursor")
        
        return messages, next_cursor if next_cursor else None
    
    async def _fetch_users(
        self,
        cursor: Optional[str],
        limit: int
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch users list."""
        params = {"limit": limit}
        if cursor:
            params["cursor"] = cursor
        
        result = await self._make_request("GET", "users.list", params=params)
        
        if not result or not result.get("ok"):
            return [], None
        
        users = result.get("members", [])
        next_cursor = result.get("response_metadata", {}).get("next_cursor")
        
        return users, next_cursor if next_cursor else None
    
    async def send_message(
        self,
        channel: str,
        text: str,
        blocks: Optional[List[Dict[str, Any]]] = None,
        thread_ts: Optional[str] = None,
        mrkdwn: bool = True
    ) -> Optional[Dict[str, Any]]:
        """Send a message to a channel."""
        payload = {
            "channel": channel,
            "text": text,
            "mrkdwn": mrkdwn,
        }
        
        if blocks:
            payload["blocks"] = blocks
        if thread_ts:
            payload["thread_ts"] = thread_ts
        
        return await self._make_request("POST", "chat.postMessage", json_data=payload)
    
    async def send_notification(
        self,
        channel: str,
        title: str,
        message: str,
        color: str = "#36a64f",
        fields: Optional[List[Dict[str, str]]] = None
    ) -> Optional[Dict[str, Any]]:
        """Send a rich notification with attachment."""
        attachment = {
            "color": color,
            "title": title,
            "text": message,
            "footer": "Stoicism Platform",
            "ts": int(datetime.utcnow().timestamp()),
        }
        
        if fields:
            attachment["fields"] = [
                {"title": f["title"], "value": f["value"], "short": f.get("short", True)}
                for f in fields
            ]
        
        payload = {
            "channel": channel,
            "attachments": [attachment],
        }
        
        return await self._make_request("POST", "chat.postMessage", json_data=payload)
    
    async def send_direct_message(
        self,
        user_id: str,
        text: str,
        blocks: Optional[List[Dict[str, Any]]] = None
    ) -> Optional[Dict[str, Any]]:
        """Send a direct message to a user."""
        # Open DM channel
        dm_result = await self._make_request(
            "POST",
            "conversations.open",
            json_data={"users": user_id}
        )
        
        if not dm_result or not dm_result.get("ok"):
            return None
        
        channel = dm_result["channel"]["id"]
        return await self.send_message(channel, text, blocks)
    
    async def upload_file(
        self,
        channels: List[str],
        filename: str,
        content: bytes,
        title: Optional[str] = None,
        initial_comment: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Upload a file to channels."""
        # Use files.upload endpoint
        data = aiohttp.FormData()
        data.add_field("file", content, filename=filename)
        data.add_field("channels", ",".join(channels))
        
        if title:
            data.add_field("title", title)
        if initial_comment:
            data.add_field("initial_comment", initial_comment)
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.BASE_URL}/files.upload",
                headers={"Authorization": f"Bearer {self._access_token}"},
                data=data
            ) as response:
                return await response.json()
    
    async def add_reaction(
        self,
        channel: str,
        timestamp: str,
        emoji: str
    ) -> Optional[Dict[str, Any]]:
        """Add a reaction to a message."""
        return await self._make_request(
            "POST",
            "reactions.add",
            json_data={
                "channel": channel,
                "timestamp": timestamp,
                "name": emoji.strip(":")
            }
        )
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Optional[Dict]:
        """Make an API request to Slack."""
        url = f"{self.BASE_URL}/{endpoint}"
        
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json",
        }
        
        async with aiohttp.ClientSession() as session:
            if method == "GET":
                async with session.get(url, headers=headers, params=params) as response:
                    return await response.json()
            else:
                async with session.post(url, headers=headers, json=json_data) as response:
                    return await response.json()
