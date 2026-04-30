"""
Agent Builder API
REST endpoints for agent builder studio.
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import structlog

from app.agents.builder import (
    TemplateCategory,
    TemplateDifficulty,
    NodeType,
    WorkflowDefinition,
    get_template_library,
    get_version_control,
    VersionStatus,
)
from app.core.tenancy import get_current_tenant

router = APIRouter(prefix="/agent-builder", tags=["Agent Builder"])
logger = structlog.get_logger()


# ==================== Request/Response Models ====================

class WorkflowNodeRequest(BaseModel):
    """Workflow node configuration."""
    id: str
    type: str
    name: str
    description: str = ""
    config: Dict[str, Any] = {}
    position: Dict[str, float] = {"x": 0, "y": 0}
    inputs: List[str] = []
    outputs: List[str] = []


class WorkflowEdgeRequest(BaseModel):
    """Workflow edge configuration."""
    id: str
    source: str
    target: str
    sourceHandle: str = "output"
    targetHandle: str = "input"
    label: Optional[str] = None
    condition: Optional[str] = None


class WorkflowRequest(BaseModel):
    """Complete workflow definition."""
    name: str
    description: str = ""
    nodes: List[WorkflowNodeRequest]
    edges: List[WorkflowEdgeRequest]
    variables: Dict[str, Any] = {}
    settings: Dict[str, Any] = {}


class CreateAgentRequest(BaseModel):
    """Request to create a new agent."""
    name: str = Field(..., min_length=2, max_length=100)
    description: str = Field(..., max_length=500)
    template_id: Optional[str] = None
    workflow: Optional[WorkflowRequest] = None
    tags: List[str] = []
    icon: str = "bot"
    color: str = "#6366f1"


class UpdateAgentRequest(BaseModel):
    """Request to update agent metadata."""
    name: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    icon: Optional[str] = None
    color: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None


class SaveVersionRequest(BaseModel):
    """Request to save a new version."""
    workflow: WorkflowRequest
    config: Dict[str, Any] = {}
    message: str = ""
    increment_level: str = "patch"  # major, minor, patch


class TemplateResponse(BaseModel):
    """Template response."""
    id: str
    name: str
    description: str
    category: str
    difficulty: str
    tags: List[str]
    icon: str
    color: str
    estimated_setup_time: int
    required_integrations: List[str]
    use_count: int
    rating: float
    is_official: bool


class AgentResponse(BaseModel):
    """Agent response."""
    id: str
    name: str
    description: str
    template_id: Optional[str]
    current_version: Optional[str]
    published_version: Optional[str]
    is_active: bool
    is_published: bool
    tags: List[str]
    icon: str
    color: str
    execution_count: int
    success_rate: float
    created_at: str
    updated_at: str


class VersionResponse(BaseModel):
    """Version response."""
    id: str
    agent_id: str
    version_number: str
    status: str
    message: str
    author_id: Optional[str]
    created_at: str
    published_at: Optional[str]
    checksum: str


# ==================== Template Endpoints ====================

@router.get("/templates")
async def list_templates(
    category: Optional[str] = None,
    difficulty: Optional[str] = None,
    search: Optional[str] = None,
):
    """List available agent templates."""
    library = get_template_library()
    
    category_filter = None
    if category:
        try:
            category_filter = TemplateCategory(category)
        except ValueError:
            pass
    
    difficulty_filter = None
    if difficulty:
        try:
            difficulty_filter = TemplateDifficulty(difficulty)
        except ValueError:
            pass
    
    templates = library.list_templates(
        category=category_filter,
        difficulty=difficulty_filter,
        search=search,
    )
    
    return {
        "templates": [
            TemplateResponse(
                id=t.id,
                name=t.name,
                description=t.description,
                category=t.category.value,
                difficulty=t.difficulty.value,
                tags=t.tags,
                icon=t.icon,
                color=t.color,
                estimated_setup_time=t.estimated_setup_time,
                required_integrations=t.required_integrations,
                use_count=t.use_count,
                rating=t.rating,
                is_official=t.is_official,
            )
            for t in templates
        ],
        "total": len(templates),
    }


@router.get("/templates/categories")
async def list_template_categories():
    """List template categories."""
    library = get_template_library()
    return {"categories": library.get_categories()}


@router.get("/templates/{template_id}")
async def get_template(template_id: str):
    """Get template details including workflow."""
    library = get_template_library()
    template = library.get_template(template_id)
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    return template.to_dict()


@router.post("/templates/{template_id}/use")
async def use_template(template_id: str, request: CreateAgentRequest):
    """Create an agent from a template."""
    library = get_template_library()
    template = library.get_template(template_id)
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    tenant_id = get_current_tenant() or "default"
    version_control = get_version_control()
    
    # Create agent from template
    agent = version_control.create_agent(
        name=request.name or template.name,
        description=request.description or template.description,
        tenant_id=tenant_id,
        created_by="current_user",  # TODO: get from auth
        template_id=template_id,
        initial_workflow=template.workflow.to_dict(),
        initial_config={"tags": template.tags},
    )
    
    # Increment template use count
    library.increment_use_count(template_id)
    
    return {
        "agent": agent.to_dict(),
        "message": f"Agent created from template '{template.name}'",
    }


# ==================== Agent CRUD Endpoints ====================

@router.post("/agents")
async def create_agent(request: CreateAgentRequest):
    """Create a new custom agent."""
    tenant_id = get_current_tenant() or "default"
    version_control = get_version_control()
    
    # Prepare initial workflow
    initial_workflow = None
    if request.workflow:
        initial_workflow = {
            "id": f"wf-{request.name.lower().replace(' ', '-')}",
            "name": request.workflow.name,
            "description": request.workflow.description,
            "nodes": [n.dict() for n in request.workflow.nodes],
            "edges": [e.dict() for e in request.workflow.edges],
            "variables": request.workflow.variables,
            "settings": request.workflow.settings,
        }
    
    agent = version_control.create_agent(
        name=request.name,
        description=request.description,
        tenant_id=tenant_id,
        created_by="current_user",  # TODO: get from auth
        template_id=request.template_id,
        initial_workflow=initial_workflow,
        initial_config={
            "tags": request.tags,
            "icon": request.icon,
            "color": request.color,
        },
    )
    
    # Update metadata
    version_control.update_agent_metadata(
        agent.id,
        tags=request.tags,
        icon=request.icon,
        color=request.color,
    )
    
    return agent.to_dict()


@router.get("/agents")
async def list_agents(
    include_inactive: bool = False,
):
    """List custom agents for current tenant."""
    tenant_id = get_current_tenant() or "default"
    version_control = get_version_control()
    
    agents = version_control.list_agents(
        tenant_id=tenant_id,
        include_inactive=include_inactive,
    )
    
    return {
        "agents": [
            AgentResponse(
                id=a.id,
                name=a.name,
                description=a.description,
                template_id=a.template_id,
                current_version=a.current_version,
                published_version=a.published_version,
                is_active=a.is_active,
                is_published=a.is_published,
                tags=a.tags,
                icon=a.icon,
                color=a.color,
                execution_count=a.execution_count,
                success_rate=(a.success_count / a.execution_count * 100) if a.execution_count > 0 else 0,
                created_at=a.created_at.isoformat(),
                updated_at=a.updated_at.isoformat(),
            )
            for a in agents
        ],
        "total": len(agents),
    }


@router.get("/agents/{agent_id}")
async def get_agent(agent_id: str):
    """Get agent details with current workflow."""
    version_control = get_version_control()
    
    agent = version_control.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Get current version
    current_version = version_control.get_current_version(agent_id)
    
    result = agent.to_dict()
    if current_version:
        result["workflow"] = current_version.workflow
        result["config"] = current_version.config
        result["version_info"] = {
            "id": current_version.id,
            "version_number": current_version.version_number,
            "status": current_version.status.value,
            "created_at": current_version.created_at.isoformat(),
        }
    
    return result


@router.put("/agents/{agent_id}")
async def update_agent(agent_id: str, request: UpdateAgentRequest):
    """Update agent metadata."""
    version_control = get_version_control()
    
    updates = {k: v for k, v in request.dict().items() if v is not None}
    
    agent = version_control.update_agent_metadata(agent_id, **updates)
    
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return agent.to_dict()


@router.delete("/agents/{agent_id}")
async def delete_agent(agent_id: str, hard: bool = False):
    """Delete an agent."""
    version_control = get_version_control()
    
    success = version_control.delete_agent(agent_id, hard_delete=hard)
    
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return {"status": "deleted", "agent_id": agent_id}


# ==================== Version Endpoints ====================

@router.post("/agents/{agent_id}/versions")
async def save_version(agent_id: str, request: SaveVersionRequest):
    """Save a new version of an agent."""
    version_control = get_version_control()
    
    workflow_dict = {
        "id": f"wf-{agent_id}",
        "name": request.workflow.name,
        "description": request.workflow.description,
        "nodes": [n.dict() for n in request.workflow.nodes],
        "edges": [e.dict() for e in request.workflow.edges],
        "variables": request.workflow.variables,
        "settings": request.workflow.settings,
    }
    
    try:
        version = version_control.create_version(
            agent_id=agent_id,
            workflow=workflow_dict,
            config=request.config,
            message=request.message,
            author_id="current_user",  # TODO: get from auth
            increment_level=request.increment_level,
        )
        
        return {
            "version": VersionResponse(
                id=version.id,
                agent_id=version.agent_id,
                version_number=version.version_number,
                status=version.status.value,
                message=version.message,
                author_id=version.author_id,
                created_at=version.created_at.isoformat(),
                published_at=version.published_at.isoformat() if version.published_at else None,
                checksum=version.checksum,
            ),
            "message": f"Version {version.version_number} saved",
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/agents/{agent_id}/versions")
async def list_versions(
    agent_id: str,
    status: Optional[str] = None,
    limit: int = 50,
):
    """List versions for an agent."""
    version_control = get_version_control()
    
    status_filter = None
    if status:
        try:
            status_filter = VersionStatus(status)
        except ValueError:
            pass
    
    versions = version_control.list_versions(
        agent_id=agent_id,
        status=status_filter,
        limit=limit,
    )
    
    return {
        "versions": [
            VersionResponse(
                id=v.id,
                agent_id=v.agent_id,
                version_number=v.version_number,
                status=v.status.value,
                message=v.message,
                author_id=v.author_id,
                created_at=v.created_at.isoformat(),
                published_at=v.published_at.isoformat() if v.published_at else None,
                checksum=v.checksum,
            )
            for v in versions
        ],
        "total": len(versions),
    }


@router.get("/agents/{agent_id}/versions/{version_id}")
async def get_version(agent_id: str, version_id: str):
    """Get version details with workflow."""
    version_control = get_version_control()
    
    version = version_control.get_version(version_id)
    
    if not version or version.agent_id != agent_id:
        raise HTTPException(status_code=404, detail="Version not found")
    
    return version.to_dict()


@router.post("/agents/{agent_id}/versions/{version_id}/publish")
async def publish_version(agent_id: str, version_id: str):
    """Publish a version."""
    version_control = get_version_control()
    
    try:
        version = version_control.publish_version(version_id)
        
        return {
            "version": VersionResponse(
                id=version.id,
                agent_id=version.agent_id,
                version_number=version.version_number,
                status=version.status.value,
                message=version.message,
                author_id=version.author_id,
                created_at=version.created_at.isoformat(),
                published_at=version.published_at.isoformat() if version.published_at else None,
                checksum=version.checksum,
            ),
            "message": f"Version {version.version_number} published",
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/agents/{agent_id}/revert/{target_version_id}")
async def revert_to_version(
    agent_id: str,
    target_version_id: str,
    message: Optional[str] = None,
):
    """Revert agent to a previous version."""
    version_control = get_version_control()
    
    try:
        version = version_control.revert_to_version(
            agent_id=agent_id,
            target_version_id=target_version_id,
            message=message,
            author_id="current_user",
        )
        
        return {
            "version": VersionResponse(
                id=version.id,
                agent_id=version.agent_id,
                version_number=version.version_number,
                status=version.status.value,
                message=version.message,
                author_id=version.author_id,
                created_at=version.created_at.isoformat(),
                published_at=version.published_at.isoformat() if version.published_at else None,
                checksum=version.checksum,
            ),
            "message": f"Reverted to version, new version {version.version_number} created",
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/agents/{agent_id}/compare")
async def compare_versions(
    agent_id: str,
    version_a: str,
    version_b: str,
):
    """Compare two versions."""
    version_control = get_version_control()
    
    try:
        diff = version_control.compare_versions(version_a, version_b)
        return diff
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== Node Types ====================

@router.get("/node-types")
async def list_node_types():
    """List available node types for workflow builder."""
    node_types = [
        {
            "type": NodeType.TRIGGER.value,
            "name": "Trigger",
            "description": "Start point for workflow execution",
            "category": "flow",
            "color": "#22c55e",
            "icon": "play",
            "inputs": 0,
            "outputs": 1,
        },
        {
            "type": NodeType.ACTION.value,
            "name": "Action",
            "description": "Perform an action or operation",
            "category": "flow",
            "color": "#3b82f6",
            "icon": "zap",
            "inputs": 1,
            "outputs": 1,
        },
        {
            "type": NodeType.CONDITION.value,
            "name": "Condition",
            "description": "Branch based on conditions",
            "category": "flow",
            "color": "#f59e0b",
            "icon": "git-branch",
            "inputs": 1,
            "outputs": 2,
        },
        {
            "type": NodeType.LOOP.value,
            "name": "Loop",
            "description": "Iterate over items",
            "category": "flow",
            "color": "#8b5cf6",
            "icon": "repeat",
            "inputs": 1,
            "outputs": 2,
        },
        {
            "type": NodeType.AI.value,
            "name": "AI",
            "description": "AI/ML processing node",
            "category": "ai",
            "color": "#ec4899",
            "icon": "brain",
            "inputs": 1,
            "outputs": 1,
        },
        {
            "type": NodeType.INTEGRATION.value,
            "name": "Integration",
            "description": "Connect to external services",
            "category": "integration",
            "color": "#06b6d4",
            "icon": "plug",
            "inputs": 1,
            "outputs": 1,
        },
        {
            "type": NodeType.HUMAN_REVIEW.value,
            "name": "Human Review",
            "description": "Wait for human input/approval",
            "category": "human",
            "color": "#14b8a6",
            "icon": "user-check",
            "inputs": 1,
            "outputs": 2,
        },
        {
            "type": NodeType.TRANSFORM.value,
            "name": "Transform",
            "description": "Transform or map data",
            "category": "data",
            "color": "#6366f1",
            "icon": "shuffle",
            "inputs": 1,
            "outputs": 1,
        },
        {
            "type": NodeType.NOTIFICATION.value,
            "name": "Notification",
            "description": "Send notifications",
            "category": "communication",
            "color": "#f43f5e",
            "icon": "bell",
            "inputs": 1,
            "outputs": 0,
        },
        {
            "type": NodeType.DELAY.value,
            "name": "Delay",
            "description": "Wait for specified duration",
            "category": "flow",
            "color": "#64748b",
            "icon": "clock",
            "inputs": 1,
            "outputs": 1,
        },
    ]
    
    return {
        "node_types": node_types,
        "categories": [
            {"id": "flow", "name": "Flow Control"},
            {"id": "ai", "name": "AI & ML"},
            {"id": "integration", "name": "Integrations"},
            {"id": "human", "name": "Human-in-Loop"},
            {"id": "data", "name": "Data Operations"},
            {"id": "communication", "name": "Communication"},
        ],
    }
