"""
SSO and OAuth Authentication Providers
Enterprise SSO integration with SAML 2.0 and OAuth 2.0.
"""
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from abc import ABC, abstractmethod
import secrets
import hashlib
import base64
import structlog
from urllib.parse import urlencode, parse_qs, urlparse

logger = structlog.get_logger()


class SSOProvider(str, Enum):
    """Supported SSO providers."""
    GOOGLE = "google"
    MICROSOFT = "microsoft"
    OKTA = "okta"
    AZURE_AD = "azure_ad"
    ONELOGIN = "onelogin"
    SALESFORCE = "salesforce"
    CUSTOM_SAML = "custom_saml"


class OAuthProvider(str, Enum):
    """OAuth 2.0 providers."""
    GOOGLE = "google"
    MICROSOFT = "microsoft"
    GITHUB = "github"
    LINKEDIN = "linkedin"


@dataclass
class SSOConfiguration:
    """SSO provider configuration."""
    provider: SSOProvider
    tenant_id: str
    entity_id: str
    sso_url: str
    slo_url: Optional[str] = None
    certificate: Optional[str] = None
    private_key: Optional[str] = None
    attribute_mapping: Dict[str, str] = field(default_factory=dict)
    enabled: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "provider": self.provider.value,
            "tenant_id": self.tenant_id,
            "entity_id": self.entity_id,
            "sso_url": self.sso_url,
            "slo_url": self.slo_url,
            "attribute_mapping": self.attribute_mapping,
            "enabled": self.enabled,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class OAuthConfiguration:
    """OAuth 2.0 provider configuration."""
    provider: OAuthProvider
    tenant_id: str
    client_id: str
    client_secret: str
    authorize_url: str
    token_url: str
    userinfo_url: str
    scopes: List[str] = field(default_factory=list)
    enabled: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "provider": self.provider.value,
            "tenant_id": self.tenant_id,
            "client_id": self.client_id,
            "authorize_url": self.authorize_url,
            "token_url": self.token_url,
            "scopes": self.scopes,
            "enabled": self.enabled,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class SSOUser:
    """User data from SSO response."""
    id: str
    email: str
    name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    groups: List[str] = field(default_factory=list)
    attributes: Dict[str, Any] = field(default_factory=dict)
    provider: Optional[str] = None


@dataclass
class AuthState:
    """OAuth state for CSRF protection."""
    state: str
    nonce: str
    redirect_uri: str
    provider: str
    tenant_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: datetime = field(default_factory=lambda: datetime.utcnow() + timedelta(minutes=10))


class BaseSSOHandler(ABC):
    """Base class for SSO handlers."""
    
    @abstractmethod
    async def initiate_login(self, redirect_uri: str) -> str:
        """Generate login URL."""
        pass
    
    @abstractmethod
    async def process_response(self, response_data: Dict[str, Any]) -> SSOUser:
        """Process SSO response and extract user info."""
        pass
    
    @abstractmethod
    async def initiate_logout(self, user_id: str) -> Optional[str]:
        """Generate logout URL if supported."""
        pass


class BaseOAuthHandler(ABC):
    """Base class for OAuth handlers."""
    
    @abstractmethod
    async def get_authorization_url(self, state: AuthState) -> str:
        """Generate authorization URL."""
        pass
    
    @abstractmethod
    async def exchange_code(self, code: str, redirect_uri: str) -> Dict[str, Any]:
        """Exchange authorization code for tokens."""
        pass
    
    @abstractmethod
    async def get_user_info(self, access_token: str) -> SSOUser:
        """Get user info from provider."""
        pass


class GoogleOAuthHandler(BaseOAuthHandler):
    """Google OAuth 2.0 handler."""
    
    AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
    TOKEN_URL = "https://oauth2.googleapis.com/token"
    USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"
    
    def __init__(self, config: OAuthConfiguration):
        self.config = config
        self.logger = structlog.get_logger()
    
    async def get_authorization_url(self, state: AuthState) -> str:
        """Generate Google OAuth authorization URL."""
        params = {
            "client_id": self.config.client_id,
            "redirect_uri": state.redirect_uri,
            "response_type": "code",
            "scope": " ".join(self.config.scopes or ["openid", "email", "profile"]),
            "state": state.state,
            "nonce": state.nonce,
            "access_type": "offline",
            "prompt": "consent",
        }
        return f"{self.AUTHORIZE_URL}?{urlencode(params)}"
    
    async def exchange_code(self, code: str, redirect_uri: str) -> Dict[str, Any]:
        """Exchange code for tokens."""
        import httpx
        
        data = {
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(self.TOKEN_URL, data=data)
            response.raise_for_status()
            return response.json()
    
    async def get_user_info(self, access_token: str) -> SSOUser:
        """Get user info from Google."""
        import httpx
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                self.USERINFO_URL,
                headers={"Authorization": f"Bearer {access_token}"}
            )
            response.raise_for_status()
            data = response.json()
        
        return SSOUser(
            id=data.get("id", ""),
            email=data.get("email", ""),
            name=data.get("name"),
            first_name=data.get("given_name"),
            last_name=data.get("family_name"),
            attributes=data,
            provider="google",
        )


