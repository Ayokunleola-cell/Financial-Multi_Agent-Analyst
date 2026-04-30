"""
Enterprise API Endpoints
Admin, tenant, and security management endpoints for Stage 6.
"""
from fastapi import APIRouter, HTTPException, Depends, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import structlog

from app.core.auth.rbac import (
    Permission, Role, RBACManager, get_rbac_manager,
    require_permission, require_role
)
from app.core.auth.sso import (
    OAuthProvider, SSOManager, get_sso_manager
)
from app.core.tenancy import (
    TenantStatus, TenantPlan, TenantManager, Tenant,
    get_tenant_manager, get_current_tenant, set_tenant_context
)
from app.core.audit import (
    AuditAction, AuditSeverity, AuditCategory, AuditLogger,
    get_audit_logger
)
from app.core.enterprise_security import (
    get_rate_limiter, get_session_manager,
    RateLimitRule, RateLimitWindow, DEFAULT_RATE_LIMITS
)

router = APIRouter(prefix="/enterprise", tags=["Enterprise"])
logger = structlog.get_logger()


# ==================== Request/Response Models ====================

class CreateTenantRequest(BaseModel):
    """Request to create a new tenant."""
    name: str = Field(..., min_length=2, max_length=100)
    slug: str = Field(..., min_length=2, max_length=50, pattern=r"^[a-z0-9-]+$")
    primary_email: str
    plan: str = "trial"
    trial_days: int = Field(default=14, ge=1, le=90)


class UpdateTenantRequest(BaseModel):
    """Request to update tenant."""
    name: Optional[str] = None
    billing_email: Optional[str] = None
    logo_url: Optional[str] = None
    timezone: Optional[str] = None
    locale: Optional[str] = None


class ChangePlanRequest(BaseModel):
    """Request to change tenant plan."""
    plan: str


class TenantResponse(BaseModel):
    """Tenant response."""
    id: str
    name: str
    slug: str
    plan: str
    status: str
    primary_email: str
    created_at: str
    limits: Dict[str, Any]
    usage: Dict[str, Any]


class AssignRoleRequest(BaseModel):
    """Request to assign role to user."""
    user_id: str
    role: str
    custom_permissions: Optional[List[str]] = None
    denied_permissions: Optional[List[str]] = None
    expires_at: Optional[str] = None


class CreateRoleRequest(BaseModel):
    """Request to create custom role."""
    name: str
    description: str
    permissions: List[str]


class AuditQueryRequest(BaseModel):
    """Request to query audit logs."""
    action: Optional[str] = None
    category: Optional[str] = None
    actor_id: Optional[str] = None
    entity_type: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    limit: int = Field(default=50, le=500)
    offset: int = Field(default=0, ge=0)


class OAuthLoginRequest(BaseModel):
    """Request to initiate OAuth login."""
    provider: str
    redirect_uri: str


class OAuthCallbackRequest(BaseModel):
    """OAuth callback request."""
    code: str
    state: str
    provider: str


# ==================== Tenant Management ====================

@router.post("/tenants", response_model=TenantResponse)
async def create_tenant(request: CreateTenantRequest):
    """Create a new tenant organization."""
    manager = get_tenant_manager()
    
    try:
        plan = TenantPlan(request.plan)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid plan: {request.plan}")
    
    try:
        import uuid
        tenant = manager.create_tenant(
            tenant_id=str(uuid.uuid4()),
            name=request.name,
            slug=request.slug,
            primary_email=request.primary_email,
            plan=plan,
            trial_days=request.trial_days,
        )
        
        # Log the event
        audit = get_audit_logger()
        await audit.log(
            action=AuditAction.TENANT_CREATE,
            entity_type="tenant",
            entity_id=tenant.id,
            entity_name=tenant.name,
            new_value={"name": tenant.name, "plan": tenant.plan.value},
        )
        
        return TenantResponse(**tenant.to_dict())
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/tenants/{tenant_id}", response_model=TenantResponse)
async def get_tenant(tenant_id: str):
    """Get tenant by ID."""
    manager = get_tenant_manager()
    tenant = manager.get_tenant(tenant_id)
    
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    return TenantResponse(**tenant.to_dict())


