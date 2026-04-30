"""
NetSuite Connector
Integrates with Oracle NetSuite REST API for ERP data sync.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import aiohttp
import hashlib
import hmac
import base64
import time
import urllib.parse
import structlog

from app.integrations.base import (
    OAuthConnector, ConnectorConfig, ConnectorStatus,
    SyncResult, DataDirection, register_connector
)

logger = structlog.get_logger()


@register_connector
class NetSuiteConnector(OAuthConnector):
    """
    Oracle NetSuite REST API Connector.
    
    Syncs:
    - Invoices
    - Bills (Vendor Bills)
    - Customers
    - Vendors
    - Items
    - Journal Entries
    - Sales Orders
    - Purchase Orders
    """
    
    connector_type = "netsuite"
    display_name = "Oracle NetSuite"
    description = "Connect to Oracle NetSuite ERP"
    supported_directions = [DataDirection.INBOUND, DataDirection.OUTBOUND]
    
    # OAuth 1.0 TBA (Token-Based Authentication)
    auth_url = ""  # NetSuite uses TBA, not standard OAuth
    token_url = ""
    oauth_scopes = []
    
    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        # NetSuite requires account-specific URL
        self.account_id = config.credentials.get("account_id", "").replace("-", "_").lower()
        self.consumer_key = config.credentials.get("consumer_key")
        self.consumer_secret = config.credentials.get("consumer_secret")
        self.token_id = config.credentials.get("token_id")
        self.token_secret = config.credentials.get("token_secret")
        
        if self.account_id:
            self.base_url = f"https://{self.account_id}.suitetalk.api.netsuite.com/services/rest"
    
    async def connect(self) -> bool:
        """Connect to NetSuite API using TBA."""
        self.status = ConnectorStatus.CONNECTING
        
        try:
            if not all([self.account_id, self.consumer_key, self.consumer_secret,
                       self.token_id, self.token_secret]):
                self.logger.error("missing_credentials")
                self.status = ConnectorStatus.ERROR
                return False
            
            # Test connection
            result = await self.test_connection()
            if result.get("success"):
                self.status = ConnectorStatus.CONNECTED
                return True
            
            self.status = ConnectorStatus.ERROR
            return False
            
        except Exception as e:
            self.logger.error("connection_failed", error=str(e))
            self.status = ConnectorStatus.ERROR
            return False
    
    async def disconnect(self) -> bool:
        """Disconnect from NetSuite."""
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test the NetSuite connection."""
        try:
            # Test by fetching company info
            result = await self._make_request("GET", "record/v1/metadata-catalog")
            
            if result:
                return {
                    "success": True,
                    "message": "Connected to NetSuite successfully",
                    "account_id": self.account_id
                }
            
            return {"success": False, "message": "Failed to connect to NetSuite"}
            
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    async def fetch_data(
        self,
        resource_type: str,
        query: Optional[Dict[str, Any]] = None,
        cursor: Optional[str] = None,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch data from NetSuite."""
        endpoint_map = {
            "invoices": "record/v1/invoice",
            "bills": "record/v1/vendorbill",
            "customers": "record/v1/customer",
            "vendors": "record/v1/vendor",
            "items": "record/v1/inventoryitem",
            "sales_orders": "record/v1/salesorder",
            "purchase_orders": "record/v1/purchaseorder",
            "journal_entries": "record/v1/journalentry",
        }
        
        endpoint = endpoint_map.get(resource_type)
        if not endpoint:
            raise ValueError(f"Unknown resource type: {resource_type}")
        
        # Build query parameters
        params = {"limit": limit}
        
        if cursor:
            params["offset"] = int(cursor)
        
        if query:
            # Build SuiteQL query conditions
            if "since" in query:
                params["q"] = f"lastModifiedDate AFTER '{query['since']}'"
        
        result = await self._make_request("GET", endpoint, params=params)
        
        if not result:
            return [], None
        
        records = result.get("items", [])
        total = result.get("totalResults", 0)
        offset = int(cursor) if cursor else 0
        next_offset = offset + len(records)
        
        next_cursor = str(next_offset) if next_offset < total else None
        
        return records, next_cursor
    
    async def push_data(
        self,
        resource_type: str,
        data: List[Dict[str, Any]]
    ) -> SyncResult:
        """Push data to NetSuite."""
        result = SyncResult(success=False)
        
        endpoint_map = {
            "invoices": "record/v1/invoice",
            "customers": "record/v1/customer",
            "vendors": "record/v1/vendor",
        }
        
        endpoint = endpoint_map.get(resource_type)
        if not endpoint:
            result.errors.append(f"Cannot push resource type: {resource_type}")
            return result
        
        for record in data:
            try:
                await self.rate_limiter.acquire()
                
                if record.get("id"):
                    # Update
                    response = await self._make_request(
                        "PATCH",
                        f"{endpoint}/{record['id']}",
                        json_data=record
                    )
                    if response:
                        result.records_updated += 1
                else:
                    # Create
                    response = await self._make_request("POST", endpoint, json_data=record)
                    if response:
                        result.records_created += 1
                
                result.records_processed += 1
                
            except Exception as e:
                self.logger.error("push_record_failed", error=str(e))
                result.records_failed += 1
                result.errors.append(str(e))
        
        result.success = result.records_failed == 0
        return result
    
    async def get_syncable_resources(self) -> List[str]:
        """Get list of syncable resources."""
        return [
            "invoices", "bills", "customers", "vendors",
            "items", "sales_orders", "purchase_orders", "journal_entries"
        ]
    
    def _generate_oauth_signature(
        self,
        method: str,
        url: str,
        params: Dict[str, str],
        nonce: str,
        timestamp: str
    ) -> str:
        """Generate OAuth 1.0 signature for NetSuite TBA."""
        # Collect all parameters
        oauth_params = {
            "oauth_consumer_key": self.consumer_key,
            "oauth_token": self.token_id,
            "oauth_signature_method": "HMAC-SHA256",
            "oauth_timestamp": timestamp,
            "oauth_nonce": nonce,
            "oauth_version": "1.0",
        }
        oauth_params.update(params)
        
        # Sort and encode
        sorted_params = sorted(oauth_params.items())
        param_string = "&".join(
            f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(str(v), safe='')}"
            for k, v in sorted_params
        )
        
        # Create signature base string
        base_string = "&".join([
            method.upper(),
            urllib.parse.quote(url, safe=''),
            urllib.parse.quote(param_string, safe='')
        ])
        
        # Create signing key
        signing_key = f"{urllib.parse.quote(self.consumer_secret, safe='')}&{urllib.parse.quote(self.token_secret, safe='')}"
        
        # Generate signature
        signature = base64.b64encode(
            hmac.new(
                signing_key.encode(),
                base_string.encode(),
                hashlib.sha256
            ).digest()
        ).decode()
        
        return signature
    
    def _build_auth_header(self, method: str, url: str, params: Dict = None) -> str:
        """Build OAuth authorization header."""
        import secrets
        
        nonce = secrets.token_hex(16)
        timestamp = str(int(time.time()))
        
        signature = self._generate_oauth_signature(
            method, url, params or {}, nonce, timestamp
        )
        
        auth_params = {
            "realm": self.account_id.upper().replace("_", "-"),
            "oauth_consumer_key": self.consumer_key,
            "oauth_token": self.token_id,
            "oauth_signature_method": "HMAC-SHA256",
            "oauth_timestamp": timestamp,
            "oauth_nonce": nonce,
            "oauth_version": "1.0",
            "oauth_signature": signature,
        }
        
        auth_string = ", ".join(
            f'{k}="{urllib.parse.quote(str(v), safe="")}"'
            for k, v in auth_params.items()
        )
        
        return f"OAuth {auth_string}"
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Optional[Dict]:
        """Make an API request to NetSuite."""
        url = f"{self.base_url}/{endpoint}"
        
        headers = {
            "Authorization": self._build_auth_header(method, url, params),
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
                if response.status in [200, 201, 204]:
                    if response.status == 204:
                        return {}
                    return await response.json()
                else:
                    error = await response.text()
                    self.logger.error(
                        "netsuite_api_error",
                        status=response.status,
                        error=error
                    )
                    return None
    
    # Helper methods
    async def get_customers(self) -> List[Dict[str, Any]]:
        """Get all customers."""
        customers = []
        async for customer in self.stream_data("customers"):
            customers.append(customer)
        return customers
    
    async def run_suiteql(self, query: str) -> List[Dict[str, Any]]:
        """Run a SuiteQL query."""
        result = await self._make_request(
            "POST",
            "query/v1/suiteql",
            json_data={"q": query}
        )
        return result.get("items", []) if result else []
