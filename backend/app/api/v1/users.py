from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
from pydantic import BaseModel, EmailStr

from app.core.database import get_db
from app.api.deps import get_current_user, require_role, require_organization
from app.models import User, Organization
from app.core.security import get_password_hash
import structlog

logger = structlog.get_logger()

router = APIRouter(prefix="/users", tags=["users"])

# Schemas
class UserInviteRequest(BaseModel):
    email: EmailStr
    full_name: str
    role: str = "user"

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: Optional[str]
    role: str
    is_active: bool
    organization_id: Optional[int]
    
    class Config:
        from_attributes = True

class UserListResponse(BaseModel):
    items: List[UserResponse]
    total: int

@router.post("/invite", response_model=UserResponse)
async def invite_user(
    invite: UserInviteRequest,
    current_user: User = Depends(get_current_user),
    organization: Organization = Depends(require_organization),
    db: AsyncSession = Depends(get_db)
):
    """
    Invite a new user to the organization.
    Only admins or managers can invite.
    """
    # Check permissions
    if current_user.role not in ["admin", "manager"] and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to invite users"
        )
    
    # Check if user already exists
    result = await db.execute(select(User).where(User.email == invite.email))
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )
    
    # Create user
    # For now, set a default password. In production, send an email with a setup link.
    default_password = "Welcome123!"
    hashed_password = get_password_hash(default_password)
    
    new_user = User(
        email=invite.email,
        full_name=invite.full_name,
        hashed_password=hashed_password,
        role=invite.role,
        organization_id=organization.id,
        is_active=True,
        email_verified=False # Pending verification
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    logger.info(
        "user_invited",
        invited_by=current_user.id,
        organization_id=organization.id,
        new_user_email=new_user.email
    )
    
    return new_user

@router.get("", response_model=UserListResponse)
async def list_users(
    current_user: User = Depends(get_current_user),
    organization: Organization = Depends(require_organization),
    db: AsyncSession = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100)
):
    """
    List users in the current organization.
    """
    query = select(User).where(User.organization_id == organization.id)
    
    # Count total
    from sqlalchemy import func
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0
    
    # Pagination
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    users = result.scalars().all()
    
    return {
        "items": users,
        "total": total
    }
