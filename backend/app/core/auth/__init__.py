"""
Authentication and Authorization Package
Enterprise-grade auth for the financial multi-agent platform.
"""
from app.core.auth.rbac import (
    Permission,
    Role,
    ROLE_PERMISSIONS,
    RoleDefinition,
    UserRole,
    RBACManager,
    get_rbac_manager,
    require_permission,
    require_any_permission,
    require_role,
)

from app.core.auth.sso import (
    SSOProvider,
    OAuthProvider,
    SSOConfiguration,
    OAuthConfiguration,
    SSOUser,
    AuthState,
    GoogleOAuthHandler,
    MicrosoftOAuthHandler,
    SSOManager,
    get_sso_manager,
    configure_default_oauth_providers,
)

__all__ = [
    # RBAC
    "Permission",
    "Role",
    "ROLE_PERMISSIONS",
    "RoleDefinition",
    "UserRole",
    "RBACManager",
    "get_rbac_manager",
    "require_permission",
    "require_any_permission",
    "require_role",
    # SSO
    "SSOProvider",
    "OAuthProvider",
    "SSOConfiguration",
    "OAuthConfiguration",
    "SSOUser",
    "AuthState",
    "GoogleOAuthHandler",
    "MicrosoftOAuthHandler",
    "SSOManager",
    "get_sso_manager",
    "configure_default_oauth_providers",
]
