"""
HubSpot Connector
Integrates with HubSpot API for CRM and marketing data.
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
class HubSpotConnector(OAuthConnector):
    """
    HubSpot API Connector.
    
    Syncs:
    - Contacts
    - Companies
    - Deals
    - Tickets
    - Products
    - Engagements (emails, calls, meetings)
    """
    
    connector_type = "hubspot"
    display_name = "HubSpot"
    description = "Connect to HubSpot CRM"
    supported_directions = [DataDirection.INBOUND, DataDirection.OUTBOUND]
    
    # OAuth settings
    auth_url = "https://app.hubspot.com/oauth/authorize"
    token_url = "https://api.hubapi.com/oauth/v1/token"
    oauth_scopes = [
        "crm.objects.contacts.read", "crm.objects.contacts.write",
        "crm.objects.companies.read", "crm.objects.companies.write",
        "crm.objects.deals.read", "crm.objects.deals.write",
        "crm.objects.owners.read",
    ]
    
    # API settings
    BASE_URL = "https://api.hubapi.com"
    
    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        self.api_key = config.credentials.get("api_key")  # For private apps
    
    async def connect(self) -> bool:
        """Connect to HubSpot API."""
        self.status = ConnectorStatus.CONNECTING
        
        try:
            # HubSpot can use OAuth or API key
            if self.api_key:
                self._access_token = self.api_key
            elif self.config.credentials.get("access_token"):
                self._access_token = self.config.credentials["access_token"]
                self._refresh_token = self.config.credentials.get("refresh_token")
                
                if not await self.ensure_valid_token():
                    self.status = ConnectorStatus.DISCONNECTED
                    return False
            else:
                self.status = ConnectorStatus.DISCONNECTED
                return False
            
            # Verify connection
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
        """Disconnect from HubSpot."""
        self._access_token = None
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test the HubSpot connection."""
        try:
            # Get account info
            result = await self._make_request("GET", "account-info/v3/details")
            
            if result:
                return {
                    "success": True,
                    "message": "Connected successfully",
                    "portal_id": result.get("portalId"),
                    "company_name": result.get("companyName"),
                }
            
            return {"success": False, "message": "Failed to fetch account info"}
            
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    async def fetch_data(
        self,
        resource_type: str,
        query: Optional[Dict[str, Any]] = None,
        cursor: Optional[str] = None,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch data from HubSpot."""
        object_map = {
            "contacts": "contacts",
            "companies": "companies",
            "deals": "deals",
            "tickets": "tickets",
            "products": "products",
        }
        
        obj_type = object_map.get(resource_type)
        if not obj_type:
            raise ValueError(f"Unknown resource type: {resource_type}")
        
        # Build request
        endpoint = f"crm/v3/objects/{obj_type}"
        params = {"limit": min(limit, 100)}
        
        if cursor:
            params["after"] = cursor
        
        if query:
            if "properties" in query:
                params["properties"] = ",".join(query["properties"])
        
        result = await self._make_request("GET", endpoint, params=params)
        
        if not result:
            return [], None
        
        records = result.get("results", [])
        paging = result.get("paging", {})
        next_cursor = paging.get("next", {}).get("after")
        
        return records, next_cursor
    
    async def push_data(
        self,
        resource_type: str,
        data: List[Dict[str, Any]]
    ) -> SyncResult:
        """Push data to HubSpot."""
        result = SyncResult(success=False)
        
        object_map = {
            "contacts": "contacts",
            "companies": "companies",
            "deals": "deals",
            "tickets": "tickets",
        }
        
        obj_type = object_map.get(resource_type)
        if not obj_type:
            result.errors.append(f"Cannot push resource type: {resource_type}")
            return result
        
        endpoint = f"crm/v3/objects/{obj_type}"
        
        for record in data:
            try:
                await self.rate_limiter.acquire()
                
                record_id = record.pop("id", None)
                
                if record_id:
                    # Update
                    response = await self._make_request(
                        "PATCH",
                        f"{endpoint}/{record_id}",
                        json_data={"properties": record}
                    )
                    if response:
                        result.records_updated += 1
                else:
                    # Create
                    response = await self._make_request(
                        "POST",
                        endpoint,
                        json_data={"properties": record}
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
        return ["contacts", "companies", "deals", "tickets", "products"]
    
    async def search(
        self,
        object_type: str,
        filters: List[Dict[str, Any]],
        properties: Optional[List[str]] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Search objects using HubSpot's search API."""
        endpoint = f"crm/v3/objects/{object_type}/search"
        
        payload = {
            "filterGroups": [{"filters": filters}],
            "limit": limit,
        }
        
        if properties:
            payload["properties"] = properties
        
        result = await self._make_request("POST", endpoint, json_data=payload)
        return result.get("results", []) if result else []
    
    async def get_contact(
        self,
        contact_id: str,
        properties: Optional[List[str]] = None
    ) -> Optional[Dict[str, Any]]:
        """Get a specific contact."""
        params = {}
        if properties:
            params["properties"] = ",".join(properties)
        
        return await self._make_request(
            "GET",
            f"crm/v3/objects/contacts/{contact_id}",
            params=params
        )
    
    async def create_contact(
        self,
        email: str,
        firstname: Optional[str] = None,
        lastname: Optional[str] = None,
        company: Optional[str] = None,
        **properties
    ) -> Optional[Dict[str, Any]]:
        """Create a contact."""
        props = {"email": email, **properties}
        if firstname:
            props["firstname"] = firstname
        if lastname:
            props["lastname"] = lastname
        if company:
            props["company"] = company
        
        return await self._make_request(
            "POST",
            "crm/v3/objects/contacts",
            json_data={"properties": props}
        )
    
    async def create_deal(
        self,
        dealname: str,
        pipeline: str,
        dealstage: str,
        amount: Optional[float] = None,
        **properties
    ) -> Optional[Dict[str, Any]]:
        """Create a deal."""
        props = {
            "dealname": dealname,
            "pipeline": pipeline,
            "dealstage": dealstage,
            **properties
        }
        if amount is not None:
            props["amount"] = str(amount)
        
        return await self._make_request(
            "POST",
            "crm/v3/objects/deals",
            json_data={"properties": props}
        )
    
    async def associate_objects(
        self,
        from_object_type: str,
        from_object_id: str,
        to_object_type: str,
        to_object_id: str,
        association_type: str
    ) -> Optional[Dict[str, Any]]:
        """Create an association between two objects."""
        return await self._make_request(
            "PUT",
            f"crm/v3/objects/{from_object_type}/{from_object_id}/associations/{to_object_type}/{to_object_id}/{association_type}",
            json_data={}
        )
    
    async def get_owners(self) -> List[Dict[str, Any]]:
        """Get all HubSpot owners."""
        result = await self._make_request("GET", "crm/v3/owners")
        return result.get("results", []) if result else []
    
    async def get_pipelines(self, object_type: str = "deals") -> List[Dict[str, Any]]:
        """Get pipelines for an object type."""
        result = await self._make_request("GET", f"crm/v3/pipelines/{object_type}")
        return result.get("results", []) if result else []
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Optional[Dict]:
        """Make an API request to HubSpot."""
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
                if response.status in [200, 201, 204]:
                    if response.status == 204:
                        return {}
                    return await response.json()
                elif response.status == 401:
                    if self._refresh_token and await self.refresh_access_token():
                        return await self._make_request(method, endpoint, params, json_data)
                    raise Exception("Token refresh failed")
                else:
                    error = await response.text()
                    self.logger.error(
                        "hubspot_api_error",
                        status=response.status,
                        error=error
                    )
                    return None
