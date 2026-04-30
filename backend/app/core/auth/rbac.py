"""
Role-Based Access Control (RBAC) System
Enterprise-grade permissions management for the financial multi-agent platform.
"""
from enum import Enum
from typing import Dict, List, Set, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
import structlog

logger = structlog.get_logger()


class Permission(str, Enum):
    """System permissions."""
    
    # Agent permissions
    AGENT_VIEW = "agent:view"
    AGENT_EXECUTE = "agent:execute"
    AGENT_CONFIGURE = "agent:configure"
    AGENT_CREATE = "agent:create"
    AGENT_DELETE = "agent:delete"
    
    # Data permissions
    DATA_VIEW = "data:view"
    DATA_EXPORT = "data:export"
    DATA_DELETE = "data:delete"
    DATA_IMPORT = "data:import"
    
    # Document permissions
    DOC_VIEW = "doc:view"
    DOC_UPLOAD = "doc:upload"
    DOC_DELETE = "doc:delete"
    DOC_APPROVE = "doc:approve"
    
    # Report permissions
    REPORT_VIEW = "report:view"
    REPORT_CREATE = "report:create"
    REPORT_SCHEDULE = "report:schedule"
    REPORT_SHARE = "report:share"
    
    # Integration permissions
    INTEGRATION_VIEW = "integration:view"
    INTEGRATION_CONFIGURE = "integration:configure"
    INTEGRATION_DELETE = "integration:delete"
    
    # Audit permissions
    AUDIT_VIEW = "audit:view"
    AUDIT_EXPORT = "audit:export"
    
    # Admin permissions
    ADMIN_USERS = "admin:users"
    ADMIN_ROLES = "admin:roles"
    ADMIN_BILLING = "admin:billing"
    ADMIN_SETTINGS = "admin:settings"
    ADMIN_SECURITY = "admin:security"
    ADMIN_TENANT = "admin:tenant"


class Role(str, Enum):
    """System roles."""
    VIEWER = "viewer"      # View-only access
    USER = "user"          # Execute agents, view data
    ANALYST = "analyst"    # Create reports, analyze data
    MANAGER = "manager"    # Configure agents, manage team
    ADMIN = "admin"        # Full access except superadmin functions
    SUPERADMIN = "superadmin"  # Complete system access


# Default role-permission mappings
ROLE_PERMISSIONS: Dict[Role, List[Permission]] = {
    Role.VIEWER: [
        Permission.AGENT_VIEW,
        Permission.DATA_VIEW,
        Permission.DOC_VIEW,
        Permission.REPORT_VIEW,
        Permission.INTEGRATION_VIEW,
    ],
    Role.USER: [
        Permission.AGENT_VIEW,
        Permission.AGENT_EXECUTE,
        Permission.DATA_VIEW,
        Permission.DOC_VIEW,
        Permission.DOC_UPLOAD,
        Permission.REPORT_VIEW,
        Permission.REPORT_CREATE,
        Permission.INTEGRATION_VIEW,
    ],
    Role.ANALYST: [
        Permission.AGENT_VIEW,
        Permission.AGENT_EXECUTE,
        Permission.DATA_VIEW,
        Permission.DATA_EXPORT,
        Permission.DOC_VIEW,
        Permission.DOC_UPLOAD,
        Permission.DOC_APPROVE,
        Permission.REPORT_VIEW,
        Permission.REPORT_CREATE,
        Permission.REPORT_SCHEDULE,
        Permission.REPORT_SHARE,
        Permission.INTEGRATION_VIEW,
        Permission.AUDIT_VIEW,
    ],
    Role.MANAGER: [
        Permission.AGENT_VIEW,
        Permission.AGENT_EXECUTE,
        Permission.AGENT_CONFIGURE,
        Permission.AGENT_CREATE,
        Permission.DATA_VIEW,
        Permission.DATA_EXPORT,
        Permission.DATA_IMPORT,
        Permission.DOC_VIEW,
        Permission.DOC_UPLOAD,
        Permission.DOC_DELETE,
        Permission.DOC_APPROVE,
        Permission.REPORT_VIEW,
        Permission.REPORT_CREATE,
        Permission.REPORT_SCHEDULE,
        Permission.REPORT_SHARE,
        Permission.INTEGRATION_VIEW,
        Permission.INTEGRATION_CONFIGURE,
        Permission.AUDIT_VIEW,
        Permission.ADMIN_USERS,
    ],
    Role.ADMIN: [
        Permission.AGENT_VIEW,
        Permission.AGENT_EXECUTE,
        Permission.AGENT_CONFIGURE,
        Permission.AGENT_CREATE,
        Permission.AGENT_DELETE,
        Permission.DATA_VIEW,
        Permission.DATA_EXPORT,
        Permission.DATA_DELETE,
        Permission.DATA_IMPORT,
        Permission.DOC_VIEW,
        Permission.DOC_UPLOAD,
        Permission.DOC_DELETE,
        Permission.DOC_APPROVE,
        Permission.REPORT_VIEW,
        Permission.REPORT_CREATE,
        Permission.REPORT_SCHEDULE,
        Permission.REPORT_SHARE,
        Permission.INTEGRATION_VIEW,
        Permission.INTEGRATION_CONFIGURE,
        Permission.INTEGRATION_DELETE,
        Permission.AUDIT_VIEW,
        Permission.AUDIT_EXPORT,
        Permission.ADMIN_USERS,
        Permission.ADMIN_ROLES,
        Permission.ADMIN_BILLING,
        Permission.ADMIN_SETTINGS,
    ],
    Role.SUPERADMIN: list(Permission),  # All permissions
}


