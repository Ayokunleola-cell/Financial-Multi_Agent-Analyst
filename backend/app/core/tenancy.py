"""
Multi-Tenancy System
Complete tenant isolation and management for the enterprise platform.
"""
from typing import Dict, Any, Optional, List, TypeVar, Generic
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from contextvars import ContextVar
import structlog

logger = structlog.get_logger()

# Context variable for current tenant
_current_tenant: ContextVar[Optional[str]] = ContextVar('current_tenant', default=None)
_current_user: ContextVar[Optional[str]] = ContextVar('current_user', default=None)


class TenantStatus(str, Enum):
    """Tenant account status."""
    ACTIVE = "active"
    SUSPENDED = "suspended"
    TRIAL = "trial"
    EXPIRED = "expired"
    PENDING = "pending"


class TenantPlan(str, Enum):
    """Tenant subscription plans."""
    FREE = "free"
    TRIAL = "trial"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"
    CUSTOM = "custom"


@dataclass
class TenantLimits:
    """Tenant resource limits based on plan."""
    max_users: int = 5
    max_agents: int = 3
    max_integrations: int = 2
    max_documents_per_month: int = 100
    max_api_calls_per_day: int = 1000
    max_storage_gb: float = 1.0
    retention_days: int = 30
    
    # Feature flags
    sso_enabled: bool = False
    custom_roles_enabled: bool = False
    audit_logs_enabled: bool = False
    api_access_enabled: bool = False
    white_label_enabled: bool = False
    priority_support: bool = False


# Default limits by plan
PLAN_LIMITS: Dict[TenantPlan, TenantLimits] = {
    TenantPlan.FREE: TenantLimits(
        max_users=2,
        max_agents=1,
        max_integrations=1,
        max_documents_per_month=50,
        max_api_calls_per_day=100,
        max_storage_gb=0.5,
        retention_days=7,
    ),
    TenantPlan.STARTER: TenantLimits(
        max_users=5,
        max_agents=3,
        max_integrations=3,
        max_documents_per_month=500,
        max_api_calls_per_day=1000,
        max_storage_gb=5.0,
        retention_days=30,
        api_access_enabled=True,
    ),
    TenantPlan.PROFESSIONAL: TenantLimits(
        max_users=25,
        max_agents=10,
        max_integrations=10,
        max_documents_per_month=5000,
        max_api_calls_per_day=10000,
        max_storage_gb=50.0,
        retention_days=90,
        sso_enabled=True,
        custom_roles_enabled=True,
        audit_logs_enabled=True,
        api_access_enabled=True,
    ),
    TenantPlan.ENTERPRISE: TenantLimits(
        max_users=999999,  # Unlimited
        max_agents=999999,
        max_integrations=999999,
        max_documents_per_month=999999,
        max_api_calls_per_day=999999,
        max_storage_gb=999999.0,
        retention_days=365,
        sso_enabled=True,
        custom_roles_enabled=True,
        audit_logs_enabled=True,
        api_access_enabled=True,
        white_label_enabled=True,
        priority_support=True,
    ),
}


