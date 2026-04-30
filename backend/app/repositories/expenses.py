"""
Expense Repository for Database Persistence
Manages expense records in the database.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import select, update, delete, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from enum import Enum
import structlog
import uuid

logger = structlog.get_logger()


class ExpenseStatus(str, Enum):
    """Expense status enum."""
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    REIMBURSED = "reimbursed"


class ExpenseCategory(str, Enum):
    """Expense category enum."""
    MEALS = "meals"
    TRAVEL = "travel"
    SUPPLIES = "supplies"
    SOFTWARE = "software"
    ENTERTAINMENT = "entertainment"
    TRANSPORTATION = "transportation"
    COMMUNICATIONS = "communications"
    OTHER = "other"


# In-memory storage for expenses (to be replaced with proper ORM model)
# This is a transitional implementation
_expenses_store: Dict[str, Dict[str, Any]] = {}


class ExpenseRepository:
    """Repository for expense database operations."""
    
    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db
        self._store = _expenses_store
    
    async def create(self, expense_data: Dict[str, Any], user_id: int, org_id: Optional[int] = None) -> Dict[str, Any]:
        """Create a new expense."""
        expense_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        expense = {
            "id": expense_id,
            "organization_id": org_id,
            "employee_id": user_id,
            "employee_name": expense_data.get("employee_name"),
            "merchant_name": expense_data.get("merchant_name"),
            "amount": float(expense_data.get("amount", 0)),
            "currency": expense_data.get("currency", "USD"),
            "category": expense_data.get("category", ExpenseCategory.OTHER.value),
            "transaction_date": expense_data.get("transaction_date", now),
            "description": expense_data.get("description"),
            "business_purpose": expense_data.get("business_purpose"),
            "status": ExpenseStatus.DRAFT.value,
            "receipt_attached": expense_data.get("receipt_attached", False),
            "receipt_document_id": expense_data.get("receipt_document_id"),
            "submitted_at": None,
            "approved_at": None,
            "approved_by": None,
            "rejection_reason": None,
            "reimbursement_amount": None,
            "reimbursement_date": None,
            "policy_violations": [],
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
        }
        
        self._store[expense_id] = expense
        logger.info("expense_created", expense_id=expense_id, amount=expense["amount"])
        return expense
    
    async def get_by_id(self, expense_id: str, org_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """Get expense by ID."""
        expense = self._store.get(expense_id)
        if expense and org_id and expense.get("organization_id") != org_id:
            return None
        return expense
    
    async def list_expenses(
        self,
        org_id: Optional[int] = None,
        user_id: Optional[int] = None,
        status: Optional[str] = None,
        category: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[List[Dict[str, Any]], int]:
        """List expenses with filters and pagination."""
        expenses = list(self._store.values())
        
        # Apply filters
        if org_id:
            expenses = [e for e in expenses if e.get("organization_id") == org_id]
        
        if user_id:
            expenses = [e for e in expenses if e.get("employee_id") == user_id]
        
        if status:
            expenses = [e for e in expenses if e.get("status") == status]
        
        if category:
            expenses = [e for e in expenses if e.get("category") == category]
        
        # Sort by created_at descending
        expenses.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        
        total = len(expenses)
        
        # Apply pagination
        start = (page - 1) * page_size
        end = start + page_size
        expenses = expenses[start:end]
        
        return expenses, total
    
    async def update(self, expense_id: str, update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update an expense."""
        expense = self._store.get(expense_id)
        if not expense:
            return None
        
        for key, value in update_data.items():
            if key in expense and value is not None:
                expense[key] = value
        
        expense["updated_at"] = datetime.utcnow().isoformat()
        self._store[expense_id] = expense
        return expense
    
    async def submit(self, expense_id: str) -> Optional[Dict[str, Any]]:
        """Submit an expense for approval."""
        expense = self._store.get(expense_id)
        if not expense:
            return None
        
        if expense.get("status") != ExpenseStatus.DRAFT.value:
            return None
        
        expense["status"] = ExpenseStatus.SUBMITTED.value
        expense["submitted_at"] = datetime.utcnow().isoformat()
        expense["updated_at"] = datetime.utcnow().isoformat()
        
        self._store[expense_id] = expense
        logger.info("expense_submitted", expense_id=expense_id)
        return expense
    
    async def approve(self, expense_id: str, approver_id: int) -> Optional[Dict[str, Any]]:
        """Approve an expense."""
        expense = self._store.get(expense_id)
        if not expense:
            return None
        
        if expense.get("status") != ExpenseStatus.SUBMITTED.value:
            return None
        
        expense["status"] = ExpenseStatus.APPROVED.value
        expense["approved_by"] = approver_id
        expense["approved_at"] = datetime.utcnow().isoformat()
        expense["updated_at"] = datetime.utcnow().isoformat()
        
        self._store[expense_id] = expense
        logger.info("expense_approved", expense_id=expense_id, approved_by=approver_id)
        return expense
    
    async def reject(self, expense_id: str, rejector_id: int, reason: str) -> Optional[Dict[str, Any]]:
        """Reject an expense."""
        expense = self._store.get(expense_id)
        if not expense:
            return None
        
        if expense.get("status") != ExpenseStatus.SUBMITTED.value:
            return None
        
        expense["status"] = ExpenseStatus.REJECTED.value
        expense["approved_by"] = rejector_id
        expense["approved_at"] = datetime.utcnow().isoformat()
        expense["rejection_reason"] = reason
        expense["updated_at"] = datetime.utcnow().isoformat()
        
        self._store[expense_id] = expense
        logger.info("expense_rejected", expense_id=expense_id, rejected_by=rejector_id)
        return expense
    
    async def mark_reimbursed(
        self,
        expense_id: str,
        amount: float,
        reimbursement_date: Optional[datetime] = None,
    ) -> Optional[Dict[str, Any]]:
        """Mark an expense as reimbursed."""
        expense = self._store.get(expense_id)
        if not expense:
            return None
        
        if expense.get("status") != ExpenseStatus.APPROVED.value:
            return None
        
        expense["status"] = ExpenseStatus.REIMBURSED.value
        expense["reimbursement_amount"] = amount
        expense["reimbursement_date"] = (reimbursement_date or datetime.utcnow()).isoformat()
        expense["updated_at"] = datetime.utcnow().isoformat()
        
        self._store[expense_id] = expense
        logger.info("expense_reimbursed", expense_id=expense_id, amount=amount)
        return expense
    
    async def add_policy_violation(self, expense_id: str, violation: str) -> Optional[Dict[str, Any]]:
        """Add a policy violation to an expense."""
        expense = self._store.get(expense_id)
        if not expense:
            return None
        
        violations = expense.get("policy_violations", [])
        if violation not in violations:
            violations.append(violation)
            expense["policy_violations"] = violations
            expense["updated_at"] = datetime.utcnow().isoformat()
            self._store[expense_id] = expense
        
        return expense
    
    async def attach_receipt(self, expense_id: str, document_id: str) -> Optional[Dict[str, Any]]:
        """Attach a receipt document to an expense."""
        expense = self._store.get(expense_id)
        if not expense:
            return None
        
        expense["receipt_document_id"] = document_id
        expense["receipt_attached"] = True
        expense["updated_at"] = datetime.utcnow().isoformat()
        
        self._store[expense_id] = expense
        logger.info("expense_receipt_attached", expense_id=expense_id, document_id=document_id)
        return expense
    
    async def get_summary(
        self,
        org_id: Optional[int] = None,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Get expense summary statistics."""
        expenses = list(self._store.values())
        
        if org_id:
            expenses = [e for e in expenses if e.get("organization_id") == org_id]
        
        if user_id:
            expenses = [e for e in expenses if e.get("employee_id") == user_id]
        
        total_amount = sum(e.get("amount", 0) for e in expenses)
        pending = [e for e in expenses if e.get("status") == ExpenseStatus.SUBMITTED.value]
        approved = [e for e in expenses if e.get("status") == ExpenseStatus.APPROVED.value]
        reimbursed = [e for e in expenses if e.get("status") == ExpenseStatus.REIMBURSED.value]
        
        return {
            "expense_count": len(expenses),
            "total_amount": total_amount,
            "pending_count": len(pending),
            "pending_amount": sum(e.get("amount", 0) for e in pending),
            "approved_count": len(approved),
            "approved_amount": sum(e.get("amount", 0) for e in approved),
            "reimbursed_count": len(reimbursed),
            "reimbursed_amount": sum(e.get("reimbursement_amount", 0) for e in reimbursed),
        }
    
    async def delete(self, expense_id: str) -> bool:
        """Delete an expense."""
        if expense_id in self._store:
            del self._store[expense_id]
            return True
        return False


# Expense category configurations with limits
EXPENSE_CATEGORIES = [
    {"id": "meals", "name": "Meals & Entertainment", "daily_limit": 75.0, "requires_receipt": True},
    {"id": "travel", "name": "Travel", "daily_limit": 500.0, "requires_receipt": True},
    {"id": "supplies", "name": "Office Supplies", "daily_limit": 100.0, "requires_receipt": False},
    {"id": "software", "name": "Software & Subscriptions", "daily_limit": 200.0, "requires_receipt": True},
    {"id": "entertainment", "name": "Client Entertainment", "daily_limit": 150.0, "requires_receipt": True},
    {"id": "transportation", "name": "Transportation", "daily_limit": 100.0, "requires_receipt": False},
    {"id": "communications", "name": "Communications", "daily_limit": 50.0, "requires_receipt": False},
    {"id": "other", "name": "Other", "daily_limit": 50.0, "requires_receipt": True},
]


def get_expense_categories() -> List[Dict[str, Any]]:
    """Get available expense categories."""
    return EXPENSE_CATEGORIES


def check_policy_violations(expense: Dict[str, Any]) -> List[str]:
    """Check for policy violations on an expense."""
    violations = []
    
    category = expense.get("category", "other")
    amount = expense.get("amount", 0)
    receipt_attached = expense.get("receipt_attached", False)
    
    # Find category config
    category_config = next((c for c in EXPENSE_CATEGORIES if c["id"] == category), None)
    
    if category_config:
        # Check daily limit
        if amount > category_config["daily_limit"]:
            violations.append(
                f"Amount ${amount:.2f} exceeds daily limit of ${category_config['daily_limit']:.2f} for {category_config['name']}"
            )
        
        # Check receipt requirement
        if category_config["requires_receipt"] and not receipt_attached:
            violations.append(f"Receipt required for {category_config['name']} expenses")
    
    # General policy checks
    if amount > 1000:
        violations.append("Expenses over $1,000 require manager pre-approval")
    
    return violations