@router.put("/tenants/{tenant_id}", response_model=TenantResponse)
async def update_tenant(tenant_id: str, request: UpdateTenantRequest):
    """Update tenant details."""
    manager = get_tenant_manager()
    
    updates = {k: v for k, v in request.dict().items() if v is not None}
    
    if not updates:
        raise HTTPException(status_code=400, detail="No updates provided")
    
    tenant = manager.update_tenant(tenant_id, **updates)
    
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Log the event
    audit = get_audit_logger()
    await audit.log(
        action=AuditAction.TENANT_UPDATE,
        entity_type="tenant",
        entity_id=tenant_id,
        new_value=updates,
        tenant_id=tenant_id,
    )
    
    return TenantResponse(**tenant.to_dict())


@router.post("/tenants/{tenant_id}/change-plan", response_model=TenantResponse)
async def change_tenant_plan(tenant_id: str, request: ChangePlanRequest):
    """Change tenant subscription plan."""
    manager = get_tenant_manager()
    
    try:
        new_plan = TenantPlan(request.plan)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid plan: {request.plan}")
    
    tenant = manager.get_tenant(tenant_id)
    old_plan = tenant.plan if tenant else None
    
    tenant = manager.change_plan(tenant_id, new_plan)
    
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Log the event
    audit = get_audit_logger()
    await audit.log(
        action=AuditAction.TENANT_UPDATE,
        entity_type="tenant",
        entity_id=tenant_id,
        old_value={"plan": old_plan.value if old_plan else None},
        new_value={"plan": new_plan.value},
        tenant_id=tenant_id,
    )
    
    return TenantResponse(**tenant.to_dict())


@router.post("/tenants/{tenant_id}/suspend")
async def suspend_tenant(tenant_id: str, reason: Optional[str] = None):
    """Suspend a tenant."""
    manager = get_tenant_manager()
    
    success = manager.suspend_tenant(tenant_id, reason)
    
    if not success:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Log the event
    audit = get_audit_logger()
    await audit.log(
        action=AuditAction.TENANT_SUSPEND,
        entity_type="tenant",
        entity_id=tenant_id,
        message=reason or "Tenant suspended",
        severity=AuditSeverity.WARNING,
    )
    
    return {"status": "suspended", "tenant_id": tenant_id}