@dataclass
class TenantUsage:
    """Current tenant usage metrics."""
    user_count: int = 0
    agent_count: int = 0
    integration_count: int = 0
    documents_this_month: int = 0
    api_calls_today: int = 0
    storage_used_gb: float = 0.0
    last_updated: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Tenant:
    """Tenant organization."""
    id: str
    name: str
    slug: str  # URL-safe identifier
    plan: TenantPlan
    status: TenantStatus
    
    # Contact info
    primary_email: str
    billing_email: Optional[str] = None
    
    # Customization
    logo_url: Optional[str] = None
    primary_color: Optional[str] = None
    subdomain: Optional[str] = None
    custom_domain: Optional[str] = None
    
    # Settings
    timezone: str = "UTC"
    locale: str = "en-US"
    currency: str = "USD"
    
    # Limits (can be customized from plan defaults)
    limits: TenantLimits = field(default_factory=TenantLimits)
    usage: TenantUsage = field(default_factory=TenantUsage)
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    trial_ends_at: Optional[datetime] = None
    suspended_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "plan": self.plan.value,
            "status": self.status.value,
            "primary_email": self.primary_email,
            "logo_url": self.logo_url,
            "subdomain": self.subdomain,
            "custom_domain": self.custom_domain,
            "timezone": self.timezone,
            "locale": self.locale,
            "currency": self.currency,
            "limits": {
                "max_users": self.limits.max_users,
                "max_agents": self.limits.max_agents,
                "max_integrations": self.limits.max_integrations,
                "max_storage_gb": self.limits.max_storage_gb,
                "features": {
                    "sso": self.limits.sso_enabled,
                    "custom_roles": self.limits.custom_roles_enabled,
                    "audit_logs": self.limits.audit_logs_enabled,
                    "api_access": self.limits.api_access_enabled,
                },
            },
            "usage": {
                "users": self.usage.user_count,
                "agents": self.usage.agent_count,
                "integrations": self.usage.integration_count,
                "storage_gb": self.usage.storage_used_gb,
            },
            "created_at": self.created_at.isoformat(),
            "trial_ends_at": self.trial_ends_at.isoformat() if self.trial_ends_at else None,
        }
    
    def is_active(self) -> bool:
        """Check if tenant is active."""
        if self.status == TenantStatus.SUSPENDED:
            return False
        if self.status == TenantStatus.EXPIRED:
            return False
        if self.status == TenantStatus.TRIAL and self.trial_ends_at:
            if datetime.utcnow() > self.trial_ends_at:
                return False
        return True
    
    def check_limit(self, resource: str, current: Optional[int] = None) -> bool:
        """Check if a resource limit is reached."""
        if current is None:
            current = getattr(self.usage, f"{resource}_count", 0)
        
        limit = getattr(self.limits, f"max_{resource}s", 999999)
        return current < limit
    
    def has_feature(self, feature: str) -> bool:
        """Check if tenant has a feature enabled."""
        return getattr(self.limits, f"{feature}_enabled", False)


