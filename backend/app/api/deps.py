"""
API Dependencies - Shared dependencies for API endpoints
"""
from typing import Generator, Optional
from fastapi import Depends, HTTPException, status, Header, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError, jwt
from datetime import datetime

from app.core.config import settings
from app.core.database import get_db, set_tenant_context
from app.models import User, Organization

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Validate JWT token and return current user.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        token = credentials.credentials
        payload = jwt.decode(
            token, 
            settings.jwt_secret_key, 
            algorithms=[settings.jwt_algorithm]
        )
        
        user_id: int = payload.get("sub")
        if user_id is None:
            raise credentials_exception
            
        # Check expiration
        exp = payload.get("exp")
        if exp and datetime.fromtimestamp(exp) < datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
                headers={"WWW-Authenticate": "Bearer"},
            )
            
    except JWTError:
        raise credentials_exception
    
    # Get user from database
    from sqlalchemy import select
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled"
        )
    
    # Set tenant context if user has organization
    if user.organization_id:
        set_tenant_context(user.organization_id)
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Ensure user is active."""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user"
        )
    return current_user


async def get_current_superuser(
    current_user: User = Depends(get_current_user)
) -> User:
    """Require superuser privileges."""
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Superuser privileges required"
        )
    return current_user


def require_role(required_roles: list[str]):
    """Dependency factory for role-based access control."""
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in required_roles and not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role: {required_roles}"
            )
        return current_user
    return role_checker


def require_permission(permission: str):
    """Dependency factory for permission-based access control."""
    async def permission_checker(current_user: User = Depends(get_current_user)) -> User:
        user_permissions = current_user.permissions or []
        if permission not in user_permissions and not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required permission: {permission}"
            )
        return current_user
    return permission_checker


async def get_organization(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Optional[Organization]:
    """Get the current user's organization."""
    if not current_user.organization_id:
        return None
    
    from sqlalchemy import select
    result = await db.execute(
        select(Organization).where(Organization.id == current_user.organization_id)
    )
    return result.scalar_one_or_none()


async def require_organization(
    organization: Optional[Organization] = Depends(get_organization)
) -> Organization:
    """Require user to be part of an organization."""
    if not organization:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User must be part of an organization"
        )
    return organization


class RateLimiter:
    """Simple rate limiter dependency."""
    
    def __init__(self, requests_per_minute: int = None):
        self.requests_per_minute = requests_per_minute or settings.rate_limit_per_minute
        self._requests = {}
    
    async def __call__(self, request: Request):
        if not settings.rate_limit_enabled:
            return
        
        client_ip = request.client.host
        current_minute = datetime.utcnow().strftime("%Y-%m-%d-%H-%M")
        key = f"{client_ip}:{current_minute}"
        
        self._requests[key] = self._requests.get(key, 0) + 1
        
        if self._requests[key] > self.requests_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded"
            )
        
        # Cleanup old entries
        current_keys = [k for k in self._requests if current_minute in k]
        self._requests = {k: v for k, v in self._requests.items() if k in current_keys}


# Common rate limiter instance
rate_limiter = RateLimiter()


async def get_request_id(
    x_request_id: Optional[str] = Header(None, alias="X-Request-ID")
) -> str:
    """Get or generate request ID for tracing."""
    import uuid
    return x_request_id or str(uuid.uuid4())
