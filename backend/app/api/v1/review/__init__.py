"""
Review Queue API Endpoints
Human-in-the-loop review interface for agent outputs
Stage 2: Essential Agents
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
import structlog

from app.core.database import get_db
from app.api.deps import get_current_user, require_permission
from app.models import ReviewQueueItem, User, ApprovalStatus
from app.services.approval import ApprovalService, ApprovalAction

logger = structlog.get_logger()

router = APIRouter(prefix="/review", tags=["review-queue"])


# Schemas
class ReviewItemResponse(BaseModel):
    """Review queue item response."""
    id: int
    source_type: str
    source_id: int
    review_type: str
    priority: int
    reason: Optional[str]
    ai_suggestion: Optional[str]
    confidence_score: float
    status: str
    assigned_to: Optional[int]
    extracted_data: Optional[dict]
    original_data: Optional[dict]
    created_at: datetime
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class ReviewActionRequest(BaseModel):
    """Request to perform review action."""
    action: str = Field(..., description="Action: approve, reject, escalate, request_info")
    notes: Optional[str] = Field(None, description="Optional notes")
    corrections: Optional[dict] = Field(None, description="Corrections to apply")


class ReviewActionResponse(BaseModel):
    """Response after review action."""
    review_item_id: int
    action: str
    status: str
    processed_at: datetime


class ReviewQueueStats(BaseModel):
    """Statistics for the review queue."""
    total_pending: int
    by_type: dict
    by_priority: dict
    oldest_item_age_hours: Optional[float]
    average_resolution_hours: Optional[float]


class BulkReviewRequest(BaseModel):
    """Bulk review action request."""
    item_ids: List[int]
    action: str
    notes: Optional[str] = None


# Endpoints
@router.get("", response_model=List[ReviewItemResponse])
async def list_review_items(
    status_filter: Optional[str] = Query(None, description="Filter by status"),
    source_type: Optional[str] = Query(None, description="Filter by source type"),
    priority_min: Optional[int] = Query(None, description="Minimum priority"),
    assigned_to_me: bool = Query(False, description="Only show my assigned items"),
    limit: int = Query(50, le=100),
    offset: int = Query(0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List items in the review queue.
    """
    query = select(ReviewQueueItem)
    
    # Apply filters
    if status_filter:
        query = query.where(ReviewQueueItem.status == status_filter)
    else:
        query = query.where(ReviewQueueItem.status == ApprovalStatus.PENDING)
    
    if source_type:
        query = query.where(ReviewQueueItem.source_type == source_type)
    
    if priority_min:
        query = query.where(ReviewQueueItem.priority >= priority_min)
    
    if assigned_to_me:
        query = query.where(ReviewQueueItem.assigned_to == current_user.id)
    
    # Filter by organization
    if current_user.organization_id:
        query = query.where(ReviewQueueItem.organization_id == current_user.organization_id)
    
    # Order by priority (desc) and created_at (asc)
    query = query.order_by(
        ReviewQueueItem.priority.desc(),
        ReviewQueueItem.created_at.asc()
    ).offset(offset).limit(limit)
    
    result = await db.execute(query)
    items = result.scalars().all()
    
    return items


