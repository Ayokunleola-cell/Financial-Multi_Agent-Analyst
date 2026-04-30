"""
Salesforce Connector
Integrates with Salesforce REST API for CRM data sync.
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
class SalesforceConnector(OAuthConnector):
    """
    Salesforce REST API Connector.
    
    Syncs:
    - Accounts
    - Contacts
    - Leads
    - Opportunities
    - Cases
    - Custom Objects
    """
    
    connector_type = "salesforce"
    display_name = "Salesforce"
    description = "Connect to Salesforce CRM"
    supported_directions = [DataDirection.INBOUND, DataDirection.OUTBOUND]
    
    # OAuth settings
    auth_url = "https://login.salesforce.com/services/oauth2/authorize"
    token_url = "https://login.salesforce.com/services/oauth2/token"
    oauth_scopes = ["full", "refresh_token", "offline_access"]
    
    # API settings
    API_VERSION = "v58.0"
    
    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        self.instance_url = config.credentials.get("instance_url")
        self.sandbox = config.settings.get("sandbox", False)
        
        if self.sandbox:
            self.auth_url = "https://test.salesforce.com/services/oauth2/authorize"
            self.token_url = "https://test.salesforce.com/services/oauth2/token"
    
    async def connect(self) -> bool:
        """Connect to Salesforce API."""
        self.status = ConnectorStatus.CONNECTING
        
        try:
            if self.config.credentials.get("access_token"):
                self._access_token = self.config.credentials["access_token"]
                self._refresh_token = self.config.credentials.get("refresh_token")
                self.instance_url = self.config.credentials.get("instance_url")
                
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
        """Disconnect from Salesforce."""
        self._access_token = None
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test the Salesforce connection."""
        try:
            if not await self.connect():
                return {
                    "success": False,
                    "message": "Failed to connect. OAuth authorization required."
                }
            
            # Get user info
            user_info = await self._make_request("GET", "")
            
            if user_info:
                return {
                    "success": True,
                    "message": "Connected successfully",
                    "organization_id": user_info.get("organization_id"),
                    "user_id": user_info.get("user_id"),
                    "instance_url": self.instance_url,
                }
            
            return {"success": False, "message": "Failed to fetch user info"}
            
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    async def fetch_data(
        self,
        resource_type: str,
        query: Optional[Dict[str, Any]] = None,
        cursor: Optional[str] = None,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch data from Salesforce using SOQL."""
        object_map = {
            "accounts": "Account",
            "contacts": "Contact",
            "leads": "Lead",
            "opportunities": "Opportunity",
            "cases": "Case",
            "tasks": "Task",
            "events": "Event",
        }
        
        sobject = object_map.get(resource_type, resource_type)
        
        # Build SOQL query
        if cursor:
            # Use the nextRecordsUrl
            result = await self._make_request("GET", cursor, use_full_url=True)
        else:
            # Get fields for object
            fields = await self._get_object_fields(sobject)
            field_list = ", ".join(fields[:50])  # Limit fields
            
            soql = f"SELECT {field_list} FROM {sobject}"
            
            # Add WHERE clauses
            where_clauses = []
            if query:
                if "since" in query:
                    where_clauses.append(f"LastModifiedDate > {query['since']}")
                if "owner_id" in query:
                    where_clauses.append(f"OwnerId = '{query['owner_id']}'")
            
            if where_clauses:
                soql += f" WHERE {' AND '.join(where_clauses)}"
            
            soql += f" LIMIT {limit}"
            
            result = await self._make_request(
                "GET",
                f"query/?q={aiohttp.helpers.quote(soql)}"
            )
        
        if not result:
            return [], None
        
        records = result.get("records", [])
        next_url = result.get("nextRecordsUrl")
        
        return records, next_url
    
    async def push_data(
        self,
        resource_type: str,
        data: List[Dict[str, Any]]
    ) -> SyncResult:
        """Push data to Salesforce."""
        result = SyncResult(success=False)
        
        object_map = {
            "accounts": "Account",
            "contacts": "Contact",
            "leads": "Lead",
            "opportunities": "Opportunity",
            "cases": "Case",
        }
        
        sobject = object_map.get(resource_type, resource_type)
        
        for record in data:
            try:
                await self.rate_limiter.acquire()
                
                record_id = record.pop("Id", None) or record.pop("id", None)
                
                if record_id:
                    # Update
                    response = await self._make_request(
                        "PATCH",
                        f"sobjects/{sobject}/{record_id}",
                        json_data=record
                    )
                    result.records_updated += 1
                else:
                    # Create
                    response = await self._make_request(
                        "POST",
                        f"sobjects/{sobject}",
                        json_data=record
                    )
                    if response and response.get("success"):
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
            "cases", "tasks", "events"
        ]
    
    async def _get_object_fields(self, sobject: str) -> List[str]:
        """Get field names for an object."""
        result = await self._make_request("GET", f"sobjects/{sobject}/describe")
        
        if result and result.get("fields"):
            return [f["name"] for f in result["fields"] if f.get("type") != "address"]
        
        # Fallback to common fields
        return ["Id", "Name", "CreatedDate", "LastModifiedDate"]
    
    async def run_soql(self, query: str) -> List[Dict[str, Any]]:
        """Run a SOQL query."""
        result = await self._make_request(
            "GET",
            f"query/?q={aiohttp.helpers.quote(query)}"
        )
        return result.get("records", []) if result else []
    
    async def get_account(self, account_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific account."""
        return await self._make_request("GET", f"sobjects/Account/{account_id}")
    
    async def search(self, search_term: str) -> List[Dict[str, Any]]:
        """Search across all objects using SOSL."""
        sosl = f"FIND {{{search_term}}} IN ALL FIELDS RETURNING Account(Id, Name), Contact(Id, Name, Email), Lead(Id, Name, Email)"
        
        result = await self._make_request(
            "GET",
            f"search/?q={aiohttp.helpers.quote(sosl)}"
        )
        
        return result.get("searchRecords", []) if result else []
    
    async def create_task(
        self,
        subject: str,
        what_id: Optional[str] = None,
        who_id: Optional[str] = None,
        due_date: Optional[str] = None,
        description: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Create a task."""
        task_data = {
            "Subject": subject,
            "Status": "Not Started",
            "Priority": "Normal",
        }
        
        if what_id:
            task_data["WhatId"] = what_id
        if who_id:
            task_data["WhoId"] = who_id
        if due_date:
            task_data["ActivityDate"] = due_date
        if description:
            task_data["Description"] = description
        
        return await self._make_request("POST", "sobjects/Task", json_data=task_data)
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None,
        use_full_url: bool = False
    ) -> Optional[Dict]:
        """Make an API request to Salesforce."""
        if not await self.ensure_valid_token():
            raise Exception("No valid access token")
        
        if not self.instance_url:
            raise Exception("No instance URL")
        
        if use_full_url:
            url = f"{self.instance_url}{endpoint}"
        else:
            url = f"{self.instance_url}/services/data/{self.API_VERSION}/{endpoint}"
        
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
                    if await self.refresh_access_token():
                        return await self._make_request(
                            method, endpoint, params, json_data, use_full_url
                        )
                    raise Exception("Token refresh failed")
                else:
                    error = await response.text()
                    self.logger.error(
                        "salesforce_api_error",
                        status=response.status,
                        error=error
                    )
                    return None