@dataclass
class RoleDefinition:
    """Custom role definition."""
    id: str
    name: str
    description: str
    permissions: Set[Permission]
    tenant_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    is_system: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "permissions": [p.value for p in self.permissions],
            "tenant_id": self.tenant_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "is_system": self.is_system,
        }


@dataclass
class UserRole:
    """User role assignment."""
    user_id: str
    role: Role
    tenant_id: Optional[str] = None
    custom_permissions: Set[Permission] = field(default_factory=set)
    denied_permissions: Set[Permission] = field(default_factory=set)
    assigned_at: datetime = field(default_factory=datetime.utcnow)
    assigned_by: Optional[str] = None
    expires_at: Optional[datetime] = None


class RBACManager:
    """
    Role-Based Access Control Manager.
    
    Provides:
    - Role management
    - Permission checking
    - Custom role creation
    - Role hierarchies
    """
    
    def __init__(self):
        self._user_roles: Dict[str, List[UserRole]] = {}
        self._custom_roles: Dict[str, RoleDefinition] = {}
        self._role_cache: Dict[str, Set[Permission]] = {}
        self.logger = structlog.get_logger()
    
    def assign_role(
        self,
        user_id: str,
        role: Role,
        tenant_id: Optional[str] = None,
        assigned_by: Optional[str] = None,
        expires_at: Optional[datetime] = None,
        custom_permissions: Optional[Set[Permission]] = None,
        denied_permissions: Optional[Set[Permission]] = None,
    ) -> UserRole:
        """Assign a role to a user."""
        user_role = UserRole(
            user_id=user_id,
            role=role,
            tenant_id=tenant_id,
            custom_permissions=custom_permissions or set(),
            denied_permissions=denied_permissions or set(),
            assigned_by=assigned_by,
            expires_at=expires_at,
        )
        
        if user_id not in self._user_roles:
            self._user_roles[user_id] = []
        
        # Remove existing role for same tenant
        self._user_roles[user_id] = [
            r for r in self._user_roles[user_id]
            if r.tenant_id != tenant_id
        ]
        
        self._user_roles[user_id].append(user_role)
        self._invalidate_cache(user_id)
        
        self.logger.info(
            "role_assigned",
            user_id=user_id,
            role=role.value,
            tenant_id=tenant_id,
            assigned_by=assigned_by
        )
        
        return user_role
    
    def revoke_role(
        self,
        user_id: str,
        role: Role,
        tenant_id: Optional[str] = None
    ) -> bool:
        """Revoke a role from a user."""
        if user_id not in self._user_roles:
            return False
        
        original_count = len(self._user_roles[user_id])
        self._user_roles[user_id] = [
            r for r in self._user_roles[user_id]
            if not (r.role == role and r.tenant_id == tenant_id)
        ]
        
        removed = len(self._user_roles[user_id]) < original_count
        
        if removed:
            self._invalidate_cache(user_id)
            self.logger.info(
                "role_revoked",
                user_id=user_id,
                role=role.value,
                tenant_id=tenant_id
            )
        
        return removed
    
    def get_user_roles(
        self,
        user_id: str,
        tenant_id: Optional[str] = None
    ) -> List[UserRole]:
        """Get roles for a user."""
        roles = self._user_roles.get(user_id, [])
        
        if tenant_id:
            roles = [r for r in roles if r.tenant_id == tenant_id]
        
        # Filter expired roles
        now = datetime.utcnow()
        roles = [r for r in roles if not r.expires_at or r.expires_at > now]
        
        return roles
    
    def get_user_permissions(
        self,
        user_id: str,
        tenant_id: Optional[str] = None
    ) -> Set[Permission]:
        """Get all permissions for a user."""
        cache_key = f"{user_id}:{tenant_id}"
        
        if cache_key in self._role_cache:
            return self._role_cache[cache_key]
        
        permissions = set()
        denied = set()
        
        for user_role in self.get_user_roles(user_id, tenant_id):
            # Add base role permissions
            role_perms = ROLE_PERMISSIONS.get(user_role.role, [])
            permissions.update(role_perms)
            
            # Add custom permissions
            permissions.update(user_role.custom_permissions)
            
            # Track denied permissions
            denied.update(user_role.denied_permissions)
        
        # Remove denied permissions
        permissions -= denied
        
        self._role_cache[cache_key] = permissions
        return permissions
    
    def has_permission(
        self,
        user_id: str,
        permission: Permission,
        tenant_id: Optional[str] = None
    ) -> bool:
        """Check if user has a specific permission."""
        permissions = self.get_user_permissions(user_id, tenant_id)
        return permission in permissions
    
    def has_any_permission(
        self,
        user_id: str,
        permissions: List[Permission],
        tenant_id: Optional[str] = None
    ) -> bool:
        """Check if user has any of the specified permissions."""
        user_perms = self.get_user_permissions(user_id, tenant_id)
        return bool(user_perms & set(permissions))
    
    def has_all_permissions(
        self,
        user_id: str,
        permissions: List[Permission],
        tenant_id: Optional[str] = None
    ) -> bool:
        """Check if user has all specified permissions."""
        user_perms = self.get_user_permissions(user_id, tenant_id)
        return set(permissions).issubset(user_perms)
    
    def create_custom_role(
        self,
        role_id: str,
        name: str,
        description: str,
        permissions: Set[Permission],
        tenant_id: Optional[str] = None
    ) -> RoleDefinition:
        """Create a custom role."""
        role_def = RoleDefinition(
            id=role_id,
            name=name,
            description=description,
            permissions=permissions,
            tenant_id=tenant_id,
        )
        
        self._custom_roles[role_id] = role_def
        
        self.logger.info(
            "custom_role_created",
            role_id=role_id,
            name=name,
            tenant_id=tenant_id,
            permission_count=len(permissions)
        )
        
        return role_def
    
    def delete_custom_role(self, role_id: str) -> bool:
        """Delete a custom role."""
        if role_id in self._custom_roles:
            del self._custom_roles[role_id]
            return True
        return False
    
    def get_custom_role(self, role_id: str) -> Optional[RoleDefinition]:
        """Get a custom role by ID."""
        return self._custom_roles.get(role_id)
    
    def list_custom_roles(
        self,
        tenant_id: Optional[str] = None
    ) -> List[RoleDefinition]:
        """List custom roles, optionally filtered by tenant."""
        roles = list(self._custom_roles.values())
        
        if tenant_id:
            roles = [r for r in roles if r.tenant_id == tenant_id]
        
        return roles
    
    def get_role_hierarchy(self) -> Dict[Role, int]:
        """Get role hierarchy levels (higher = more permissions)."""
        return {
            Role.VIEWER: 0,
            Role.USER: 1,
            Role.ANALYST: 2,
            Role.MANAGER: 3,
            Role.ADMIN: 4,
            Role.SUPERADMIN: 5,
        }
    
    def can_assign_role(
        self,
        assigner_id: str,
        target_role: Role,
        tenant_id: Optional[str] = None
    ) -> bool:
        """Check if user can assign a specific role."""
        if not self.has_permission(assigner_id, Permission.ADMIN_ROLES, tenant_id):
            return False
        
        # Get assigner's highest role
        assigner_roles = self.get_user_roles(assigner_id, tenant_id)
        hierarchy = self.get_role_hierarchy()
        
        max_assigner_level = 0
        for role in assigner_roles:
            level = hierarchy.get(role.role, 0)
            max_assigner_level = max(max_assigner_level, level)
        
        target_level = hierarchy.get(target_role, 0)
        
        # Can only assign roles at or below your level
        return max_assigner_level >= target_level
    
    def _invalidate_cache(self, user_id: str):
        """Invalidate permission cache for a user."""
        keys_to_remove = [k for k in self._role_cache if k.startswith(f"{user_id}:")]
        for key in keys_to_remove:
            del self._role_cache[key]


