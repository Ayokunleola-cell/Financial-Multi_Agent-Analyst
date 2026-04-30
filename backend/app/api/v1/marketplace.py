"""
Marketplace API Endpoints
REST API for agent marketplace, installations, and reviews.
"""
from typing import Dict, Any, Optional, List
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
import structlog

from app.marketplace.agents import (
    get_marketplace,
    CategoryType,
    PricingModel,
    AgentPricing,
)

logger = structlog.get_logger()
router = APIRouter(prefix="/marketplace", tags=["Marketplace"])


# ============================================================
# Request/Response Models
# ============================================================

class PricingRequest(BaseModel):
    """Pricing configuration for agent submission."""
    model: str = "free"
    price: float = 0.0
    billing_period: str = "monthly"
    trial_days: int = 0
    usage_unit: str = "execution"
    usage_rate: float = 0.0


class SubmitAgentRequest(BaseModel):
    """Request to submit an agent to marketplace."""
    name: str = Field(..., min_length=2, max_length=100)
    description: str = Field(..., min_length=10, max_length=500)
    long_description: str = Field(..., min_length=50)
    category: str
    tags: List[str] = []
    workflow: Dict[str, Any] = {}
    config: Dict[str, Any] = {}
    pricing: PricingRequest = Field(default_factory=PricingRequest)
    icon: str = "🤖"
    color: str = "#6366f1"


class AddReviewRequest(BaseModel):
    """Request to add a review."""
    rating: int = Field(..., ge=1, le=5)
    title: str = Field(..., min_length=2, max_length=100)
    content: str = Field(..., min_length=10, max_length=2000)


class AgentListResponse(BaseModel):
    """Response for agent listing."""
    agents: List[Dict[str, Any]]
    total: int
    page: int
    page_size: int


# ============================================================
# Agent Listing Endpoints
# ============================================================

