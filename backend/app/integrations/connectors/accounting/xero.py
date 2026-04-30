"""
Xero Connector
Integrates with Xero API for accounting data sync.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import aiohttp
import structlog

from app.integrations.base import (
    OAuthConnector, ConnectorConfig, ConnectorStatus,
    SyncResult, DataDirection, register_connector
)

logger = structlog.get_logger()


@register_connector
class XeroConnector(OAuthConnector):
    """
    Xero API Connector.
    
    Syncs:
    - Invoices
    - Bills
    - Contacts
    - Bank Transactions
    - Accounts
    - Payments
    """
    
    connector_type = "xero"
    display_name = "Xero"
    description = "Connect to Xero for accounting data"
    supported_directions = [DataDirection.INBOUND, DataDirection.OUTBOUND]
    
    # OAuth settings
    auth_url = "https://login.xero.com/identity/connect/authorize"
    token_url = "https://identity.xero.com/connect/token"
    oauth_scopes = [
        "openid", "profile", "email",
        "accounting.transactions", "accounting.contacts",
        "accounting.settings", "offline_access"
    ]
    
    # API settings
    BASE_URL = "https://api.xero.com/api.xro/2.0"
    
    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        self.tenant_id = config.credentials.get("tenant_id")
    
    async def connect(self) -> bool:
        """Connect to Xero API."""
        self.status = ConnectorStatus.CONNECTING
        
        try:
            if self.config.credentials.get("access_token"):
                self._access_token = self.config.credentials["access_token"]
                self._refresh_token = self.config.credentials.get("refresh_token")
                
                if await self.ensure_valid_token():
                    # Get tenant ID if not set
                    if not self.tenant_id:
                        await self._get_tenant_id()
                    self.status = ConnectorStatus.CONNECTED
                    return True
            
            self.status = ConnectorStatus.DISCONNECTED
            return False
            
        except Exception as e:
            self.logger.error("connection_failed", error=str(e))
            self.status = ConnectorStatus.ERROR
            return False
    
    async def disconnect(self) -> bool:
        """Disconnect from Xero."""
        self._access_token = None
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test the Xero connection."""
        try:
            if not await self.connect():
                return {
                    "success": False,
                    "message": "Failed to connect. OAuth authorization required."
                }
            
            # Test by fetching organization info
            org = await self._make_request("GET", "Organisation")
            
            if org and org.get("Organisations"):
                org_info = org["Organisations"][0]
                return {
                    "success": True,
                    "message": "Connected successfully",
                    "organization_name": org_info.get("Name"),
                    "tenant_id": self.tenant_id
                }
            
            return {"success": False, "message": "Failed to fetch organization info"}
            
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    async def fetch_data(
        self,
        resource_type: str,
        query: Optional[Dict[str, Any]] = None,
        cursor: Optional[str] = None,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch data from Xero."""
        endpoint_map = {
            "invoices": "Invoices",
            "bills": "Invoices?where=Type%3D%3D%22ACCPAY%22",
            "contacts": "Contacts",
            "accounts": "Accounts",
            "payments": "Payments",
            "bank_transactions": "BankTransactions",
            "items": "Items",
        }
        
        endpoint = endpoint_map.get(resource_type)
        if not endpoint:
            raise ValueError(f"Unknown resource type: {resource_type}")
        
        # Add pagination
        page = int(cursor) if cursor else 1
        params = {"page": page}
        
        if query:
            if "since" in query:
                modified_since = query["since"]
                # Add If-Modified-Since header handling
        
        result = await self._make_request("GET", endpoint, params=params)
        
        if not result:
            return [], None
        
        # Extract records based on resource type
        key = resource_type.replace("_", " ").title().replace(" ", "")
        if key == "Bills":
            key = "Invoices"
        records = result.get(key, [])
        
        # Xero uses page-based pagination
        next_cursor = str(page + 1) if len(records) == 100 else None
        
        return records, next_cursor
    
    async def push_data(
        self,
        resource_type: str,
        data: List[Dict[str, Any]]
    ) -> SyncResult:
        """Push data to Xero."""
        result = SyncResult(success=False)
        
        endpoint_map = {
            "invoices": "Invoices",
            "contacts": "Contacts",
            "payments": "Payments",
        }
        
        endpoint = endpoint_map.get(resource_type)
        if not endpoint:
            result.errors.append(f"Cannot push resource type: {resource_type}")
            return result
        
        # Xero supports batch operations
        key = resource_type.title()
        batch_data = {key: data}
        
        try:
            await self.rate_limiter.acquire()
            response = await self._make_request("POST", endpoint, json_data=batch_data)
            
            if response:
                result.records_processed = len(data)
                result.records_created = len(data)
                result.success = True
            
        except Exception as e:
            self.logger.error("push_failed", error=str(e))
            result.errors.append(str(e))
        
        return result
    
    async def get_syncable_resources(self) -> List[str]:
        """Get list of syncable resources."""
        return [
            "invoices", "bills", "contacts", "accounts",
            "payments", "bank_transactions", "items"
        ]
    
    async def _get_tenant_id(self) -> None:
        """Get the Xero tenant ID from connections."""
        url = "https://api.xero.com/connections"
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Accept": "application/json",
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    connections = await response.json()
                    if connections:
                        self.tenant_id = connections[0].get("tenantId")
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Optional[Dict]:
        """Make an API request to Xero."""
        if not await self.ensure_valid_token():
            raise Exception("No valid access token")
        
        if not self.tenant_id:
            raise Exception("No tenant ID. Connect first.")
        
        url = f"{self.BASE_URL}/{endpoint}"
        
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Xero-Tenant-Id": self.tenant_id,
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
                if response.status == 200:
                    return await response.json()
                elif response.status == 401:
                    if await self.refresh_access_token():
                        return await self._make_request(method, endpoint, params, json_data)
                    raise Exception("Token refresh failed")
                else:
                    error = await response.text()
                    self.logger.error("xero_api_error", status=response.status, error=error)
                    return None
    
    # Helper methods
    async def get_invoices(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get all invoices."""
        query = {"status": status} if status else None
        invoices = []
        async for invoice in self.stream_data("invoices", query):
            invoices.append(invoice)
        return invoices
    
    async def get_contacts(self) -> List[Dict[str, Any]]:
        """Get all contacts."""
        contacts = []
        async for contact in self.stream_data("contacts"):
            contacts.append(contact)
        return contacts
    
    async def create_invoice(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new invoice in Xero."""
        return await self._make_request("POST", "Invoices", json_data={"Invoices": [invoice_data]})