@router.get("/stats", response_model=ReviewQueueStats)
async def get_review_queue_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get statistics for the review queue.
    """
    org_filter = ReviewQueueItem.organization_id == current_user.organization_id if current_user.organization_id else True
    
    # Total pending
    total_result = await db.execute(
        select(func.count(ReviewQueueItem.id)).where(
            and_(
                ReviewQueueItem.status == ApprovalStatus.PENDING,
                org_filter
            )
        )
    )
    total_pending = total_result.scalar() or 0
    
    # By type
    type_result = await db.execute(
        select(ReviewQueueItem.source_type, func.count(ReviewQueueItem.id))
        .where(and_(ReviewQueueItem.status == ApprovalStatus.PENDING, org_filter))
        .group_by(ReviewQueueItem.source_type)
    )
    by_type = dict(type_result.all())
    
    # By priority
    priority_result = await db.execute(
        select(ReviewQueueItem.priority, func.count(ReviewQueueItem.id))
        .where(and_(ReviewQueueItem.status == ApprovalStatus.PENDING, org_filter))
        .group_by(ReviewQueueItem.priority)
    )
    by_priority = {str(k): v for k, v in priority_result.all()}
    
    # Oldest item
    oldest_result = await db.execute(
        select(func.min(ReviewQueueItem.created_at))
        .where(and_(ReviewQueueItem.status == ApprovalStatus.PENDING, org_filter))
    )
    oldest = oldest_result.scalar()
    oldest_age = None
    if oldest:
        oldest_age = (datetime.utcnow() - oldest).total_seconds() / 3600
    
    # Average resolution time
    avg_result = await db.execute(
        select(
            func.avg(
                func.extract('epoch', ReviewQueueItem.completed_at) - 
                func.extract('epoch', ReviewQueueItem.created_at)
            ) / 3600
        )
        .where(and_(ReviewQueueItem.completed_at.isnot(None), org_filter))
    )
    avg_resolution = avg_result.scalar()
    
    return ReviewQueueStats(
        total_pending=total_pending,
        by_type=by_type,
        by_priority=by_priority,
        oldest_item_age_hours=oldest_age,
        average_resolution_hours=avg_resolution
    )


@router.get("/{item_id}", response_model=ReviewItemResponse)
async def get_review_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific review item with full details.
    """
    result = await db.execute(
        select(ReviewQueueItem).where(ReviewQueueItem.id == item_id)
    )
    item = result.scalar_one_or_none()
    
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review item not found"
        )
    
    # Check organization access
    if current_user.organization_id and item.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return item


@router.post("/{item_id}/action", response_model=ReviewActionResponse)
async def perform_review_action(
    item_id: int,
    request: ReviewActionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Perform a review action (approve, reject, escalate, request_info).
    """
    # Validate action
    try:
        action = ApprovalAction(request.action)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid action: {request.action}. Valid actions: approve, reject, escalate, request_info"
        )
    
    # Get the item
    result = await db.execute(
        select(ReviewQueueItem).where(ReviewQueueItem.id == item_id)
    )
    item = result.scalar_one_or_none()
    
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review item not found"
        )
    
    # Check organization access
    if current_user.organization_id and item.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Process the action
    approval_service = ApprovalService(db)
    
    try:
        result = await approval_service.process_approval(
            review_item_id=item_id,
            action=action,
            approver_id=current_user.id,
            notes=request.notes,
            corrections=request.corrections
        )
        
        logger.info(
            "review_action_processed",
            item_id=item_id,
            action=action.value,
            user_id=current_user.id
        )
        
        return ReviewActionResponse(
            review_item_id=item_id,
            action=action.value,
            status=result["status"],
            processed_at=datetime.utcnow()
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{item_id}/assign")
async def assign_review_item(
    item_id: int,
    assignee_id: int,
    current_user: User = Depends(require_permission("review:assign")),
    db: AsyncSession = Depends(get_db)
):
    """
    Assign a review item to a user.
    """
    result = await db.execute(
        select(ReviewQueueItem).where(ReviewQueueItem.id == item_id)
    )
    item = result.scalar_one_or_none()
    
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review item not found"
        )
    
    item.assigned_to = assignee_id
    await db.commit()
    
    logger.info(
        "review_item_assigned",
        item_id=item_id,
        assignee_id=assignee_id,
        assigned_by=current_user.id
    )
    
    return {"message": "Item assigned successfully", "assignee_id": assignee_id}


@router.post("/bulk-action")
async def bulk_review_action(
    request: BulkReviewRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Perform bulk review actions on multiple items.
    """
    try:
        action = ApprovalAction(request.action)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid action: {request.action}"
        )
    
    approval_service = ApprovalService(db)
    results = []
    errors = []
    
    for item_id in request.item_ids:
        try:
            result = await approval_service.process_approval(
                review_item_id=item_id,
                action=action,
                approver_id=current_user.id,
                notes=request.notes
            )
            results.append({"item_id": item_id, "status": "success"})
        except Exception as e:
            errors.append({"item_id": item_id, "error": str(e)})
    
    return {
        "processed": len(results),
        "failed": len(errors),
        "results": results,
        "errors": errors
    }


@router.get("/my-queue", response_model=List[ReviewItemResponse])
async def get_my_review_queue(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get items assigned to the current user.
    """
    result = await db.execute(
        select(ReviewQueueItem)
        .where(
            and_(
                ReviewQueueItem.assigned_to == current_user.id,
                ReviewQueueItem.status == ApprovalStatus.PENDING
            )
        )
        .order_by(
            ReviewQueueItem.priority.desc(),
            ReviewQueueItem.created_at.asc()
        )
    )
    
    return result.scalars().all()
