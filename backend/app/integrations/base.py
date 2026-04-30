"""
Data Integration Hub - Connector Framework
Stage 3: Universal data integration infrastructure

This module provides the base classes and utilities for building
connectors to external data sources and services.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, List, Optional, AsyncGenerator
from enum import Enum
import asyncio
import time
import structlog

from app.core.config import settings

logger = structlog.get_logger()


class ConnectorStatus(str, Enum):
    """Status of a connector."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    SYNCING = "syncing"
    ERROR = "error"
    RATE_LIMITED = "rate_limited"


class SyncMode(str, Enum):
    """Sync operation modes."""
    FULL = "full"
    INCREMENTAL = "incremental"
    REAL_TIME = "real_time"


class DataDirection(str, Enum):
    """Direction of data flow."""
    INBOUND = "inbound"      # Pull data from source
    OUTBOUND = "outbound"    # Push data to source
    BIDIRECTIONAL = "bidirectional"


@dataclass
class SyncResult:
    """Result of a sync operation."""
    success: bool
    records_processed: int = 0
    records_created: int = 0
    records_updated: int = 0
    records_deleted: int = 0
    records_failed: int = 0
    errors: List[str] = field(default_factory=list)
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    duration_ms: int = 0
    sync_mode: SyncMode = SyncMode.FULL
    next_cursor: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "records_processed": self.records_processed,
            "records_created": self.records_created,
            "records_updated": self.records_updated,
            "records_deleted": self.records_deleted,
            "records_failed": self.records_failed,
            "errors": self.errors,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_ms": self.duration_ms,
            "sync_mode": self.sync_mode.value,
        }


@dataclass
class ConnectorConfig:
    """Configuration for a connector."""
    connector_id: str
    connector_type: str
    name: str
    credentials: Dict[str, Any] = field(default_factory=dict)
    settings: Dict[str, Any] = field(default_factory=dict)
    organization_id: Optional[int] = None
    enabled: bool = True
    sync_schedule: Optional[str] = None  # Cron expression
    last_sync_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)


class RateLimiter:
    """Simple async rate limiter."""
    
    def __init__(self, requests_per_second: float = 10.0):
        self.requests_per_second = requests_per_second
        self.min_interval = 1.0 / requests_per_second
        self.last_request_time = 0.0
        self._lock = asyncio.Lock()
    
    async def acquire(self):
        """Wait until a request can be made."""
        async with self._lock:
            now = time.monotonic()
            time_since_last = now - self.last_request_time
            if time_since_last < self.min_interval:
                await asyncio.sleep(self.min_interval - time_since_last)
            self.last_request_time = time.monotonic()


class RetryPolicy:
    """Retry policy for failed requests."""
    
    def __init__(
        self,
        max_retries: int = 3,
        initial_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        retryable_exceptions: tuple = (Exception,)
    ):
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.retryable_exceptions = retryable_exceptions
    
    def get_delay(self, attempt: int) -> float:
        """Calculate delay for a retry attempt."""
        delay = self.initial_delay * (self.exponential_base ** attempt)
        return min(delay, self.max_delay)