@router.get("/agents")
async def list_agents(
    category: Optional[str] = None,
    search: Optional[str] = None,
    featured: bool = False,
    verified: bool = False,
    free: bool = False,
    sort: str = Query("downloads", description="Sort by: downloads, rating, newest"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """List marketplace agents with filters."""
    marketplace = get_marketplace()
    
    # Parse category
    cat = None
    if category:
        try:
            cat = CategoryType(category)
        except ValueError:
            pass
    
    offset = (page - 1) * page_size
    
    agents, total = marketplace.list_agents(
        category=cat,
        search=search,
        featured_only=featured,
        verified_only=verified,
        free_only=free,
        sort_by=sort,
        limit=page_size,
        offset=offset,
    )
    
    return {
        "agents": [a.to_summary() for a in agents],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


@router.get("/agents/featured")
async def get_featured_agents(limit: int = Query(6, ge=1, le=20)):
    """Get featured marketplace agents."""
    marketplace = get_marketplace()
    agents = marketplace.get_featured_agents(limit)
    
    return {"agents": [a.to_summary() for a in agents]}


@router.get("/agents/popular")
async def get_popular_agents(limit: int = Query(10, ge=1, le=50)):
    """Get most popular agents."""
    marketplace = get_marketplace()
    agents = marketplace.get_popular_agents(limit)
    
    return {"agents": [a.to_summary() for a in agents]}


@router.get("/agents/new")
async def get_new_agents(limit: int = Query(10, ge=1, le=50)):
    """Get newest agents."""
    marketplace = get_marketplace()
    agents = marketplace.get_new_agents(limit)
    
    return {"agents": [a.to_summary() for a in agents]}


@router.get("/agents/{agent_id}")
async def get_agent(agent_id: str):
    """Get detailed agent information."""
    marketplace = get_marketplace()
    agent = marketplace.get_agent(agent_id)
    
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return agent.to_dict()


@router.get("/agents/{agent_id}/reviews")
async def get_agent_reviews(
    agent_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
):
    """Get reviews for an agent."""
    marketplace = get_marketplace()
    
    agent = marketplace.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    offset = (page - 1) * page_size
    reviews = marketplace.get_reviews(agent_id, page_size, offset)
    
    return {
        "reviews": [r.to_dict() for r in reviews],
        "total": agent.review_count,
        "page": page,
        "page_size": page_size,
    }


# ============================================================
# Categories Endpoint
# ============================================================

@router.get("/categories")
async def list_categories():
    """List all categories with agent counts."""
    marketplace = get_marketplace()
    categories = marketplace.get_categories()
    
    return {"categories": categories}


# ============================================================
# Submission Endpoints
# ============================================================

@router.post("/agents/submit")
async def submit_agent(
    request: SubmitAgentRequest,
    contributor_id: str = Query(..., description="Contributor ID"),
):
    """Submit an agent for marketplace listing."""
    marketplace = get_marketplace()
    
    try:
        category = CategoryType(request.category)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid category: {request.category}")
    
    try:
        pricing_model = PricingModel(request.pricing.model)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid pricing model: {request.pricing.model}")
    
    pricing = AgentPricing(
        model=pricing_model,
        price=request.pricing.price,
        billing_period=request.pricing.billing_period,
        trial_days=request.pricing.trial_days,
        usage_unit=request.pricing.usage_unit,
        usage_rate=request.pricing.usage_rate,
    )
    
    agent = marketplace.submit_agent(
        contributor_id=contributor_id,
        name=request.name,
        description=request.description,
        long_description=request.long_description,
        category=category,
        workflow=request.workflow,
        config=request.config,
        pricing=pricing,
        tags=request.tags,
        icon=request.icon,
        color=request.color,
    )
    
    return {
        "status": "submitted",
        "agent_id": agent.id,
        "message": "Your agent has been submitted for review",
    }


# ============================================================
# Installation Endpoints
# ============================================================

@router.post("/agents/{agent_id}/install")
async def install_agent(
    agent_id: str,
    tenant_id: str = Query(..., description="Tenant ID"),
    user_id: str = Query(..., description="User ID"),
):
    """Install an agent for a tenant."""
    marketplace = get_marketplace()
    
    installation = marketplace.install_agent(agent_id, tenant_id, user_id)
    
    if not installation:
        raise HTTPException(status_code=400, detail="Unable to install agent")
    
    return {
        "status": "installed",
        "installation": installation.to_dict(),
    }


@router.delete("/agents/{agent_id}/uninstall")
async def uninstall_agent(
    agent_id: str,
    tenant_id: str = Query(..., description="Tenant ID"),
):
    """Uninstall an agent for a tenant."""
    marketplace = get_marketplace()
    
    success = marketplace.uninstall_agent(agent_id, tenant_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Installation not found")
    
    return {"status": "uninstalled"}


@router.get("/installations")
async def list_installations(
    tenant_id: str = Query(..., description="Tenant ID"),
):
    """List agent installations for a tenant."""
    marketplace = get_marketplace()
    installations = marketplace.get_installations(tenant_id)
    
    # Get agent details for each installation
    result = []
    for inst in installations:
        agent = marketplace.get_agent(inst.agent_id)
        result.append({
            **inst.to_dict(),
            "agent_name": agent.name if agent else "Unknown",
            "agent_icon": agent.icon if agent else "🤖",
        })
    
    return {"installations": result}


# ============================================================
# Review Endpoints
# ============================================================

@router.post("/agents/{agent_id}/reviews")
async def add_review(
    agent_id: str,
    request: AddReviewRequest,
    user_id: str = Query(..., description="User ID"),
    user_name: str = Query(..., description="User display name"),
):
    """Add a review for an agent."""
    marketplace = get_marketplace()
    
    review = marketplace.add_review(
        agent_id=agent_id,
        user_id=user_id,
        user_name=user_name,
        rating=request.rating,
        title=request.title,
        content=request.content,
    )
    
    if not review:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return {
        "status": "created",
        "review": review.to_dict(),
    }


# ============================================================
# Admin Endpoints
# ============================================================

@router.post("/admin/agents/{agent_id}/approve")
async def approve_agent(
    agent_id: str,
    notes: str = "",
):
    """Approve an agent for marketplace listing."""
    marketplace = get_marketplace()
    
    success = marketplace.approve_agent(agent_id, notes)
    
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return {"status": "approved"}


@router.post("/admin/agents/{agent_id}/reject")
async def reject_agent(
    agent_id: str,
    reason: str = Query(..., description="Rejection reason"),
):
    """Reject an agent submission."""
    marketplace = get_marketplace()
    
    success = marketplace.reject_agent(agent_id, reason)
    
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return {"status": "rejected"}


# ============================================================
# Revenue Endpoints
# ============================================================

@router.get("/revenue/{agent_id}")
async def get_revenue_share(
    agent_id: str,
    period_days: int = Query(30, ge=1, le=365),
):
    """Get revenue share calculation for an agent."""
    marketplace = get_marketplace()
    
    end = datetime.utcnow()
    from datetime import timedelta
    start = end - timedelta(days=period_days)
    
    revenue = marketplace.calculate_revenue_share(agent_id, start, end)
    
    if "error" in revenue:
        raise HTTPException(status_code=404, detail=revenue["error"])
    
    return revenue