class TenantManager:
    """
    Tenant Manager for multi-tenancy.
    
    Provides:
    - Tenant CRUD operations
    - Context management
    - Limit enforcement
    - Usage tracking
    """
    
    def __init__(self):
        self._tenants: Dict[str, Tenant] = {}
        self._slug_to_id: Dict[str, str] = {}
        self._domain_to_id: Dict[str, str] = {}
        self.logger = structlog.get_logger()
    
    def create_tenant(
        self,
        tenant_id: str,
        name: str,
        slug: str,
        primary_email: str,
        plan: TenantPlan = TenantPlan.TRIAL,
        trial_days: int = 14,
    ) -> Tenant:
        """Create a new tenant."""
        # Check if slug is unique
        if slug in self._slug_to_id:
            raise ValueError(f"Tenant slug '{slug}' already exists")
        
        # Get plan limits
        limits = PLAN_LIMITS.get(plan, TenantLimits())
        
        tenant = Tenant(
            id=tenant_id,
            name=name,
            slug=slug,
            plan=plan,
            status=TenantStatus.TRIAL if plan == TenantPlan.TRIAL else TenantStatus.ACTIVE,
            primary_email=primary_email,
            limits=limits,
            trial_ends_at=datetime.utcnow() + timedelta(days=trial_days) if plan == TenantPlan.TRIAL else None,
        )
        
        self._tenants[tenant_id] = tenant
        self._slug_to_id[slug] = tenant_id
        
        self.logger.info(
            "tenant_created",
            tenant_id=tenant_id,
            name=name,
            plan=plan.value
        )
        
        return tenant
    
    def get_tenant(self, tenant_id: str) -> Optional[Tenant]:
        """Get tenant by ID."""
        return self._tenants.get(tenant_id)
    
    def get_tenant_by_slug(self, slug: str) -> Optional[Tenant]:
        """Get tenant by slug."""
        tenant_id = self._slug_to_id.get(slug)
        if tenant_id:
            return self._tenants.get(tenant_id)
        return None
    
    def get_tenant_by_domain(self, domain: str) -> Optional[Tenant]:
        """Get tenant by custom domain."""
        tenant_id = self._domain_to_id.get(domain)
        if tenant_id:
            return self._tenants.get(tenant_id)
        return None
    
    def update_tenant(
        self,
        tenant_id: str,
        **updates
    ) -> Optional[Tenant]:
        """Update tenant properties."""
        tenant = self._tenants.get(tenant_id)
        if not tenant:
            return None
        
        # Update allowed fields
        allowed_fields = [
            'name', 'billing_email', 'logo_url', 'primary_color',
            'subdomain', 'custom_domain', 'timezone', 'locale', 'currency'
        ]
        
        for field_name, value in updates.items():
            if field_name in allowed_fields:
                setattr(tenant, field_name, value)
        
        tenant.updated_at = datetime.utcnow()
        
        # Update domain mapping if changed
        if 'custom_domain' in updates:
            # Remove old domain mapping
            old_domains = [d for d, tid in self._domain_to_id.items() if tid == tenant_id]
            for d in old_domains:
                del self._domain_to_id[d]
            
            # Add new domain mapping
            if updates['custom_domain']:
                self._domain_to_id[updates['custom_domain']] = tenant_id
        
        self.logger.info("tenant_updated", tenant_id=tenant_id, updates=list(updates.keys()))
        
        return tenant
    
    def change_plan(
        self,
        tenant_id: str,
        new_plan: TenantPlan,
        custom_limits: Optional[TenantLimits] = None
    ) -> Optional[Tenant]:
        """Change tenant plan."""
        tenant = self._tenants.get(tenant_id)
        if not tenant:
            return None
        
        old_plan = tenant.plan
        tenant.plan = new_plan
        tenant.limits = custom_limits or PLAN_LIMITS.get(new_plan, TenantLimits())
        tenant.updated_at = datetime.utcnow()
        
        # Clear trial status if upgrading
        if old_plan == TenantPlan.TRIAL and new_plan != TenantPlan.TRIAL:
            tenant.status = TenantStatus.ACTIVE
            tenant.trial_ends_at = None
        
        self.logger.info(
            "tenant_plan_changed",
            tenant_id=tenant_id,
            old_plan=old_plan.value,
            new_plan=new_plan.value
        )
        
        return tenant
    
    def suspend_tenant(self, tenant_id: str, reason: Optional[str] = None) -> bool:
        """Suspend a tenant."""
        tenant = self._tenants.get(tenant_id)
        if not tenant:
            return False
        
        tenant.status = TenantStatus.SUSPENDED
        tenant.suspended_at = datetime.utcnow()
        tenant.updated_at = datetime.utcnow()
        tenant.metadata['suspension_reason'] = reason
        
        self.logger.warning(
            "tenant_suspended",
            tenant_id=tenant_id,
            reason=reason
        )
        
        return True
    
    def reactivate_tenant(self, tenant_id: str) -> bool:
        """Reactivate a suspended tenant."""
        tenant = self._tenants.get(tenant_id)
        if not tenant:
            return False
        
        tenant.status = TenantStatus.ACTIVE
        tenant.suspended_at = None
        tenant.updated_at = datetime.utcnow()
        tenant.metadata.pop('suspension_reason', None)
        
        self.logger.info("tenant_reactivated", tenant_id=tenant_id)
        
        return True
    
    def update_usage(
        self,
        tenant_id: str,
        **usage_updates
    ) -> Optional[TenantUsage]:
        """Update tenant usage metrics."""
        tenant = self._tenants.get(tenant_id)
        if not tenant:
            return None
        
        for metric, value in usage_updates.items():
            if hasattr(tenant.usage, metric):
                setattr(tenant.usage, metric, value)
        
        tenant.usage.last_updated = datetime.utcnow()
        
        return tenant.usage
    
    def increment_usage(
        self,
        tenant_id: str,
        metric: str,
        amount: int = 1
    ) -> bool:
        """Increment a usage metric."""
        tenant = self._tenants.get(tenant_id)
        if not tenant:
            return False
        
        current = getattr(tenant.usage, metric, 0)
        setattr(tenant.usage, metric, current + amount)
        tenant.usage.last_updated = datetime.utcnow()
        
        return True
    
    def check_limit(
        self,
        tenant_id: str,
        resource: str
    ) -> Dict[str, Any]:
        """Check if tenant is within limits."""
        tenant = self._tenants.get(tenant_id)
        if not tenant:
            return {"allowed": False, "reason": "Tenant not found"}
        
        if not tenant.is_active():
            return {"allowed": False, "reason": f"Tenant is {tenant.status.value}"}
        
        # Get current usage and limit
        usage_field = f"{resource}_count"
        limit_field = f"max_{resource}s"
        
        current = getattr(tenant.usage, usage_field, 0)
        limit = getattr(tenant.limits, limit_field, 0)
        
        if current >= limit:
            return {
                "allowed": False,
                "reason": f"Limit reached: {current}/{limit} {resource}s",
                "current": current,
                "limit": limit,
            }
        
        return {
            "allowed": True,
            "current": current,
            "limit": limit,
            "remaining": limit - current,
        }
    
    def list_tenants(
        self,
        status: Optional[TenantStatus] = None,
        plan: Optional[TenantPlan] = None
    ) -> List[Tenant]:
        """List tenants with optional filtering."""
        tenants = list(self._tenants.values())
        
        if status:
            tenants = [t for t in tenants if t.status == status]
        
        if plan:
            tenants = [t for t in tenants if t.plan == plan]
        
        return tenants
    
    def delete_tenant(self, tenant_id: str) -> bool:
        """Delete a tenant (soft delete recommended in production)."""
        tenant = self._tenants.get(tenant_id)
        if not tenant:
            return False
        
        # Remove from mappings
        if tenant.slug in self._slug_to_id:
            del self._slug_to_id[tenant.slug]
        
        if tenant.custom_domain and tenant.custom_domain in self._domain_to_id:
            del self._domain_to_id[tenant.custom_domain]
        
        del self._tenants[tenant_id]
        
        self.logger.warning("tenant_deleted", tenant_id=tenant_id)
        
        return True


