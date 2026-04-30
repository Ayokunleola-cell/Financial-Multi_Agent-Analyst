"""
Microsoft Dynamics 365 Connector
Integrates with Dynamics 365 Web API for CRM/ERP data.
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
class Dynamics365Connector(OAuthConnector):
    """
    Microsoft Dynamics 365 Web API Connector.
    
    Syncs:
    - Accounts
    - Contacts
    - Leads
    - Opportunities
    - Orders
    - Invoices
    - Products
    """
    
    connector_type = "dynamics365"
    display_name = "Dynamics 365"
    description = "Connect to Microsoft Dynamics 365"
    supported_directions = [DataDirection.INBOUND, DataDirection.OUTBOUND]
    
    # OAuth settings (Azure AD)
    auth_url = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
    token_url = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
    
    # API settings
    API_VERSION = "v9.2"
    
    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        self.org_url = config.credentials.get("org_url")  # e.g., https://org.crm.dynamics.com
        
        # Dynamic scopes based on org URL
        if self.org_url:
            self.oauth_scopes = [
                f"{self.org_url}/.default",
                "offline_access",
            ]
        else:
            self.oauth_scopes = ["offline_access"]
    
    async def connect(self) -> bool:
        """Connect to Dynamics 365 API."""
        self.status = ConnectorStatus.CONNECTING
        
        try:
            if not self.org_url:
                self.logger.error("no_org_url")
                self.status = ConnectorStatus.ERROR
                return False
            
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
        """Disconnect from Dynamics 365."""
        self._access_token = None
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test the Dynamics 365 connection."""
        try:
            if not await self.connect():
                return {
                    "success": False,
                    "message": "Failed to connect. OAuth authorization required."
                }
            
            # Get WhoAmI info
            result = await self._make_request("GET", "WhoAmI")
            
            if result:
                return {
                    "success": True,
                    "message": "Connected successfully",
                    "user_id": result.get("UserId"),
                    "organization_id": result.get("OrganizationId"),
                    "business_unit_id": result.get("BusinessUnitId"),
                }
            
            return {"success": False, "message": "Failed to authenticate"}
            
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    async def fetch_data(
        self,
        resource_type: str,
        query: Optional[Dict[str, Any]] = None,
        cursor: Optional[str] = None,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch data from Dynamics 365."""
        entity_map = {
            "accounts": "accounts",
            "contacts": "contacts",
            "leads": "leads",
            "opportunities": "opportunities",
            "orders": "salesorders",
            "invoices": "invoices",
            "products": "products",
            "quotes": "quotes",
        }
        
        entity = entity_map.get(resource_type)
        if not entity:
            raise ValueError(f"Unknown resource type: {resource_type}")
        
        # Build query parameters
        params = {"$top": limit}
        
        if query:
            # OData filter
            filters = []
            if "since" in query:
                filters.append(f"modifiedon gt {query['since']}")
            if "owner_id" in query:
                filters.append(f"_ownerid_value eq {query['owner_id']}")
            if filters:
                params["$filter"] = " and ".join(filters)
            
            # Select specific fields
            if "select" in query:
                params["$select"] = ",".join(query["select"])
        
        if cursor:
            # Use skip token for pagination
            url = cursor
            result = await self._make_request("GET", url, use_full_url=True)
        else:
            result = await self._make_request("GET", entity, params=params)
        
        if not result:
            return [], None
        
        records = result.get("value", [])
        next_link = result.get("@odata.nextLink")
        
        return records, next_link
    
    async def push_data(
        self,
        resource_type: str,
        data: List[Dict[str, Any]]
    ) -> SyncResult:
        """Push data to Dynamics 365."""
        result = SyncResult(success=False)
        
        entity_map = {
            "accounts": "accounts",
            "contacts": "contacts",
            "leads": "leads",
            "opportunities": "opportunities",
        }
        
        entity = entity_map.get(resource_type)
        if not entity:
            result.errors.append(f"Cannot push resource type: {resource_type}")
            return result
        
        for record in data:
            try:
                await self.rate_limiter.acquire()
                
                record_id = record.pop("id", None) or record.pop(f"{entity[:-1]}id", None)
                
                if record_id:
                    # Update
                    response = await self._make_request(
                        "PATCH",
                        f"{entity}({record_id})",
                        json_data=record
                    )
                    result.records_updated += 1
                else:
                    # Create
                    response = await self._make_request(
                        "POST",
                        entity,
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
            "accounts", "contacts", "leads", "opportunities",
            "orders", "invoices", "products", "quotes"
        ]
    
    async def get_account(
        self,
        account_id: str,
        select: Optional[List[str]] = None
    ) -> Optional[Dict[str, Any]]:
        """Get a specific account."""
        params = {}
        if select:
            params["$select"] = ",".join(select)
        
        return await self._make_request(
            "GET",
            f"accounts({account_id})",
            params=params
        )
    
    async def create_account(
        self,
        name: str,
        **fields
    ) -> Optional[Dict[str, Any]]:
        """Create an account."""
        data = {"name": name, **fields}
        return await self._make_request("POST", "accounts", json_data=data)
    
    async def create_contact(
        self,
        firstname: str,
        lastname: str,
        email: Optional[str] = None,
        account_id: Optional[str] = None,
        **fields
    ) -> Optional[Dict[str, Any]]:
        """Create a contact."""
        data = {
            "firstname": firstname,
            "lastname": lastname,
            **fields
        }
        
        if email:
            data["emailaddress1"] = email
        if account_id:
            data["parentcustomerid_account@odata.bind"] = f"/accounts({account_id})"
        
        return await self._make_request("POST", "contacts", json_data=data)
    
    async def create_opportunity(
        self,
        name: str,
        customer_id: str,
        estimated_value: Optional[float] = None,
        **fields
    ) -> Optional[Dict[str, Any]]:
        """Create an opportunity."""
        data = {
            "name": name,
            "customerid_account@odata.bind": f"/accounts({customer_id})",
            **fields
        }
        
        if estimated_value is not None:
            data["estimatedvalue"] = estimated_value
        
        return await self._make_request("POST", "opportunities", json_data=data)
    
    async def run_fetchxml(self, entity: str, fetchxml: str) -> List[Dict[str, Any]]:
        """Execute a FetchXML query."""
        import urllib.parse
        
        encoded = urllib.parse.quote(fetchxml)
        result = await self._make_request("GET", f"{entity}?fetchXml={encoded}")
        return result.get("value", []) if result else []
    
    async def get_entity_metadata(self, entity: str) -> Optional[Dict[str, Any]]:
        """Get metadata for an entity."""
        return await self._make_request(
            "GET",
            f"EntityDefinitions(LogicalName='{entity}')?$select=LogicalName,DisplayName,PrimaryIdAttribute,PrimaryNameAttribute"
        )
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None,
        use_full_url: bool = False
    ) -> Optional[Dict]:
        """Make an API request to Dynamics 365."""
        if not await self.ensure_valid_token():
            raise Exception("No valid access token")
        
        if use_full_url:
            url = endpoint
        else:
            url = f"{self.org_url}/api/data/{self.API_VERSION}/{endpoint}"
        
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
            "OData-MaxVersion": "4.0",
            "OData-Version": "4.0",
            "Prefer": "return=representation",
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
                elif response.status == 401:
                    if await self.refresh_access_token():
                        return await self._make_request(
                            method, endpoint, params, json_data, use_full_url
                        )
                    raise Exception("Token refresh failed")
                else:
                    error = await response.text()
                    self.logger.error(
                        "dynamics365_api_error",
                        status=response.status,
                        error=error
                    )
                    return None
