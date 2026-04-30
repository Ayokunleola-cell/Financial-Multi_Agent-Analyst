"""
QuickBooks Online Connector
Integrates with QuickBooks Online API for accounting data sync.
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
class QuickBooksConnector(OAuthConnector):
    """
    QuickBooks Online API Connector.
    
    Syncs:
    - Invoices
    - Bills
    - Customers
    - Vendors
    - Accounts
    - Transactions
    """
    
    connector_type = "quickbooks"
    display_name = "QuickBooks Online"
    description = "Connect to QuickBooks Online for accounting data"
    supported_directions = [DataDirection.INBOUND, DataDirection.OUTBOUND]
    
    # OAuth settings
    auth_url = "https://appcenter.intuit.com/connect/oauth2"
    token_url = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"
    oauth_scopes = ["com.intuit.quickbooks.accounting"]
    
    # API settings
    BASE_URL = "https://quickbooks.api.intuit.com"
    API_VERSION = "v3"
    
    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        self.realm_id = config.credentials.get("realm_id")
    
    async def connect(self) -> bool:
        """Connect to QuickBooks API."""
        self.status = ConnectorStatus.CONNECTING
        
        try:
            # Try to use existing tokens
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
        """Disconnect from QuickBooks."""
        self._access_token = None
        self._client = None
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test the QuickBooks connection."""
        try:
            if not await self.connect():
                return {
                    "success": False,
                    "message": "Failed to connect. OAuth authorization required."
                }
            
            # Test by fetching company info
            company_info = await self._make_request("GET", "companyinfo")
            
            if company_info:
                return {
                    "success": True,
                    "message": "Connected successfully",
                    "company_name": company_info.get("CompanyInfo", {}).get("CompanyName"),
                    "realm_id": self.realm_id
                }
            
            return {"success": False, "message": "Failed to fetch company info"}
            
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    async def fetch_data(
        self,
        resource_type: str,
        query: Optional[Dict[str, Any]] = None,
        cursor: Optional[str] = None,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch data from QuickBooks."""
        # Map resource types to QuickBooks entities
        entity_map = {
            "invoices": "Invoice",
            "bills": "Bill",
            "customers": "Customer",
            "vendors": "Vendor",
            "accounts": "Account",
            "payments": "Payment",
            "purchases": "Purchase",
            "items": "Item",
        }
        
        entity = entity_map.get(resource_type)
        if not entity:
            raise ValueError(f"Unknown resource type: {resource_type}")
        
        # Build query
        start_position = int(cursor) if cursor else 1
        qb_query = f"SELECT * FROM {entity} STARTPOSITION {start_position} MAXRESULTS {limit}"
        
        if query:
            # Add WHERE clause for filters
            where_clauses = []
            if "since" in query:
                where_clauses.append(f"MetaData.LastUpdatedTime > '{query['since']}'")
            if where_clauses:
                qb_query = f"SELECT * FROM {entity} WHERE {' AND '.join(where_clauses)} STARTPOSITION {start_position} MAXRESULTS {limit}"
        
        # Execute query
        result = await self._make_request(
            "GET",
            f"query",
            params={"query": qb_query}
        )
        
        if not result:
            return [], None
        
        # Extract records
        response = result.get("QueryResponse", {})
        records = response.get(entity, [])
        
        # Check for more pages
        total_count = response.get("totalCount", 0)
        next_position = start_position + len(records)
        next_cursor = str(next_position) if next_position < total_count else None
        
        return records, next_cursor
    
    async def push_data(
        self,
        resource_type: str,
        data: List[Dict[str, Any]]
    ) -> SyncResult:
        """Push data to QuickBooks."""
        result = SyncResult(success=False)
        
        entity_map = {
            "invoices": "Invoice",
            "bills": "Bill",
            "customers": "Customer",
            "vendors": "Vendor",
        }
        
        entity = entity_map.get(resource_type)
        if not entity:
            result.errors.append(f"Cannot push resource type: {resource_type}")
            return result
        
        for record in data:
            try:
                await self.rate_limiter.acquire()
                
                if record.get("Id"):
                    # Update existing
                    response = await self._make_request(
                        "POST",
                        entity.lower(),
                        json_data=record
                    )
                    if response:
                        result.records_updated += 1
                else:
                    # Create new
                    response = await self._make_request(
                        "POST",
                        entity.lower(),
                        json_data=record
                    )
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
            "invoices",
            "bills",
            "customers",
            "vendors",
            "accounts",
            "payments",
            "purchases",
            "items",
        ]
    
    async def get_schema(self, resource_type: str) -> Dict[str, Any]:
        """Get schema for a resource type."""
        schemas = {
            "invoices": {
                "id": "string",
                "customer_ref": "reference",
                "line_items": "array",
                "total_amount": "decimal",
                "due_date": "date",
                "doc_number": "string",
            },
            "customers": {
                "id": "string",
                "display_name": "string",
                "company_name": "string",
                "email": "string",
                "phone": "string",
                "balance": "decimal",
            },
        }
        return schemas.get(resource_type, {})
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Optional[Dict]:
        """Make an API request to QuickBooks."""
        if not await self.ensure_valid_token():
            raise Exception("No valid access token")
        
        url = f"{self.BASE_URL}/{self.API_VERSION}/company/{self.realm_id}/{endpoint}"
        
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
                if response.status == 200:
                    return await response.json()
                elif response.status == 401:
                    # Token expired, try refresh
                    if await self.refresh_access_token():
                        return await self._make_request(
                            method, endpoint, params, json_data
                        )
                    raise Exception("Token refresh failed")
                else:
                    error = await response.text()
                    self.logger.error(
                        "qb_api_error",
                        status=response.status,
                        error=error
                    )
                    return None
    
    # Helper methods for specific operations
    async def get_invoices(
        self,
        since: Optional[datetime] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get all invoices."""
        query = {}
        if since:
            query["since"] = since.isoformat()
        
        invoices = []
        async for invoice in self.stream_data("invoices", query):
            invoices.append(invoice)
        
        return invoices
    
    async def get_customers(self) -> List[Dict[str, Any]]:
        """Get all customers."""
        customers = []
        async for customer in self.stream_data("customers"):
            customers.append(customer)
        return customers
    
    async def create_invoice(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new invoice in QuickBooks."""
        return await self._make_request("POST", "invoice", json_data=invoice_data)