class MicrosoftOAuthHandler(BaseOAuthHandler):
    """Microsoft/Azure AD OAuth 2.0 handler."""
    
    AUTHORIZE_URL = "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize"
    TOKEN_URL = "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
    USERINFO_URL = "https://graph.microsoft.com/v1.0/me"
    
    def __init__(self, config: OAuthConfiguration, azure_tenant: str = "common"):
        self.config = config
        self.azure_tenant = azure_tenant
        self.logger = structlog.get_logger()
    
    async def get_authorization_url(self, state: AuthState) -> str:
        """Generate Microsoft OAuth authorization URL."""
        authorize_url = self.AUTHORIZE_URL.format(tenant=self.azure_tenant)
        params = {
            "client_id": self.config.client_id,
            "redirect_uri": state.redirect_uri,
            "response_type": "code",
            "scope": " ".join(self.config.scopes or ["openid", "email", "profile", "User.Read"]),
            "state": state.state,
            "nonce": state.nonce,
            "response_mode": "query",
        }
        return f"{authorize_url}?{urlencode(params)}"
    
    async def exchange_code(self, code: str, redirect_uri: str) -> Dict[str, Any]:
        """Exchange code for tokens."""
        import httpx
        
        token_url = self.TOKEN_URL.format(tenant=self.azure_tenant)
        data = {
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(token_url, data=data)
            response.raise_for_status()
            return response.json()
    
    async def get_user_info(self, access_token: str) -> SSOUser:
        """Get user info from Microsoft Graph."""
        import httpx
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                self.USERINFO_URL,
                headers={"Authorization": f"Bearer {access_token}"}
            )
            response.raise_for_status()
            data = response.json()
        
        return SSOUser(
            id=data.get("id", ""),
            email=data.get("mail") or data.get("userPrincipalName", ""),
            name=data.get("displayName"),
            first_name=data.get("givenName"),
            last_name=data.get("surname"),
            attributes=data,
            provider="microsoft",
        )


class SSOManager:
    """
    SSO/OAuth Manager.
    
    Manages:
    - Provider configurations
    - Authentication flows
    - State management
    - User provisioning
    """
    
    def __init__(self):
        self._sso_configs: Dict[str, SSOConfiguration] = {}
        self._oauth_configs: Dict[str, OAuthConfiguration] = {}
        self._auth_states: Dict[str, AuthState] = {}
        self._oauth_handlers: Dict[OAuthProvider, type] = {
            OAuthProvider.GOOGLE: GoogleOAuthHandler,
            OAuthProvider.MICROSOFT: MicrosoftOAuthHandler,
        }
        self.logger = structlog.get_logger()
    
    def configure_sso(self, config: SSOConfiguration) -> None:
        """Configure an SSO provider."""
        key = f"{config.tenant_id}:{config.provider.value}"
        self._sso_configs[key] = config
        
        self.logger.info(
            "sso_configured",
            provider=config.provider.value,
            tenant_id=config.tenant_id
        )
    
    def configure_oauth(self, config: OAuthConfiguration) -> None:
        """Configure an OAuth provider."""
        key = f"{config.tenant_id}:{config.provider.value}"
        self._oauth_configs[key] = config
        
        self.logger.info(
            "oauth_configured",
            provider=config.provider.value,
            tenant_id=config.tenant_id
        )
    
    def get_sso_config(
        self,
        provider: SSOProvider,
        tenant_id: str
    ) -> Optional[SSOConfiguration]:
        """Get SSO configuration."""
        key = f"{tenant_id}:{provider.value}"
        return self._sso_configs.get(key)
    
    def get_oauth_config(
        self,
        provider: OAuthProvider,
        tenant_id: str
    ) -> Optional[OAuthConfiguration]:
        """Get OAuth configuration."""
        key = f"{tenant_id}:{provider.value}"
        return self._oauth_configs.get(key)
    
    def generate_state(
        self,
        provider: str,
        redirect_uri: str,
        tenant_id: Optional[str] = None
    ) -> AuthState:
        """Generate OAuth state for CSRF protection."""
        state = AuthState(
            state=secrets.token_urlsafe(32),
            nonce=secrets.token_urlsafe(16),
            redirect_uri=redirect_uri,
            provider=provider,
            tenant_id=tenant_id,
        )
        
        self._auth_states[state.state] = state
        return state
    
    def validate_state(self, state: str) -> Optional[AuthState]:
        """Validate and consume OAuth state."""
        auth_state = self._auth_states.pop(state, None)
        
        if not auth_state:
            return None
        
        # Check expiration
        if datetime.utcnow() > auth_state.expires_at:
            return None
        
        return auth_state
    
    async def initiate_oauth_login(
        self,
        provider: OAuthProvider,
        redirect_uri: str,
        tenant_id: Optional[str] = None
    ) -> str:
        """Initiate OAuth login flow."""
        # Get config
        config_key = f"{tenant_id}:{provider.value}" if tenant_id else f"default:{provider.value}"
        config = self._oauth_configs.get(config_key)
        
        if not config:
            # Try default config
            config = self._oauth_configs.get(f"default:{provider.value}")
        
        if not config:
            raise ValueError(f"OAuth provider {provider.value} not configured")
        
        if not config.enabled:
            raise ValueError(f"OAuth provider {provider.value} is disabled")
        
        # Generate state
        state = self.generate_state(provider.value, redirect_uri, tenant_id)
        
        # Get handler
        handler_class = self._oauth_handlers.get(provider)
        if not handler_class:
            raise ValueError(f"No handler for provider {provider.value}")
        
        handler = handler_class(config)
        
        # Generate authorization URL
        auth_url = await handler.get_authorization_url(state)
        
        self.logger.info(
            "oauth_login_initiated",
            provider=provider.value,
            tenant_id=tenant_id
        )
        
        return auth_url
    
    async def complete_oauth_login(
        self,
        provider: OAuthProvider,
        code: str,
        state: str,
        tenant_id: Optional[str] = None
    ) -> SSOUser:
        """Complete OAuth login flow."""
        # Validate state
        auth_state = self.validate_state(state)
        if not auth_state:
            raise ValueError("Invalid or expired state")
        
        # Get config
        config_key = f"{tenant_id}:{provider.value}" if tenant_id else f"default:{provider.value}"
        config = self._oauth_configs.get(config_key)
        
        if not config:
            config = self._oauth_configs.get(f"default:{provider.value}")
        
        if not config:
            raise ValueError(f"OAuth provider {provider.value} not configured")
        
        # Get handler
        handler_class = self._oauth_handlers.get(provider)
        if not handler_class:
            raise ValueError(f"No handler for provider {provider.value}")
        
        handler = handler_class(config)
        
        # Exchange code for tokens
        tokens = await handler.exchange_code(code, auth_state.redirect_uri)
        
        # Get user info
        access_token = tokens.get("access_token")
        if not access_token:
            raise ValueError("No access token in response")
        
        user = await handler.get_user_info(access_token)
        
        self.logger.info(
            "oauth_login_completed",
            provider=provider.value,
            user_email=user.email,
            tenant_id=tenant_id
        )
        
        return user
    
    def list_enabled_providers(
        self,
        tenant_id: Optional[str] = None
    ) -> Dict[str, List[str]]:
        """List enabled SSO/OAuth providers."""
        sso_providers = []
        oauth_providers = []
        
        for key, config in self._sso_configs.items():
            if config.enabled and (not tenant_id or config.tenant_id == tenant_id):
                sso_providers.append(config.provider.value)
        
        for key, config in self._oauth_configs.items():
            if config.enabled and (not tenant_id or config.tenant_id == tenant_id):
                oauth_providers.append(config.provider.value)
        
        return {
            "sso": sso_providers,
            "oauth": oauth_providers,
        }
    
    def cleanup_expired_states(self) -> int:
        """Clean up expired auth states."""
        now = datetime.utcnow()
        expired = [s for s, state in self._auth_states.items() if state.expires_at < now]
        
        for state in expired:
            del self._auth_states[state]
        
        return len(expired)