@router.post("/tenants/{tenant_id}/reactivate")
async def reactivate_tenant(tenant_id: str):
    """Reactivate a suspended tenant."""
    manager = get_tenant_manager()
    
    success = manager.reactivate_tenant(tenant_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    return {"status": "active", "tenant_id": tenant_id}


@router.get("/tenants/{tenant_id}/usage")
async def get_tenant_usage(tenant_id: str):
    """Get tenant usage metrics."""
    manager = get_tenant_manager()
    tenant = manager.get_tenant(tenant_id)
    
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    return {
        "tenant_id": tenant_id,
        "usage": {
            "users": tenant.usage.user_count,
            "agents": tenant.usage.agent_count,
            "integrations": tenant.usage.integration_count,
            "documents_this_month": tenant.usage.documents_this_month,
            "api_calls_today": tenant.usage.api_calls_today,
            "storage_gb": tenant.usage.storage_used_gb,
        },
        "limits": {
            "max_users": tenant.limits.max_users,
            "max_agents": tenant.limits.max_agents,
            "max_integrations": tenant.limits.max_integrations,
            "max_documents_per_month": tenant.limits.max_documents_per_month,
            "max_api_calls_per_day": tenant.limits.max_api_calls_per_day,
            "max_storage_gb": tenant.limits.max_storage_gb,
        },
        "last_updated": tenant.usage.last_updated.isoformat(),
    }


@router.get("/tenants")
async def list_tenants(
    status: Optional[str] = None,
    plan: Optional[str] = None,
):
    """List all tenants."""
    manager = get_tenant_manager()
    
    status_filter = TenantStatus(status) if status else None
    plan_filter = TenantPlan(plan) if plan else None
    
    tenants = manager.list_tenants(status=status_filter, plan=plan_filter)
    
    return {
        "tenants": [TenantResponse(**t.to_dict()) for t in tenants],
        "total": len(tenants),
    }


# ==================== Role Management ====================

@router.post("/roles/assign")
async def assign_role(request: AssignRoleRequest):
    """Assign a role to a user."""
    rbac = get_rbac_manager()
    tenant_id = get_current_tenant()
    
    try:
        role = Role(request.role)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid role: {request.role}")
    
    custom_perms = set()
    denied_perms = set()
    
    if request.custom_permissions:
        for p in request.custom_permissions:
            try:
                custom_perms.add(Permission(p))
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid permission: {p}")
    
    if request.denied_permissions:
        for p in request.denied_permissions:
            try:
                denied_perms.add(Permission(p))
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid permission: {p}")
    
    expires_at = None
    if request.expires_at:
        expires_at = datetime.fromisoformat(request.expires_at)
    
    user_role = rbac.assign_role(
        user_id=request.user_id,
        role=role,
        tenant_id=tenant_id,
        custom_permissions=custom_perms,
        denied_permissions=denied_perms,
        expires_at=expires_at,
    )
    
    # Log the event
    audit = get_audit_logger()
    await audit.log(
        action=AuditAction.USER_ROLE_CHANGE,
        entity_type="user",
        entity_id=request.user_id,
        new_value={"role": role.value},
        tenant_id=tenant_id,
    )
    
    return {
        "user_id": user_role.user_id,
        "role": user_role.role.value,
        "tenant_id": user_role.tenant_id,
        "assigned_at": user_role.assigned_at.isoformat(),
    }


@router.delete("/roles/{user_id}/{role}")
async def revoke_role(user_id: str, role: str):
    """Revoke a role from a user."""
    rbac = get_rbac_manager()
    tenant_id = get_current_tenant()
    
    try:
        role_enum = Role(role)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid role: {role}")
    
    success = rbac.revoke_role(user_id, role_enum, tenant_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Role assignment not found")
    
    return {"status": "revoked", "user_id": user_id, "role": role}


@router.get("/users/{user_id}/roles")
async def get_user_roles(user_id: str):
    """Get roles for a user."""
    rbac = get_rbac_manager()
    tenant_id = get_current_tenant()
    
    roles = rbac.get_user_roles(user_id, tenant_id)
    
    return {
        "user_id": user_id,
        "roles": [
            {
                "role": r.role.value,
                "tenant_id": r.tenant_id,
                "assigned_at": r.assigned_at.isoformat(),
                "expires_at": r.expires_at.isoformat() if r.expires_at else None,
            }
            for r in roles
        ],
    }


@router.get("/users/{user_id}/permissions")
async def get_user_permissions(user_id: str):
    """Get all permissions for a user."""
    rbac = get_rbac_manager()
    tenant_id = get_current_tenant()
    
    permissions = rbac.get_user_permissions(user_id, tenant_id)
    
    return {
        "user_id": user_id,
        "permissions": [p.value for p in permissions],
    }


@router.post("/roles/custom")
async def create_custom_role(request: CreateRoleRequest):
    """Create a custom role."""
    rbac = get_rbac_manager()
    tenant_id = get_current_tenant()
    
    permissions = set()
    for p in request.permissions:
        try:
            permissions.add(Permission(p))
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid permission: {p}")
    
    import uuid
    role_def = rbac.create_custom_role(
        role_id=str(uuid.uuid4()),
        name=request.name,
        description=request.description,
        permissions=permissions,
        tenant_id=tenant_id,
    )
    
    # Log the event
    audit = get_audit_logger()
    await audit.log(
        action=AuditAction.ROLE_CREATE,
        entity_type="role",
        entity_id=role_def.id,
        entity_name=role_def.name,
        tenant_id=tenant_id,
    )
    
    return role_def.to_dict()


@router.get("/roles")
async def list_roles():
    """List available roles."""
    rbac = get_rbac_manager()
    tenant_id = get_current_tenant()
    
    # Built-in roles
    builtin_roles = [
        {
            "id": role.value,
            "name": role.value.replace("_", " ").title(),
            "is_system": True,
            "permissions": [p.value for p in perms],
        }
        for role, perms in {
            Role.VIEWER: rbac.get_user_permissions("_viewer_", None) or [],
            Role.USER: [],
            Role.ANALYST: [],
            Role.MANAGER: [],
            Role.ADMIN: [],
        }.items()
    ]
    
    # Custom roles
    custom_roles = [r.to_dict() for r in rbac.list_custom_roles(tenant_id)]
    
    return {
        "builtin_roles": [{"id": r.value, "name": r.value.title()} for r in Role],
        "custom_roles": custom_roles,
    }


@router.get("/permissions")
async def list_permissions():
    """List all available permissions."""
    permissions_by_category = {}
    
    for perm in Permission:
        category = perm.value.split(":")[0]
        if category not in permissions_by_category:
            permissions_by_category[category] = []
        permissions_by_category[category].append({
            "id": perm.value,
            "name": perm.value.replace(":", " ").replace("_", " ").title(),
        })
    
    return {"permissions": permissions_by_category}


# ==================== OAuth/SSO ====================

@router.post("/auth/oauth/initiate")
async def initiate_oauth_login(request: OAuthLoginRequest):
    """Initiate OAuth login flow."""
    sso = get_sso_manager()
    
    try:
        provider = OAuthProvider(request.provider)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid provider: {request.provider}")
    
    tenant_id = get_current_tenant()
    
    try:
        auth_url = await sso.initiate_oauth_login(
            provider=provider,
            redirect_uri=request.redirect_uri,
            tenant_id=tenant_id,
        )
        
        return {"auth_url": auth_url}
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/auth/oauth/callback")
async def oauth_callback(request: OAuthCallbackRequest):
    """Handle OAuth callback."""
    sso = get_sso_manager()
    
    try:
        provider = OAuthProvider(request.provider)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid provider: {request.provider}")
    
    tenant_id = get_current_tenant()
    
    try:
        user = await sso.complete_oauth_login(
            provider=provider,
            code=request.code,
            state=request.state,
            tenant_id=tenant_id,
        )
        
        # Log the event
        audit = get_audit_logger()
        await audit.log_auth_event(
            action=AuditAction.SSO_LOGIN,
            user_email=user.email,
            details={"provider": provider.value},
            tenant_id=tenant_id,
        )
        
        return {
            "user": {
                "id": user.id,
                "email": user.email,
                "name": user.name,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "provider": user.provider,
            }
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/auth/providers")
async def list_auth_providers():
    """List available authentication providers."""
    sso = get_sso_manager()
    tenant_id = get_current_tenant()
    
    providers = sso.list_enabled_providers(tenant_id)
    
    return {
        "sso_providers": providers.get("sso", []),
        "oauth_providers": providers.get("oauth", []),
    }


# ==================== Audit Logs ====================

@router.post("/audit/query")
async def query_audit_logs(request: AuditQueryRequest):
    """Query audit logs."""
    audit = get_audit_logger()
    tenant_id = get_current_tenant()
    
    # Parse action filter
    action = None
    if request.action:
        try:
            action = AuditAction(request.action)
        except ValueError:
            pass
    
    # Parse category filter
    category = None
    if request.category:
        try:
            category = AuditCategory(request.category)
        except ValueError:
            pass
    
    # Parse date filters
    start_date = None
    end_date = None
    if request.start_date:
        start_date = datetime.fromisoformat(request.start_date)
    if request.end_date:
        end_date = datetime.fromisoformat(request.end_date)
    
    entries = audit.query(
        tenant_id=tenant_id,
        action=action,
        category=category,
        actor_id=request.actor_id,
        entity_type=request.entity_type,
        start_date=start_date,
        end_date=end_date,
        limit=request.limit,
        offset=request.offset,
    )
    
    total = audit.count(
        tenant_id=tenant_id,
        action=action,
        category=category,
        actor_id=request.actor_id,
        entity_type=request.entity_type,
        start_date=start_date,
        end_date=end_date,
    )
    
    return {
        "entries": [e.to_dict() for e in entries],
        "total": total,
        "limit": request.limit,
        "offset": request.offset,
    }


@router.get("/audit/actions")
async def list_audit_actions():
    """List available audit actions."""
    actions_by_category = {}
    
    for action in AuditAction:
        category = action.value.split(".")[0]
        if category not in actions_by_category:
            actions_by_category[category] = []
        actions_by_category[category].append(action.value)
    
    return {"actions": actions_by_category}


@router.post("/audit/export")
async def export_audit_logs(
    start_date: str,
    end_date: str,
    format: str = "json",
):
    """Export audit logs for compliance."""
    audit = get_audit_logger()
    tenant_id = get_current_tenant()
    
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant context required")
    
    export_data = await audit.export_for_compliance(
        tenant_id=tenant_id,
        start_date=datetime.fromisoformat(start_date),
        end_date=datetime.fromisoformat(end_date),
        format=format,
    )
    
    return export_data


@router.post("/audit/verify-integrity")
async def verify_audit_integrity():
    """Verify audit log chain integrity."""
    audit = get_audit_logger()
    tenant_id = get_current_tenant()
    
    result = audit.verify_chain_integrity(tenant_id=tenant_id)
    
    return result


# ==================== Rate Limiting ====================

@router.get("/rate-limits")
async def get_rate_limits():
    """Get current rate limit configuration."""
    return {
        "rules": {
            name: {
                "limit": rule.limit,
                "window": rule.window.value,
            }
            for name, rule in DEFAULT_RATE_LIMITS.items()
        }
    }


@router.delete("/rate-limits/{key}")
async def reset_rate_limit(key: str, rule: Optional[str] = None):
    """Reset rate limit for a key."""
    limiter = get_rate_limiter()
    limiter.reset(key, rule)
    
    return {"status": "reset", "key": key, "rule": rule}


# ==================== Sessions ====================

@router.get("/sessions/{user_id}")
async def get_user_sessions(user_id: str):
    """Get active sessions for a user."""
    session_manager = get_session_manager()
    
    sessions = session_manager.get_user_sessions(user_id)
    
    return {
        "user_id": user_id,
        "sessions": [
            {
                "id": s.id,
                "created_at": s.created_at.isoformat(),
                "expires_at": s.expires_at.isoformat(),
                "ip_address": s.ip_address,
                "user_agent": s.user_agent,
                "last_activity": s.last_activity.isoformat(),
            }
            for s in sessions
        ],
        "count": len(sessions),
    }


@router.delete("/sessions/{user_id}")
async def revoke_user_sessions(user_id: str):
    """Revoke all sessions for a user."""
    session_manager = get_session_manager()
    
    count = session_manager.destroy_user_sessions(user_id)
    
    # Log the event
    audit = get_audit_logger()
    await audit.log(
        action=AuditAction.LOGOUT,
        entity_type="user",
        entity_id=user_id,
        message=f"Revoked {count} sessions",
    )
    
    return {"status": "revoked", "user_id": user_id, "sessions_revoked": count}


@router.delete("/sessions/{user_id}/{session_id}")
async def revoke_session(user_id: str, session_id: str):
    """Revoke a specific session."""
    session_manager = get_session_manager()
    
    success = session_manager.destroy_session(session_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {"status": "revoked", "session_id": session_id}


# ==================== System Health ====================

@router.get("/health")
async def enterprise_health():
    """Get enterprise system health."""
    return {
        "status": "healthy",
        "components": {
            "rbac": "operational",
            "tenancy": "operational",
            "audit": "operational",
            "sso": "operational",
            "rate_limiting": "operational",
            "sessions": "operational",
        },
        "timestamp": datetime.utcnow().isoformat(),
    }
