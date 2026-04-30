"""
Approval Service - Workflow approval management
Stage 2: Essential Agents
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.models import ReviewQueueItem, User, ApprovalStatus

logger = structlog.get_logger()


class ApprovalAction(str, Enum):
    """Approval actions."""
    APPROVE = "approve"
    REJECT = "reject"
    ESCALATE = "escalate"
    REQUEST_INFO = "request_info"


class ApprovalRule:
    """Defines an approval rule for workflow routing."""
    
    def __init__(
        self,
        name: str,
        condition: callable,
        approvers: List[str],
        requires_all: bool = False
    ):
        self.name = name
        self.condition = condition
        self.approvers = approvers
        self.requires_all = requires_all


class ApprovalService:
    """
    Manages approval workflows for invoices, expenses, and other items.
    Supports rule-based routing, escalation, and delegation.
    """
    
    def __init__(self, db: AsyncSession = None):
        self.db = db
        self.logger = logger.bind(service="approval")
        self.rules = self._load_approval_rules()
    
    async def submit_for_approval(
        self,
        item_type: str,
        item_id: int,
        amount: float,
        submitted_by: int,
        organization_id: int,
        details: Dict[str, Any]
    ) -> ReviewQueueItem:
        """
        Submit an item for approval.
        
        Args:
            item_type: Type of item (invoice, expense, etc.)
            item_id: ID of the item
            amount: Amount for approval routing
            submitted_by: User ID who submitted
            organization_id: Organization ID
            details: Additional details
            
        Returns:
            Created ReviewQueueItem
        """
        self.logger.info(
            "submitting_for_approval",
            item_type=item_type,
            item_id=item_id,
            amount=amount
        )
        
        # Determine approvers based on rules
        approvers = await self._get_approvers(item_type, amount, organization_id)
        
        # Calculate priority based on amount and item type
        priority = self._calculate_priority(item_type, amount)
        
        # Create review queue item
        review_item = ReviewQueueItem(
            organization_id=organization_id,
            source_type=item_type,
            source_id=item_id,
            review_type="approval",
            priority=priority,
            reason=f"{item_type.title()} requires approval",
            ai_suggestion=details.get("ai_suggestion"),
            confidence_score=details.get("confidence_score", 0),
            status=ApprovalStatus.PENDING,
            assigned_to=approvers[0] if approvers else None,
            created_at=datetime.utcnow()
        )
        
        if self.db:
            self.db.add(review_item)
            await self.db.commit()
            await self.db.refresh(review_item)
        
        # Send notification to approvers
        from app.services.notification import NotificationService, NotificationTemplate
        notification_service = NotificationService()
        
        for approver_id in approvers:
            # Get approver email (would need to query user)
            await notification_service.send_approval_request(
                approver_email=f"approver_{approver_id}@company.com",  # Placeholder
                item_type=item_type,
                item_id=str(item_id),
                details=details,
                requestor=str(submitted_by)
            )
        
        return review_item
    
    async def process_approval(
        self,
        review_item_id: int,
        action: ApprovalAction,
        approver_id: int,
        notes: str = None,
        corrections: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Process an approval action.
        
        Args:
            review_item_id: ID of the review queue item
            action: Approval action
            approver_id: User ID of approver
            notes: Optional notes
            corrections: Optional corrections to apply
            
        Returns:
            Result of the approval action
        """
        self.logger.info(
            "processing_approval",
            review_item_id=review_item_id,
            action=action.value,
            approver_id=approver_id
        )
        
        if not self.db:
            raise ValueError("Database session required")
        
        # Get review item
        result = await self.db.execute(
            select(ReviewQueueItem).where(ReviewQueueItem.id == review_item_id)
        )
        review_item = result.scalar_one_or_none()
        
        if not review_item:
            raise ValueError(f"Review item {review_item_id} not found")
        
        if review_item.status != ApprovalStatus.PENDING:
            raise ValueError(f"Review item is already {review_item.status.value}")
        
        # Update based on action
        if action == ApprovalAction.APPROVE:
            review_item.status = ApprovalStatus.APPROVED
            review_item.resolution = "approved"
        elif action == ApprovalAction.REJECT:
            review_item.status = ApprovalStatus.REJECTED
            review_item.resolution = "rejected"
        elif action == ApprovalAction.ESCALATE:
            # Route to next level approver
            next_approver = await self._get_next_level_approver(review_item, approver_id)
            review_item.assigned_to = next_approver
            review_item.status = ApprovalStatus.PENDING
            review_item.resolution = "escalated"
        elif action == ApprovalAction.REQUEST_INFO:
            review_item.status = ApprovalStatus.PENDING
            review_item.resolution = "info_requested"
        
        review_item.resolution_notes = notes
        review_item.corrections = corrections
        review_item.completed_at = datetime.utcnow()
        
        await self.db.commit()
        
        # Trigger post-approval actions
        if action == ApprovalAction.APPROVE:
            await self._on_approved(review_item)
        elif action == ApprovalAction.REJECT:
            await self._on_rejected(review_item)
        
        return {
            "review_item_id": review_item_id,
            "action": action.value,
            "status": review_item.status.value,
            "processed_at": datetime.utcnow().isoformat()
        }
    
    async def check_auto_approval(
        self,
        item_type: str,
        amount: float,
        confidence_score: float,
        organization_id: int
    ) -> bool:
        """
        Check if an item can be auto-approved.
        
        Returns True if item meets auto-approval criteria.
        """
        # Check confidence threshold
        if confidence_score < settings.auto_approve_threshold:
            return False
        
        # Check amount thresholds
        auto_approve_limits = {
            "invoice": 5000,
            "expense": 100,
            "receipt": 50
        }
        
        limit = auto_approve_limits.get(item_type, 0)
        if amount > limit:
            return False
        
        return True
    
    async def get_pending_approvals(
        self,
        user_id: int,
        organization_id: int = None
    ) -> List[ReviewQueueItem]:
        """Get pending approvals for a user."""
        if not self.db:
            return []
        
        query = select(ReviewQueueItem).where(
            ReviewQueueItem.status == ApprovalStatus.PENDING,
            ReviewQueueItem.assigned_to == user_id
        )
        
        if organization_id:
            query = query.where(ReviewQueueItem.organization_id == organization_id)
        
        query = query.order_by(
            ReviewQueueItem.priority.desc(),
            ReviewQueueItem.created_at.asc()
        )
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def _get_approvers(
        self,
        item_type: str,
        amount: float,
        organization_id: int
    ) -> List[int]:
        """Determine approvers based on rules."""
        approvers = []
        
        for rule in self.rules:
            if rule.condition(item_type, amount):
                # In production, would query actual users with these roles
                approvers.extend([1])  # Placeholder user ID
                break
        
        return approvers or [1]  # Default approver
    
    async def _get_next_level_approver(
        self,
        review_item: ReviewQueueItem,
        current_approver: int
    ) -> int:
        """Get next level approver for escalation."""
        # In production, would look up org hierarchy
        return 1  # Placeholder - return admin
    
    async def _on_approved(self, review_item: ReviewQueueItem):
        """Handle post-approval actions."""
        self.logger.info(
            "item_approved",
            source_type=review_item.source_type,
            source_id=review_item.source_id
        )
        
        # Send notification
        from app.services.notification import NotificationService, NotificationTemplate
        notification_service = NotificationService()
        
        template = NotificationTemplate.INVOICE_APPROVED
        if review_item.source_type == "expense":
            template = NotificationTemplate.EXPENSE_APPROVED
        
        await notification_service.send_notification(
            recipient=f"submitter@company.com",  # Would get from original submission
            template=template,
            data={
                "invoice_number": str(review_item.source_id),
                "approver": "Manager",
                "total_amount": "TBD",
                "payment_date": "TBD"
            }
        )
    
    async def _on_rejected(self, review_item: ReviewQueueItem):
        """Handle post-rejection actions."""
        self.logger.info(
            "item_rejected",
            source_type=review_item.source_type,
            source_id=review_item.source_id
        )
    
    def _calculate_priority(self, item_type: str, amount: float) -> int:
        """Calculate priority score (1-10, higher = more urgent)."""
        priority = 5  # Default
        
        if amount > 10000:
            priority = 9
        elif amount > 5000:
            priority = 7
        elif amount > 1000:
            priority = 6
        
        if item_type == "expense":
            priority = min(priority + 1, 10)  # Expenses slightly higher priority
        
        return priority
    
    def _load_approval_rules(self) -> List[ApprovalRule]:
        """Load approval routing rules."""
        return [
            ApprovalRule(
                name="high_value",
                condition=lambda t, a: a >= 10000,
                approvers=["CFO"],
                requires_all=False
            ),
            ApprovalRule(
                name="medium_value",
                condition=lambda t, a: 5000 <= a < 10000,
                approvers=["Finance Manager"],
                requires_all=False
            ),
            ApprovalRule(
                name="standard",
                condition=lambda t, a: a < 5000,
                approvers=["Department Manager"],
                requires_all=False
            )
        ]