# Global SSO manager instance
_sso_manager: Optional[SSOManager] = None


def get_sso_manager() -> SSOManager:
    """Get the global SSO manager instance."""
    global _sso_manager
    if _sso_manager is None:
        _sso_manager = SSOManager()
    return _sso_manager


def configure_default_oauth_providers(
    google_client_id: Optional[str] = None,
    google_client_secret: Optional[str] = None,
    microsoft_client_id: Optional[str] = None,
    microsoft_client_secret: Optional[str] = None,
):
    """Configure default OAuth providers from environment variables."""
    import os
    
    manager = get_sso_manager()
    
    # Google
    g_client_id = google_client_id or os.getenv("GOOGLE_CLIENT_ID")
    g_client_secret = google_client_secret or os.getenv("GOOGLE_CLIENT_SECRET")
    
    if g_client_id and g_client_secret:
        manager.configure_oauth(OAuthConfiguration(
            provider=OAuthProvider.GOOGLE,
            tenant_id="default",
            client_id=g_client_id,
            client_secret=g_client_secret,
            authorize_url=GoogleOAuthHandler.AUTHORIZE_URL,
            token_url=GoogleOAuthHandler.TOKEN_URL,
            userinfo_url=GoogleOAuthHandler.USERINFO_URL,
            scopes=["openid", "email", "profile"],
        ))
    
    # Microsoft
    m_client_id = microsoft_client_id or os.getenv("MICROSOFT_CLIENT_ID")
    m_client_secret = microsoft_client_secret or os.getenv("MICROSOFT_CLIENT_SECRET")
    
    if m_client_id and m_client_secret:
        manager.configure_oauth(OAuthConfiguration(
            provider=OAuthProvider.MICROSOFT,
            tenant_id="default",
            client_id=m_client_id,
            client_secret=m_client_secret,
            authorize_url=MicrosoftOAuthHandler.AUTHORIZE_URL.format(tenant="common"),
            token_url=MicrosoftOAuthHandler.TOKEN_URL.format(tenant="common"),
            userinfo_url=MicrosoftOAuthHandler.USERINFO_URL,
            scopes=["openid", "email", "profile", "User.Read"],
        ))