class ConnectorBase(ABC):
    """
    Base class for all data connectors.
    
    Provides common functionality for:
    - Connection management
    - Rate limiting
    - Retry logic
    - Sync operations
    - Event logging
    """
    
    # Connector metadata
    connector_type: str = "base"
    display_name: str = "Base Connector"
    description: str = "Base connector class"
    supported_directions: List[DataDirection] = [DataDirection.INBOUND]
    
    def __init__(self, config: ConnectorConfig):
        self.config = config
        self.status = ConnectorStatus.DISCONNECTED
        self.rate_limiter = RateLimiter(
            config.settings.get('rate_limit', 10.0)
        )
        self.retry_policy = RetryPolicy(
            max_retries=config.settings.get('max_retries', 3)
        )
        self.logger = logger.bind(
            connector_type=self.connector_type,
            connector_id=config.connector_id
        )
        self._client = None
    
    @abstractmethod
    async def connect(self) -> bool:
        """
        Establish connection to the external service.
        
        Returns:
            True if connection successful, False otherwise.
        """
        pass
    
    @abstractmethod
    async def disconnect(self) -> bool:
        """
        Close connection to the external service.
        
        Returns:
            True if disconnection successful.
        """
        pass
    
    @abstractmethod
    async def test_connection(self) -> Dict[str, Any]:
        """
        Test the connection and return status.
        
        Returns:
            Dict with 'success', 'message', and optional details.
        """
        pass
    
    @abstractmethod
    async def fetch_data(
        self,
        resource_type: str,
        query: Optional[Dict[str, Any]] = None,
        cursor: Optional[str] = None,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """
        Fetch data from the external source.
        
        Args:
            resource_type: Type of resource to fetch (e.g., 'invoices', 'customers')
            query: Optional filter query
            cursor: Pagination cursor
            limit: Maximum records to fetch
            
        Returns:
            Tuple of (records, next_cursor)
        """
        pass
    
    async def push_data(
        self,
        resource_type: str,
        data: List[Dict[str, Any]]
    ) -> SyncResult:
        """
        Push data to the external service.
        
        Override in subclasses that support outbound data.
        """
        raise NotImplementedError(
            f"{self.connector_type} does not support pushing data"
        )
    
    async def sync(self, mode: SyncMode = SyncMode.FULL) -> SyncResult:
        """
        Perform a full or incremental sync.
        
        Args:
            mode: Sync mode (FULL or INCREMENTAL)
            
        Returns:
            SyncResult with operation details.
        """
        start_time = datetime.utcnow()
        result = SyncResult(
            success=False,
            sync_mode=mode,
            started_at=start_time
        )
        
        self.logger.info("sync_started", mode=mode.value)
        self.status = ConnectorStatus.SYNCING
        
        try:
            # Connect if not already connected
            if self.status != ConnectorStatus.CONNECTED:
                if not await self.connect():
                    result.errors.append("Failed to connect")
                    return result
            
            # Get resources to sync
            resources = await self.get_syncable_resources()
            
            for resource_type in resources:
                cursor = None
                if mode == SyncMode.INCREMENTAL:
                    cursor = await self._get_last_sync_cursor(resource_type)
                
                while True:
                    # Rate limiting
                    await self.rate_limiter.acquire()
                    
                    # Fetch batch
                    records, next_cursor = await self._fetch_with_retry(
                        resource_type, cursor=cursor
                    )
                    
                    if not records:
                        break
                    
                    # Process records
                    processed, created, updated, failed = await self._process_records(
                        resource_type, records
                    )
                    
                    result.records_processed += processed
                    result.records_created += created
                    result.records_updated += updated
                    result.records_failed += failed
                    
                    if not next_cursor:
                        break
                    cursor = next_cursor
                
                # Save sync cursor
                if cursor:
                    await self._save_sync_cursor(resource_type, cursor)
            
            result.success = True
            
        except Exception as e:
            self.logger.error("sync_failed", error=str(e))
            result.errors.append(str(e))
            self.status = ConnectorStatus.ERROR
        
        finally:
            result.completed_at = datetime.utcnow()
            result.duration_ms = int(
                (result.completed_at - start_time).total_seconds() * 1000
            )
            self.logger.info(
                "sync_completed",
                success=result.success,
                records_processed=result.records_processed,
                duration_ms=result.duration_ms
            )
        
        return result
    
    async def stream_data(
        self,
        resource_type: str,
        query: Optional[Dict[str, Any]] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream data records as they are fetched.
        
        Yields:
            Individual data records.
        """
        cursor = None
        while True:
            await self.rate_limiter.acquire()
            records, next_cursor = await self.fetch_data(
                resource_type, query, cursor
            )
            
            for record in records:
                yield record
            
            if not next_cursor:
                break
            cursor = next_cursor
    
    async def get_syncable_resources(self) -> List[str]:
        """
        Get list of resource types that can be synced.
        Override in subclasses.
        """
        return []
    
    async def get_schema(self, resource_type: str) -> Dict[str, Any]:
        """
        Get schema for a resource type.
        Override in subclasses.
        """
        return {}
    
    async def _fetch_with_retry(
        self,
        resource_type: str,
        query: Optional[Dict] = None,
        cursor: Optional[str] = None
    ) -> tuple[List[Dict], Optional[str]]:
        """Fetch data with retry logic."""
        last_error = None
        
        for attempt in range(self.retry_policy.max_retries):
            try:
                return await self.fetch_data(resource_type, query, cursor)
            except self.retry_policy.retryable_exceptions as e:
                last_error = e
                delay = self.retry_policy.get_delay(attempt)
                self.logger.warning(
                    "fetch_retry",
                    attempt=attempt + 1,
                    delay=delay,
                    error=str(e)
                )
                await asyncio.sleep(delay)
        
        raise last_error or Exception("Fetch failed after retries")
    
    async def _process_records(
        self,
        resource_type: str,
        records: List[Dict[str, Any]]
    ) -> tuple[int, int, int, int]:
        """
        Process fetched records.
        Override in subclasses for custom processing.
        
        Returns:
            Tuple of (processed, created, updated, failed)
        """
        # Default: just count records
        return len(records), len(records), 0, 0
    
    async def _get_last_sync_cursor(self, resource_type: str) -> Optional[str]:
        """Get the cursor from the last sync."""
        # In production, would query sync state from database
        return None
    
    async def _save_sync_cursor(self, resource_type: str, cursor: str):
        """Save sync cursor for incremental syncs."""
        # In production, would save to database
        pass


class OAuthConnector(ConnectorBase):
    """
    Base class for connectors using OAuth authentication.
    """
    
    oauth_scopes: List[str] = []
    auth_url: str = ""
    token_url: str = ""
    
    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        self._access_token: Optional[str] = None
        self._refresh_token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None
    
    async def get_authorization_url(self, redirect_uri: str, state: str) -> str:
        """Get OAuth authorization URL."""
        from urllib.parse import urlencode
        
        params = {
            "client_id": self.config.credentials.get("client_id"),
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(self.oauth_scopes),
            "state": state,
        }
        return f"{self.auth_url}?{urlencode(params)}"
    
    async def exchange_code(self, code: str, redirect_uri: str) -> Dict[str, Any]:
        """Exchange authorization code for tokens."""
        import aiohttp
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                self.token_url,
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": redirect_uri,
                    "client_id": self.config.credentials.get("client_id"),
                    "client_secret": self.config.credentials.get("client_secret"),
                }
            ) as response:
                data = await response.json()
                
                if response.status == 200:
                    self._access_token = data.get("access_token")
                    self._refresh_token = data.get("refresh_token")
                    expires_in = data.get("expires_in", 3600)
                    self._token_expires_at = datetime.utcnow() + \
                        __import__('datetime').timedelta(seconds=expires_in)
                    return {"success": True, "data": data}
                
                return {"success": False, "error": data}
    
    async def refresh_access_token(self) -> bool:
        """Refresh the access token using refresh token."""
        if not self._refresh_token:
            return False
        
        import aiohttp
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                self.token_url,
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": self._refresh_token,
                    "client_id": self.config.credentials.get("client_id"),
                    "client_secret": self.config.credentials.get("client_secret"),
                }
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    self._access_token = data.get("access_token")
                    if "refresh_token" in data:
                        self._refresh_token = data["refresh_token"]
                    expires_in = data.get("expires_in", 3600)
                    self._token_expires_at = datetime.utcnow() + \
                        __import__('datetime').timedelta(seconds=expires_in)
                    return True
        
        return False
    
    async def ensure_valid_token(self) -> bool:
        """Ensure we have a valid access token."""
        if not self._access_token:
            return False
        
        # Refresh if expired or expiring soon
        if self._token_expires_at:
            from datetime import timedelta
            if datetime.utcnow() >= self._token_expires_at - timedelta(minutes=5):
                return await self.refresh_access_token()
        
        return True


class APIKeyConnector(ConnectorBase):
    """
    Base class for connectors using API key authentication.
    """
    
    api_key_header: str = "Authorization"
    api_key_prefix: str = "Bearer"
    
    @property
    def api_key(self) -> Optional[str]:
        return self.config.credentials.get("api_key")
    
    def get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers."""
        if self.api_key:
            if self.api_key_prefix:
                return {self.api_key_header: f"{self.api_key_prefix} {self.api_key}"}
            return {self.api_key_header: self.api_key}
        return {}


# Connector Registry
_connector_registry: Dict[str, type] = {}


def register_connector(cls: type) -> type:
    """Decorator to register a connector class."""
    _connector_registry[cls.connector_type] = cls
    logger.info("connector_registered", connector_type=cls.connector_type)
    return cls


def get_connector_class(connector_type: str) -> Optional[type]:
    """Get a connector class by type."""
    return _connector_registry.get(connector_type)


def list_connectors() -> Dict[str, Dict[str, Any]]:
    """List all registered connectors."""
    return {
        conn_type: {
            "name": cls.display_name,
            "description": cls.description,
            "directions": [d.value for d in cls.supported_directions]
        }
        for conn_type, cls in _connector_registry.items()
    }