# Global RBAC manager instance
_rbac_manager: Optional[RBACManager] = None


def get_rbac_manager() -> RBACManager:
    """Get the global RBAC manager instance."""
    global _rbac_manager
    if _rbac_manager is None:
        _rbac_manager = RBACManager()
    return _rbac_manager


# Permission decorator for FastAPI endpoints
def require_permission(*permissions: Permission):
    """Decorator to require permissions for an endpoint."""
    from functools import wraps
    
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            from fastapi import HTTPException, Request
            
            # Get request from kwargs or args
            request = kwargs.get('request')
            if not request:
                for arg in args:
                    if isinstance(arg, Request):
                        request = arg
                        break
            
            if not request:
                raise HTTPException(status_code=500, detail="Request not found")
            
            # Get user from request state
            user_id = getattr(request.state, 'user_id', None)
            tenant_id = getattr(request.state, 'tenant_id', None)
            
            if not user_id:
                raise HTTPException(status_code=401, detail="Not authenticated")
            
            # Check permissions
            rbac = get_rbac_manager()
            if not rbac.has_all_permissions(user_id, list(permissions), tenant_id):
                raise HTTPException(
                    status_code=403,
                    detail=f"Missing required permissions: {[p.value for p in permissions]}"
                )
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator


def require_any_permission(*permissions: Permission):
    """Decorator to require any of the specified permissions."""
    from functools import wraps
    
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            from fastapi import HTTPException, Request
            
            request = kwargs.get('request')
            if not request:
                for arg in args:
                    if isinstance(arg, Request):
                        request = arg
                        break
            
            if not request:
                raise HTTPException(status_code=500, detail="Request not found")
            
            user_id = getattr(request.state, 'user_id', None)
            tenant_id = getattr(request.state, 'tenant_id', None)
            
            if not user_id:
                raise HTTPException(status_code=401, detail="Not authenticated")
            
            rbac = get_rbac_manager()
            if not rbac.has_any_permission(user_id, list(permissions), tenant_id):
                raise HTTPException(
                    status_code=403,
                    detail=f"Requires one of: {[p.value for p in permissions]}"
                )
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator


def require_role(*roles: Role):
    """Decorator to require specific roles."""
    from functools import wraps
    
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            from fastapi import HTTPException, Request
            
            request = kwargs.get('request')
            if not request:
                for arg in args:
                    if isinstance(arg, Request):
                        request = arg
                        break
            
            if not request:
                raise HTTPException(status_code=500, detail="Request not found")
            
            user_id = getattr(request.state, 'user_id', None)
            tenant_id = getattr(request.state, 'tenant_id', None)
            
            if not user_id:
                raise HTTPException(status_code=401, detail="Not authenticated")
            
            rbac = get_rbac_manager()
            user_roles = rbac.get_user_roles(user_id, tenant_id)
            user_role_set = {r.role for r in user_roles}
            
            if not (user_role_set & set(roles)):
                raise HTTPException(
                    status_code=403,
                    detail=f"Requires one of roles: {[r.value for r in roles]}"
                )
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator
