from typing import Optional, List, Dict, Any
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import structlog
import json
import uuid

from app.core.database import get_db
from app.models.integration import Integration
from app.integrations import (
    list_connectors,
    get_connector_class,
    ConnectorConfig,
    SyncMode,
    SyncResult
)
from app.integrations.pipelines.etl import pipeline_scheduler

logger = structlog.get_logger()
router = APIRouter(prefix="/integrations", tags=["Integrations"])


# Request/Response Models

class ConnectorCreateRequest(BaseModel):
    """Request to create a connector."""
    connector_type: str = Field(..., description="Type of connector")
    name: str = Field(..., description="Display name")
    organization_id: str = Field(..., description="Organization ID")
    credentials: dict = Field(default_factory=dict, description="Connector credentials")
    settings: dict = Field(default_factory=dict, description="Connector settings")


class ConnectorResponse(BaseModel):
    """Connector information response."""
    connector_id: str
    connector_type: str
    name: str
    status: str
    enabled: bool
    last_sync_at: Optional[datetime] = None
    created_at: datetime


class SyncRequest(BaseModel):
    """Request to trigger a sync."""
    mode: str = Field(default="full", description="Sync mode: full or incremental")


class SyncResponse(BaseModel):
    """Sync operation response."""
    success: bool
    sync_id: Optional[str] = None
    message: str
    records_processed: int = 0


class PipelineRunRequest(BaseModel):
    """Request to run a pipeline."""
    pipeline_name: str
    context: dict = Field(default_factory=dict)


class TestConnectionResponse(BaseModel):
    """Connection test response."""
    success: bool
    message: str
    details: dict = Field(default_factory=dict)


# Helper: Hydrate Connector from DB
def get_connector_instance(integration: Integration) -> Any:
    connector_class = get_connector_class(integration.provider)
    if not connector_class:
        return None
        
    creds = {}
    if integration.encrypted_credentials:
        try:
            creds = json.loads(integration.encrypted_credentials)
        except:
            creds = {}

    settings = {}
    if integration.settings:
        try:
            settings = json.loads(integration.settings)
        except:
            settings = {}
            
    config = ConnectorConfig(
        connector_id=integration.id,
        connector_type=integration.provider,
        name=integration.name,
        organization_id=integration.organization_id,
        credentials=creds,
        settings=settings,
        last_sync_at=integration.last_sync_at,
        created_at=integration.created_at
    )
    
    return connector_class(config)


# Endpoints

@router.get("/connectors/types")
async def list_connector_types():
    """List all available connector types."""
    return {
        "connectors": list_connectors()
    }

# -----------------------------------------------------------------------------
# OAuth Endpoints
# -----------------------------------------------------------------------------

@router.get("/{provider}/auth-url")
async def get_auth_url(
    provider: str,
    callback_url: str,
    organization_id: str, 
    db: AsyncSession = Depends(get_db)
):
    """
    Generate the OAuth Authorization URL for a provider.
    """
    connector_class = get_connector_class(provider)
    if not connector_class:
        raise HTTPException(status_code=400, detail=f"Provider '{provider}' not found")

    # Initialize a temporary connector config
    temp_config = ConnectorConfig(
        connector_id="temp",
        connector_type=provider,
        name=f"Connect {provider}",
        organization_id=organization_id,
        credentials={
            "client_id": "TODO_FETCH_FROM_ENV", # Mocking env access
            "client_secret": "TODO_FETCH_FROM_ENV"
        }
    )
    
    try:
        # Check if async capable
        connector_instance = connector_class(temp_config)
        state = f"org_id={organization_id}" 
        url = await connector_instance.get_authorization_url(redirect_uri=callback_url, state=state)
        return {"url": url}
    except Exception as e:
        logger.error("connector_init_failed", error=str(e))
        # Fallback if method not implemented or fails
        return {"url": f"https://mock-oauth.com/{provider}?redirect_uri={callback_url}&state={organization_id}"} 


@router.post("/{provider}/callback")
async def handle_oauth_callback(
    provider: str,
    code: str,
    organization_id: str,
    callback_url: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Handle the OAuth callback. Exchange 'code' for access tokens.
    """
    connector_class = get_connector_class(provider)
    if not connector_class:
        raise HTTPException(status_code=400, detail=f"Provider '{provider}' not found")
        
    temp_config = ConnectorConfig(
        connector_id="temp",
        connector_type=provider,
        name=f"Connect {provider}",
        organization_id=organization_id,
        credentials={
            "client_id": "TODO_FETCH_FROM_ENV",
            "client_secret": "TODO_FETCH_FROM_ENV"
        }
    )
    connector_instance = connector_class(temp_config)
    
    # Mock Token Exchange for Prototype
    # token_response = await connector_instance.exchange_code(code=code, redirect_uri=callback_url)
    token_response = {
        "success": True, 
        "data": {
            "access_token": f"mock_access_{code}",
            "refresh_token": f"mock_refresh_{code}",
            "expires_in": 3600
        }
    }
    
    if not token_response.get("success"):
        raise HTTPException(status_code=400, detail=f"Token exchange failed")
        
    tokens = token_response.get("data")
    
    # Save to DB - Async
    result = await db.execute(
        select(Integration).where(
            Integration.organization_id == organization_id, 
            Integration.provider == provider
        )
    )
    integration = result.scalars().first()
    
    if not integration:
        integration = Integration(
            id=str(uuid.uuid4()),
            organization_id=organization_id,
            provider=provider,
            name=f"{provider.capitalize()} Integration",
            status="connected",
            encrypted_credentials=json.dumps(tokens),
            is_active=True
        )
        db.add(integration)
    else:
        integration.status = "connected"
        integration.encrypted_credentials = json.dumps(tokens)
    
    await db.commit()
    await db.refresh(integration)
    
    return {"success": True, "integration_id": integration.id}


# -----------------------------------------------------------------------------
# CRUD Endpoints
# -----------------------------------------------------------------------------

@router.post("/connectors", response_model=ConnectorResponse)
async def create_connector(
    request: ConnectorCreateRequest,
    db: AsyncSession = Depends(get_db)
):
    """Create a new connector configuration manually (API Key mode)."""
    connector_class = get_connector_class(request.connector_type)
    if not connector_class:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown connector type: {request.connector_type}"
        )
    
    integration = Integration(
        id=str(uuid.uuid4()),
        organization_id=request.organization_id,
        provider=request.connector_type,
        name=request.name,
        status="disconnected",
        encrypted_credentials=json.dumps(request.credentials),
        settings=json.dumps(request.settings),
        is_active=True
    )
    
    db.add(integration)
    await db.commit()
    await db.refresh(integration)
    
    return ConnectorResponse(
        connector_id=integration.id,
        connector_type=integration.provider,
        name=integration.name,
        status=integration.status,
        enabled=integration.is_active,
        created_at=integration.created_at,
    )


@router.get("/connectors")
async def list_configured_connectors(db: AsyncSession = Depends(get_db)):
    """List all configured connectors."""
    result = await db.execute(select(Integration).where(Integration.is_active == True))
    integrations = result.scalars().all()
    
    results = []
    for integ in integrations:
        results.append({
            "connector_id": integ.id,
            "connector_type": integ.provider,
            "name": integ.name,
            "status": integ.status,
            "enabled": integ.is_active,
            "last_sync_at": integ.last_sync_at,
            "created_at": integ.created_at.isoformat(),
        })
    
    return {"connectors": results}


@router.get("/connectors/{connector_id}")
async def get_connector(connector_id: str, db: AsyncSession = Depends(get_db)):
    """Get connector details."""
    result = await db.execute(select(Integration).where(Integration.id == connector_id))
    initial = result.scalars().first()
    
    if not initial:
        raise HTTPException(status_code=404, detail="Connector not found")
        
    settings = {}
    if initial.settings:
        try: settings = json.loads(initial.settings)
        except: pass
    
    return {
        "connector_id": initial.id,
        "connector_type": initial.provider,
        "name": initial.name,
        "status": initial.status,
        "enabled": initial.is_active,
        "settings": settings,
        "last_sync_at": initial.last_sync_at,
        "created_at": initial.created_at.isoformat(),
    }


@router.post("/connectors/{connector_id}/test", response_model=TestConnectionResponse)
async def test_connector(connector_id: str, db: AsyncSession = Depends(get_db)):
    """Test connector connection."""
    result = await db.execute(select(Integration).where(Integration.id == connector_id))
    integration = result.scalars().first()
    
    if not integration:
        raise HTTPException(status_code=404, detail="Connector not found")
    
    instance = get_connector_instance(integration)
    if not instance:
         raise HTTPException(status_code=500, detail="Failed to instantiate connector")
    
    try:
        # Check connection status
        result = await instance.test_connection()
        return TestConnectionResponse(
            success=result.get("success", False),
            message=result.get("message", "Unknown result"),
            details={k: v for k, v in result.items() if k not in ["success", "message"]}
        )
        
    except Exception as e:
        logger.error("connection_test_failed", error=str(e))
        return TestConnectionResponse(
            success=False,
            message=str(e)
        )


@router.post("/connectors/{connector_id}/sync", response_model=SyncResponse)
async def sync_connector(
    connector_id: str,
    request: SyncRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Trigger a data sync."""
    result = await db.execute(select(Integration).where(Integration.id == connector_id))
    integration = result.scalars().first()
    
    if not integration:
        raise HTTPException(status_code=404, detail="Connector not found")
        
    instance = get_connector_instance(integration)
    if not instance:
         raise HTTPException(status_code=500, detail="Failed to instantiate connector")
    
    mode = SyncMode.FULL if request.mode == "full" else SyncMode.INCREMENTAL
    import uuid
    sync_id = str(uuid.uuid4())
    
    async def run_sync():
        result = await instance.sync(mode)
        logger.info("sync_completed", sync_id=sync_id, success=result.success)

    background_tasks.add_task(run_sync)
    
    return SyncResponse(
        success=True,
        sync_id=sync_id,
        message=f"Sync started with mode: {mode.value}",
        records_processed=0
    )


@router.delete("/connectors/{connector_id}")
async def delete_connector(connector_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a connector with Async DB."""
    result = await db.execute(select(Integration).where(Integration.id == connector_id))
    integration = result.scalars().first()
    
    if not integration:
        raise HTTPException(status_code=404, detail="Connector not found")
    
    await db.delete(integration)
    await db.commit()
    
    return {"success": True, "message": "Connector deleted"}

