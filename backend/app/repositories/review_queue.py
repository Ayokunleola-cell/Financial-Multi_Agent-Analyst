"""
Review Queue Repository for Database Persistence
Manages human-in-the-loop review items.
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy import select, update, delete, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from enum import Enum
import structlog
import uuid

from app.models import ProcessingStatus

logger = structlog.get_logger()


class ReviewStatus(str, Enum):
    """Review item status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    APPROVED = "approved"
    REJECTED = "rejected"
    ESCALATED = "escalated"
    INFO_REQUESTED = "info_requested"


class ReviewType(str, Enum):
    """Type of item under review."""
    INVOICE = "invoice"
    EXPENSE = "expense"
    DOCUMENT = "document"
    TRANSACTION = "transaction"
    VENDOR = "vendor"
    ANALYSIS = "analysis"


class Priority(str, Enum):
    """Review priority levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


# In-memory store for review items (transitional)
_review_store: Dict[int, Dict[str, Any]] = {}
_review_counter = 0


class ReviewQueueRepository:
    """Repository for review queue database operations."""
    
    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db
        self._store = _review_store
    
    def _next_id(self) -> int:
        global _review_counter
        _review_counter += 1
        return _review_counter
    
    async def create(
        self,
        item_type: str,
        item_id: str,
        reason: str,
        ai_suggestion: Optional[str] = None,
        extracted_data: Optional[Dict[str, Any]] = None,
        confidence_score: float = 0.0,
        priority: str = "medium",
        user_id: Optional[int] = None,
        org_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Create a new review queue item."""
        review_id = self._next_id()
        now = datetime.utcnow()
        
        review_item = {
            "id": review_id,
            "organization_id": org_id,
            "item_type": item_type,
            "item_id": item_id,
            "reason": reason,
            "ai_suggestion": ai_suggestion,
            "extracted_data": extracted_data or {},
            "confidence_score": confidence_score,
            "priority": priority,
            "status": ReviewStatus.PENDING.value,
            "created_by": user_id,
            "assigned_to": None,
            "notes": [],
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
            "completed_at": None,
            "completed_by": None,
            "resolution": None,
        }
        
        self._store[review_id] = review_item
        logger.info("review_item_created", review_id=review_id, item_type=item_type, item_id=item_id)
        return review_item
    
    async def get_by_id(self, review_id: int, org_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """Get review item by ID."""
        item = self._store.get(review_id)
        if item and org_id and item.get("organization_id") != org_id:
            return None
        return item
    
    async def list_items(
        self,
        org_id: Optional[int] = None,
        status: Optional[str] = None,
        item_type: Optional[str] = None,
        assigned_to: Optional[int] = None,
        priority: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[List[Dict[str, Any]], int]:
        """List review items with filters and pagination."""
        items = list(self._store.values())
        
        # Apply filters
        if org_id:
            items = [i for i in items if i.get("organization_id") == org_id]
        
        if status:
            items = [i for i in items if i.get("status") == status]
        
        if item_type:
            items = [i for i in items if i.get("item_type") == item_type]
        
        if assigned_to:
            items = [i for i in items if i.get("assigned_to") == assigned_to]
        
        if priority:
            items = [i for i in items if i.get("priority") == priority]
        
        # Sort by priority (urgent first) then by created_at
        priority_order = {"urgent": 0, "high": 1, "medium": 2, "low": 3}
        items.sort(key=lambda x: (priority_order.get(x.get("priority", "medium"), 2), x.get("created_at", "")))
        
        total = len(items)
        
        # Apply pagination
        start = (page - 1) * page_size
        end = start + page_size
        items = items[start:end]
        
        return items, total
    
    async def approve(
        self,
        review_id: int,
        user_id: int,
        notes: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Approve a review item."""
        item = self._store.get(review_id)
        if not item:
            return None
        
        now = datetime.utcnow()
        item["status"] = ReviewStatus.APPROVED.value
        item["completed_at"] = now.isoformat()
        item["completed_by"] = user_id
        item["resolution"] = "approved"
        item["updated_at"] = now.isoformat()
        
        if notes:
            item["notes"].append({
                "text": notes,
                "user_id": user_id,
                "created_at": now.isoformat(),
            })
        
        self._store[review_id] = item
        logger.info("review_item_approved", review_id=review_id, approved_by=user_id)
        return item
    
    async def reject(
        self,
        review_id: int,
        user_id: int,
        reason: str,
        notes: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Reject a review item."""
        item = self._store.get(review_id)
        if not item:
            return None
        
        now = datetime.utcnow()
        item["status"] = ReviewStatus.REJECTED.value
        item["completed_at"] = now.isoformat()
        item["completed_by"] = user_id
        item["resolution"] = f"rejected: {reason}"
        item["updated_at"] = now.isoformat()
        
        if notes:
            item["notes"].append({
                "text": notes,
                "user_id": user_id,
                "created_at": now.isoformat(),
            })
        
        self._store[review_id] = item
        logger.info("review_item_rejected", review_id=review_id, rejected_by=user_id)
        return item
    
    async def escalate(
        self,
        review_id: int,
        user_id: int,
        reason: str,
    ) -> Optional[Dict[str, Any]]:
        """Escalate a review item."""
        item = self._store.get(review_id)
        if not item:
            return None
        
        now = datetime.utcnow()
        item["status"] = ReviewStatus.ESCALATED.value
        item["priority"] = Priority.URGENT.value
        item["updated_at"] = now.isoformat()
        item["notes"].append({
            "text": f"Escalated: {reason}",
            "user_id": user_id,
            "created_at": now.isoformat(),
        })
        
        self._store[review_id] = item
        logger.info("review_item_escalated", review_id=review_id, escalated_by=user_id)
        return item
    
    async def request_info(
        self,
        review_id: int,
        user_id: int,
        questions: str,
    ) -> Optional[Dict[str, Any]]:
        """Request additional information for a review item."""
        item = self._store.get(review_id)
        if not item:
            return None
        
        now = datetime.utcnow()
        item["status"] = ReviewStatus.INFO_REQUESTED.value
        item["updated_at"] = now.isoformat()
        item["notes"].append({
            "text": f"Information requested: {questions}",
            "user_id": user_id,
            "created_at": now.isoformat(),
        })
        
        self._store[review_id] = item
        logger.info("review_info_requested", review_id=review_id, requested_by=user_id)
        return item
    
    async def assign(
        self,
        review_id: int,
        assignee_id: int,
        assigner_id: int,
    ) -> Optional[Dict[str, Any]]:
        """Assign a review item to a user."""
        item = self._store.get(review_id)
        if not item:
            return None
        
        now = datetime.utcnow()
        item["assigned_to"] = assignee_id
        item["status"] = ReviewStatus.IN_PROGRESS.value
        item["updated_at"] = now.isoformat()
        item["notes"].append({
            "text": f"Assigned to user {assignee_id}",
            "user_id": assigner_id,
            "created_at": now.isoformat(),
        })
        
        self._store[review_id] = item
        logger.info("review_item_assigned", review_id=review_id, assignee=assignee_id)
        return item
    
    async def add_note(
        self,
        review_id: int,
        user_id: int,
        note_text: str,
    ) -> Optional[Dict[str, Any]]:
        """Add a note to a review item."""
        item = self._store.get(review_id)
        if not item:
            return None
        
        now = datetime.utcnow()
        item["notes"].append({
            "text": note_text,
            "user_id": user_id,
            "created_at": now.isoformat(),
        })
        item["updated_at"] = now.isoformat()
        
        self._store[review_id] = item
        return item
    
    async def get_statistics(self, org_id: Optional[int] = None) -> Dict[str, Any]:
        """Get review queue statistics."""
        items = list(self._store.values())
        
        if org_id:
            items = [i for i in items if i.get("organization_id") == org_id]
        
        pending = [i for i in items if i.get("status") == ReviewStatus.PENDING.value]
        in_progress = [i for i in items if i.get("status") == ReviewStatus.IN_PROGRESS.value]
        completed = [i for i in items if i.get("status") in [ReviewStatus.APPROVED.value, ReviewStatus.REJECTED.value]]
        
        # Calculate average resolution time
        resolution_times = []
        for item in completed:
            if item.get("created_at") and item.get("completed_at"):
                created = datetime.fromisoformat(item["created_at"])
                completed_time = datetime.fromisoformat(item["completed_at"])
                resolution_times.append((completed_time - created).total_seconds())
        
        avg_resolution = sum(resolution_times) / len(resolution_times) if resolution_times else 0
        
        # Calculate oldest item age
        oldest_age_hours = 0
        if pending:
            oldest_created = min(datetime.fromisoformat(i["created_at"]) for i in pending)
            oldest_age_hours = (datetime.utcnow() - oldest_created).total_seconds() / 3600
        
        # Items by type
        by_type = {}
        for item in pending:
            item_type = item.get("item_type", "unknown")
            by_type[item_type] = by_type.get(item_type, 0) + 1
        
        return {
            "pending_count": len(pending),
            "in_progress_count": len(in_progress),
            "completed_today": len([
                i for i in completed
                if i.get("completed_at") and 
                datetime.fromisoformat(i["completed_at"]).date() == datetime.utcnow().date()
            ]),
            "oldest_item_age_hours": round(oldest_age_hours, 1),
            "average_resolution_seconds": round(avg_resolution, 0),
            "items_by_type": by_type,
            "urgent_count": len([i for i in pending if i.get("priority") == Priority.URGENT.value]),
        }
    
    async def bulk_approve(
        self,
        review_ids: List[int],
        user_id: int,
        notes: Optional[str] = None,
    ) -> int:
        """Bulk approve multiple review items."""
        approved_count = 0
        for review_id in review_ids:
            result = await self.approve(review_id, user_id, notes)
            if result:
                approved_count += 1
        return approved_count
    
    async def bulk_assign(
        self,
        review_ids: List[int],
        assignee_id: int,
        assigner_id: int,
    ) -> int:
        """Bulk assign multiple review items."""
        assigned_count = 0
        for review_id in review_ids:
            result = await self.assign(review_id, assignee_id, assigner_id)
            if result:
                assigned_count += 1
        return assigned_count
    
    async def delete(self, review_id: int) -> bool:
        """Delete a review item."""
        if review_id in self._store:
            del self._store[review_id]
            return True
        return False


# Helper function to create sample review items for testing
async def create_sample_review_items() -> None:
    """Create sample review items for testing."""
    repo = ReviewQueueRepository()
    
    sample_items = [
        {
            "item_type": "invoice",
            "item_id": "INV-2024-001",
            "reason": "Amount exceeds automatic approval threshold",
            "ai_suggestion": "Approve - vendor is verified and amount matches PO",
            "confidence_score": 0.85,
            "priority": "medium",
        },
        {
            "item_type": "expense",
            "item_id": "EXP-789",
            "reason": "Receipt missing for entertainment expense",
            "ai_suggestion": "Request additional information",
            "confidence_score": 0.65,
            "priority": "high",
        },
        {
            "item_type": "document",
            "item_id": "DOC-456",
            "reason": "Low OCR confidence - manual verification required",
            "ai_suggestion": "Extracted data may be inaccurate",
            "confidence_score": 0.45,
            "priority": "low",
        },
    ]
    
    for item_data in sample_items:
        await repo.create(**item_data)