# Context management functions
def set_tenant_context(tenant_id: str) -> None:
    """Set current tenant context."""
    _current_tenant.set(tenant_id)


def get_current_tenant() -> Optional[str]:
    """Get current tenant ID from context."""
    return _current_tenant.get()


def clear_tenant_context() -> None:
    """Clear current tenant context."""
    _current_tenant.set(None)


def set_user_context(user_id: str) -> None:
    """Set current user context."""
    _current_user.set(user_id)


def get_current_user() -> Optional[str]:
    """Get current user ID from context."""
    return _current_user.get()


def clear_user_context() -> None:
    """Clear current user context."""
    _current_user.set(None)


# Global tenant manager instance
_tenant_manager: Optional[TenantManager] = None


def get_tenant_manager() -> TenantManager:
    """Get the global tenant manager instance."""
    global _tenant_manager
    if _tenant_manager is None:
        _tenant_manager = TenantManager()
    return _tenant_manager


# FastAPI middleware for tenant context
class TenantMiddleware:
    """FastAPI middleware for tenant context extraction."""
    
    def __init__(self, app):
        self.app = app
        self.tenant_manager = get_tenant_manager()
        self.logger = structlog.get_logger()
    
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        # Extract tenant from various sources
        tenant_id = None
        
        # 1. Check headers
        headers = dict(scope.get("headers", []))
        tenant_header = headers.get(b"x-tenant-id", b"").decode()
        if tenant_header:
            tenant_id = tenant_header
        
        # 2. Check subdomain
        if not tenant_id:
            host = headers.get(b"host", b"").decode()
            if host:
                parts = host.split(".")
                if len(parts) >= 3:  # subdomain.domain.tld
                    subdomain = parts[0]
                    tenant = self.tenant_manager.get_tenant_by_slug(subdomain)
                    if tenant:
                        tenant_id = tenant.id
        
        # 3. Check custom domain
        if not tenant_id:
            host = headers.get(b"host", b"").decode()
            if host:
                tenant = self.tenant_manager.get_tenant_by_domain(host)
                if tenant:
                    tenant_id = tenant.id
        
        # Set context if tenant found
        if tenant_id:
            tenant = self.tenant_manager.get_tenant(tenant_id)
            if tenant and tenant.is_active():
                set_tenant_context(tenant_id)
            else:
                # Tenant not active - could return 403 here
                pass
        
        try:
            await self.app(scope, receive, send)
        finally:
            clear_tenant_context()
            clear_user_context()
