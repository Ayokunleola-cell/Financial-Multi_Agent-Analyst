"""
Sage Connector
Integrates with Sage Accounting API for SMB accounting data.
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
class SageConnector(OAuthConnector):
    """
    Sage Accounting API Connector.
    
    Supports Sage Business Cloud Accounting API.
    
    Syncs:
    - Sales Invoices
    - Purchase Invoices
    - Contacts
    - Ledger Accounts
    - Bank Accounts
    - Products/Services
    """
    
    connector_type = "sage"
    display_name = "Sage Accounting"
    description = "Connect to Sage Business Cloud Accounting"
    supported_directions = [DataDirection.INBOUND, DataDirection.OUTBOUND]
    
    # OAuth settings
    auth_url = "https://www.sageone.com/oauth2/auth/central"
    token_url = "https://oauth.accounting.sage.com/token"
    oauth_scopes = ["full_access"]
    
    # API settings
    BASE_URL = "https://api.accounting.sage.com/v3.1"
    
    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        self.resource_owner_id = config.credentials.get("resource_owner_id")
    
    async def connect(self) -> bool:
        """Connect to Sage API."""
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
        """Disconnect from Sage."""
        self._access_token = None
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test the Sage connection."""
        try:
            if not await self.connect():
                return {
                    "success": False,
                    "message": "Failed to connect. OAuth authorization required."
                }
            
            # Test by fetching business info
            business = await self._make_request("GET", "business")
            
            if business:
                return {
                    "success": True,
                    "message": "Connected successfully",
                    "business_name": business.get("name"),
                    "country": business.get("country", {}).get("displayed_as"),
                }
            
            return {"success": False, "message": "Failed to fetch business info"}
            
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    async def fetch_data(
        self,
        resource_type: str,
        query: Optional[Dict[str, Any]] = None,
        cursor: Optional[str] = None,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch data from Sage."""
        endpoint_map = {
            "sales_invoices": "sales_invoices",
            "purchase_invoices": "purchase_invoices",
            "contacts": "contacts",
            "ledger_accounts": "ledger_accounts",
            "bank_accounts": "bank_accounts",
            "products": "products",
            "services": "services",
            "payments": "contact_payments",
        }
        
        endpoint = endpoint_map.get(resource_type)
        if not endpoint:
            raise ValueError(f"Unknown resource type: {resource_type}")
        
        # Build query parameters
        params = {"items_per_page": limit}
        
        if cursor:
            params["page"] = int(cursor)
        else:
            params["page"] = 1
        
        if query:
            if "since" in query:
                params["updated_from"] = query["since"]
            if "status" in query:
                params["status"] = query["status"]
        
        result = await self._make_request("GET", endpoint, params=params)
        
        if not result:
            return [], None
        
        # Sage returns data in format: {"$items": [...], "$next": "..."}
        records = result.get("$items", [])
        
        # Check for next page
        next_link = result.get("$next")
        next_cursor = str(params["page"] + 1) if next_link else None
        
        return records, next_cursor
    
    async def push_data(
        self,
        resource_type: str,
        data: List[Dict[str, Any]]
    ) -> SyncResult:
        """Push data to Sage."""
        result = SyncResult(success=False)
        
        endpoint_map = {
            "sales_invoices": "sales_invoices",
            "purchase_invoices": "purchase_invoices",
            "contacts": "contacts",
            "payments": "contact_payments",
        }
        
        endpoint = endpoint_map.get(resource_type)
        if not endpoint:
            result.errors.append(f"Cannot push resource type: {resource_type}")
            return result
        
        for record in data:
            try:
                await self.rate_limiter.acquire()
                
                # Wrap in resource type key
                key = resource_type.rstrip("s") if resource_type.endswith("s") else resource_type
                wrapped = {key: record}
                
                if record.get("id"):
                    # Update
                    response = await self._make_request(
                        "PUT",
                        f"{endpoint}/{record['id']}",
                        json_data=wrapped
                    )
                    if response:
                        result.records_updated += 1
                else:
                    # Create
                    response = await self._make_request("POST", endpoint, json_data=wrapped)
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
            "sales_invoices", "purchase_invoices", "contacts",
            "ledger_accounts", "bank_accounts", "products",
            "services", "payments"
        ]
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Optional[Dict]:
        """Make an API request to Sage."""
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
                if response.status in [200, 201]:
                    return await response.json()
                elif response.status == 401:
                    if await self.refresh_access_token():
                        return await self._make_request(method, endpoint, params, json_data)
                    raise Exception("Token refresh failed")
                else:
                    error = await response.text()
                    self.logger.error(
                        "sage_api_error",
                        status=response.status,
                        error=error
                    )
                    return None
    
    # Helper methods
    async def get_sales_invoices(
        self,
        status: Optional[str] = None,
        since: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """Get all sales invoices."""
        query = {}
        if status:
            query["status"] = status
        if since:
            query["since"] = since.isoformat()
        
        invoices = []
        async for invoice in self.stream_data("sales_invoices", query):
            invoices.append(invoice)
        return invoices
    
    async def get_contacts(self, contact_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get all contacts."""
        query = {"contact_type": contact_type} if contact_type else None
        contacts = []
        async for contact in self.stream_data("contacts", query):
            contacts.append(contact)
        return contacts
    
    async def create_sales_invoice(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new sales invoice."""
        return await self._make_request(
            "POST",
            "sales_invoices",
            json_data={"sales_invoice": invoice_data}
        )
