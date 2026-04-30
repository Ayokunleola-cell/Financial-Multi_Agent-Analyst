"""
Plaid Connector
Integrates with Plaid API for banking data and transactions.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import aiohttp
import structlog

from app.integrations.base import (
    APIKeyConnector, ConnectorConfig, ConnectorStatus,
    DataDirection, register_connector
)
from app.core.config import settings

logger = structlog.get_logger()


@register_connector
class PlaidConnector(APIKeyConnector):
    """
    Plaid API Connector.
    
    Capabilities:
    - Bank account linking
    - Transaction retrieval
    - Balance checking
    - Identity verification
    - Income verification
    """
    
    connector_type = "plaid"
    display_name = "Plaid"
    description = "Connect to bank accounts via Plaid"
    supported_directions = [DataDirection.INBOUND]
    
    # API settings
    ENVIRONMENTS = {
        "sandbox": "https://sandbox.plaid.com",
        "development": "https://development.plaid.com",
        "production": "https://production.plaid.com",
    }
    
    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        self.environment = config.settings.get("environment", "sandbox")
        self.base_url = self.ENVIRONMENTS.get(self.environment, self.ENVIRONMENTS["sandbox"])
        self.client_id = config.credentials.get("client_id")
        self.secret = config.credentials.get("secret")
        self.access_token = config.credentials.get("access_token")
    
    async def connect(self) -> bool:
        """Verify Plaid credentials."""
        self.status = ConnectorStatus.CONNECTING
        
        try:
            if not self.client_id or not self.secret:
                self.logger.error("missing_credentials")
                self.status = ConnectorStatus.ERROR
                return False
            
            # Verify by making a test request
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
        """Disconnect from Plaid."""
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test Plaid connection."""
        try:
            # Test by getting categories (doesn't require access token)
            result = await self._make_request(
                "POST",
                "/categories/get",
                {}
            )
            
            if result:
                return {
                    "success": True,
                    "message": "Plaid API connection successful",
                    "environment": self.environment,
                }
            
            return {"success": False, "message": "API request failed"}
            
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    async def fetch_data(
        self,
        resource_type: str,
        query: Optional[Dict[str, Any]] = None,
        cursor: Optional[str] = None,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch data from Plaid."""
        if resource_type == "transactions":
            return await self._fetch_transactions(query, cursor, limit)
        elif resource_type == "accounts":
            accounts = await self.get_accounts()
            return accounts, None
        elif resource_type == "balances":
            balances = await self.get_balances()
            return balances, None
        else:
            raise ValueError(f"Unknown resource type: {resource_type}")
    
    async def get_syncable_resources(self) -> List[str]:
        """Get syncable resources."""
        return ["transactions", "accounts", "balances"]
    
    async def create_link_token(
        self,
        user_id: str,
        redirect_uri: Optional[str] = None,
        products: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Create a Link token for Plaid Link initialization."""
        request_body = {
            "user": {"client_user_id": user_id},
            "client_name": "Stoicism Platform",
            "products": products or ["transactions"],
            "country_codes": ["US"],
            "language": "en",
        }
        
        if redirect_uri:
            request_body["redirect_uri"] = redirect_uri
        
        result = await self._make_request("POST", "/link/token/create", request_body)
        
        return result or {}
    
    async def exchange_public_token(self, public_token: str) -> Dict[str, Any]:
        """Exchange a public token for an access token."""
        result = await self._make_request(
            "POST",
            "/item/public_token/exchange",
            {"public_token": public_token}
        )
        
        if result:
            self.access_token = result.get("access_token")
        
        return result or {}
    
    async def get_accounts(self) -> List[Dict[str, Any]]:
        """Get linked bank accounts."""
        if not self.access_token:
            raise Exception("No access token. Link a bank account first.")
        
        result = await self._make_request(
            "POST",
            "/accounts/get",
            {"access_token": self.access_token}
        )
        
        if result:
            return result.get("accounts", [])
        return []
    
    async def get_balances(self) -> List[Dict[str, Any]]:
        """Get account balances."""
        if not self.access_token:
            raise Exception("No access token. Link a bank account first.")
        
        result = await self._make_request(
            "POST",
            "/accounts/balance/get",
            {"access_token": self.access_token}
        )
        
        if result:
            return result.get("accounts", [])
        return []
    
    async def _fetch_transactions(
        self,
        query: Optional[Dict[str, Any]] = None,
        cursor: Optional[str] = None,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Fetch transactions with pagination."""
        if not self.access_token:
            raise Exception("No access token. Link a bank account first.")
        
        query = query or {}
        
        # Date range
        end_date = query.get("end_date", datetime.now().strftime("%Y-%m-%d"))
        start_date = query.get(
            "start_date",
            (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        )
        
        request_body = {
            "access_token": self.access_token,
            "start_date": start_date,
            "end_date": end_date,
            "options": {
                "count": limit,
                "offset": int(cursor) if cursor else 0,
            }
        }
        
        if "account_ids" in query:
            request_body["options"]["account_ids"] = query["account_ids"]
        
        result = await self._make_request(
            "POST",
            "/transactions/get",
            request_body
        )
        
        if not result:
            return [], None
        
        transactions = result.get("transactions", [])
        total = result.get("total_transactions", 0)
        current_offset = int(cursor) if cursor else 0
        next_offset = current_offset + len(transactions)
        
        next_cursor = str(next_offset) if next_offset < total else None
        
        return transactions, next_cursor
    
    async def get_transactions(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        account_ids: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Get all transactions for a date range."""
        query = {}
        if start_date:
            query["start_date"] = start_date
        if end_date:
            query["end_date"] = end_date
        if account_ids:
            query["account_ids"] = account_ids
        
        transactions = []
        cursor = None
        
        while True:
            batch, next_cursor = await self._fetch_transactions(query, cursor)
            transactions.extend(batch)
            
            if not next_cursor:
                break
            cursor = next_cursor
        
        return transactions
    
    async def get_identity(self) -> Dict[str, Any]:
        """Get account holder identity information."""
        if not self.access_token:
            raise Exception("No access token")
        
        result = await self._make_request(
            "POST",
            "/identity/get",
            {"access_token": self.access_token}
        )
        
        return result or {}
    
    async def get_institution(self, institution_id: str) -> Dict[str, Any]:
        """Get information about a financial institution."""
        result = await self._make_request(
            "POST",
            "/institutions/get_by_id",
            {
                "institution_id": institution_id,
                "country_codes": ["US"],
            }
        )
        
        if result:
            return result.get("institution", {})
        return {}
    
    async def sync_transactions(self, cursor: Optional[str] = None) -> Dict[str, Any]:
        """Use the Sync endpoint for incremental transaction updates."""
        if not self.access_token:
            raise Exception("No access token")
        
        request_body = {"access_token": self.access_token}
        if cursor:
            request_body["cursor"] = cursor
        
        result = await self._make_request(
            "POST",
            "/transactions/sync",
            request_body
        )
        
        return result or {}
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Dict[str, Any]
    ) -> Optional[Dict]:
        """Make an API request to Plaid."""
        url = f"{self.base_url}{endpoint}"
        
        # Add credentials
        data["client_id"] = self.client_id
        data["secret"] = self.secret
        
        headers = {
            "Content-Type": "application/json",
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.request(
                method,
                url,
                headers=headers,
                json=data
            ) as response:
                result = await response.json()
                
                if response.status == 200:
                    return result
                else:
                    error_code = result.get("error_code")
                    error_message = result.get("error_message")
                    self.logger.error(
                        "plaid_api_error",
                        status=response.status,
                        error_code=error_code,
                        error_message=error_message
                    )
                    return None
