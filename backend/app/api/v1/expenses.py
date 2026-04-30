"""
Expense Management API Endpoints
Expense submissions, approvals, and reimbursements
Stage 2: Essential Agents
"""
from typing import List, Optional
from datetime import datetime
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
import structlog
import uuid
import os

from app.core.config import settings
from app.core.database import get_db
from app.api.deps import get_current_user, require_permission
from app.models import User
from app.services.approval import ApprovalService

logger = structlog.get_logger()

router = APIRouter(prefix="/expenses", tags=["expenses"])


# In-memory storage for demo (would be database in production)
_expenses_db = {}


# Schemas
class ExpenseItemSchema(BaseModel):
    """Expense line item."""
    description: str
    amount: float
    category: Optional[str] = None


class ExpenseCreateRequest(BaseModel):
    """Request to create an expense."""
    merchant_name: str
    amount: float
    currency: str = "USD"
    category: str
    transaction_date: datetime
    description: Optional[str] = None
    business_purpose: Optional[str] = None
    project_code: Optional[str] = None
    attendees: Optional[List[str]] = None
    items: List[ExpenseItemSchema] = []


class ExpenseUpdateRequest(BaseModel):
    """Request to update an expense."""
    merchant_name: Optional[str] = None
    amount: Optional[float] = None
    category: Optional[str] = None
    transaction_date: Optional[datetime] = None
    description: Optional[str] = None
    business_purpose: Optional[str] = None


class ExpenseResponse(BaseModel):
    """Expense response model."""
    id: str
    employee_id: int
    employee_name: Optional[str] = None
    merchant_name: str
    amount: float
    currency: str
    category: str
    transaction_date: datetime
    description: Optional[str]
    business_purpose: Optional[str]
    status: str
    receipt_attached: bool
    submitted_at: Optional[datetime]
    approved_at: Optional[datetime]
    approved_by: Optional[int]
    reimbursement_amount: Optional[float]
    reimbursement_date: Optional[datetime]
    policy_violations: List[str] = []
    created_at: datetime


class ExpenseListResponse(BaseModel):
    """Expense list with pagination."""
    items: List[ExpenseResponse]
    total: int
    page: int
    page_size: int
    summary: dict


class ExpenseReportRequest(BaseModel):
    """Request to create an expense report."""
    name: str
    description: Optional[str] = None
    expense_ids: List[str]


class ExpenseReportResponse(BaseModel):
    """Expense report response."""
    id: str
    name: str
    employee_id: int
    total_amount: float
    expense_count: int
    status: str
    expenses: List[ExpenseResponse]
    created_at: datetime


# Helper functions
def get_expense_by_id(expense_id: str, user_id: int = None):
    """Get expense from in-memory storage."""
    expense = _expenses_db.get(expense_id)
    if expense and user_id and expense["employee_id"] != user_id:
        return None
    return expense


# Endpoints
@router.post("", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED)
async def create_expense(
    request: ExpenseCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new expense entry.
    """
    expense_id = str(uuid.uuid4())
    
    expense = {
        "id": expense_id,
        "employee_id": current_user.id,
        "employee_name": current_user.full_name if hasattr(current_user, 'full_name') else None,
        "organization_id": current_user.organization_id or 1,
        "merchant_name": request.merchant_name,
        "amount": request.amount,
        "currency": request.currency,
        "category": request.category,
        "transaction_date": request.transaction_date,
        "description": request.description,
        "business_purpose": request.business_purpose,
        "project_code": request.project_code,
        "attendees": request.attendees,
        "items": [item.model_dump() for item in request.items],
        "status": "draft",
        "receipt_attached": False,
        "submitted_at": None,
        "approved_at": None,
        "approved_by": None,
        "reimbursement_amount": None,
        "reimbursement_date": None,
        "policy_violations": [],
        "created_at": datetime.utcnow()
    }
    
    _expenses_db[expense_id] = expense
    
    logger.info(
        "expense_created",
        expense_id=expense_id,
        amount=request.amount,
        category=request.category
    )
    
    return expense


@router.get("", response_model=ExpenseListResponse)
async def list_expenses(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    category: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    my_expenses_only: bool = Query(True),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List expenses with filtering and pagination.
    """
    # Filter expenses
    expenses = list(_expenses_db.values())
    
    if my_expenses_only:
        expenses = [e for e in expenses if e["employee_id"] == current_user.id]
    elif current_user.organization_id:
        expenses = [e for e in expenses if e.get("organization_id") == current_user.organization_id]
    
    if status_filter:
        expenses = [e for e in expenses if e["status"] == status_filter]
    
    if category:
        expenses = [e for e in expenses if e["category"] == category]
    
    if date_from:
        expenses = [e for e in expenses if e["transaction_date"] >= date_from]
    
    if date_to:
        expenses = [e for e in expenses if e["transaction_date"] <= date_to]
    
    # Sort by date
    expenses.sort(key=lambda x: x["created_at"], reverse=True)
    
    # Calculate summary
    total_amount = sum(e["amount"] for e in expenses)
    pending_amount = sum(e["amount"] for e in expenses if e["status"] in ["submitted", "pending"])
    approved_amount = sum(e["amount"] for e in expenses if e["status"] == "approved")
    
    summary = {
        "total_amount": total_amount,
        "pending_amount": pending_amount,
        "approved_amount": approved_amount,
        "expense_count": len(expenses)
    }
    
    # Paginate
    total = len(expenses)
    offset = (page - 1) * page_size
    expenses = expenses[offset:offset + page_size]
    
    return ExpenseListResponse(
        items=expenses,
        total=total,
        page=page,
        page_size=page_size,
        summary=summary
    )


@router.get("/pending-approval", response_model=List[ExpenseResponse])
async def get_pending_approvals(
    current_user: User = Depends(require_permission("expense:approve")),
    db: AsyncSession = Depends(get_db)
):
    """
    Get expenses pending approval (for managers).
    """
    expenses = [
        e for e in _expenses_db.values()
        if e["status"] == "submitted" and
        e.get("organization_id") == (current_user.organization_id or 1) and
        e["employee_id"] != current_user.id
    ]
    
    expenses.sort(key=lambda x: x["submitted_at"] or x["created_at"])
    
    return expenses


@router.get("/categories", response_model=List[dict])
async def get_expense_categories():
    """
    Get available expense categories.
    """
    return [
        {"id": "meals", "name": "Meals & Entertainment", "daily_limit": 75, "requires_receipt": True},
        {"id": "travel", "name": "Travel", "daily_limit": 500, "requires_receipt": True},
        {"id": "supplies", "name": "Office Supplies", "daily_limit": 100, "requires_receipt": True},
        {"id": "software", "name": "Software & Tools", "daily_limit": 100, "requires_receipt": True},
        {"id": "entertainment", "name": "Client Entertainment", "daily_limit": 200, "requires_receipt": True},
        {"id": "transportation", "name": "Local Transportation", "daily_limit": 100, "requires_receipt": False},
        {"id": "communications", "name": "Phone & Internet", "daily_limit": 50, "requires_receipt": True},
        {"id": "other", "name": "Other", "daily_limit": 100, "requires_receipt": True},
    ]


@router.get("/{expense_id}", response_model=ExpenseResponse)
async def get_expense(
    expense_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get expense details by ID.
    """
    expense = _expenses_db.get(expense_id)
    
    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found"
        )
    
    # Check access
    if expense["employee_id"] != current_user.id:
        # Check if user is manager or has approval permission
        if not hasattr(current_user, 'permissions') or 'expense:approve' not in (current_user.permissions or []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
    
    return expense


@router.put("/{expense_id}", response_model=ExpenseResponse)
async def update_expense(
    expense_id: str,
    request: ExpenseUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update an expense (only allowed for draft expenses).
    """
    expense = get_expense_by_id(expense_id, current_user.id)
    
    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found"
        )
    
    if expense["status"] != "draft":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only draft expenses can be modified"
        )
    
    # Update fields
    update_data = request.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        expense[field] = value
    
    _expenses_db[expense_id] = expense
    
    logger.info("expense_updated", expense_id=expense_id)
    
    return expense


@router.post("/{expense_id}/submit")
async def submit_expense(
    expense_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Submit an expense for approval.
    """
    expense = get_expense_by_id(expense_id, current_user.id)
    
    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found"
        )
    
    if expense["status"] != "draft":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only draft expenses can be submitted"
        )
    
    # Check policy compliance
    violations = _check_expense_policy(expense)
    expense["policy_violations"] = violations
    
    expense["status"] = "submitted"
    expense["submitted_at"] = datetime.utcnow()
    
    _expenses_db[expense_id] = expense
    
    logger.info(
        "expense_submitted",
        expense_id=expense_id,
        amount=expense["amount"],
        violations=len(violations)
    )
    
    return {
        "message": "Expense submitted for approval",
        "expense_id": expense_id,
        "policy_violations": violations
    }


@router.post("/{expense_id}/approve")
async def approve_expense(
    expense_id: str,
    notes: Optional[str] = Query(None),
    current_user: User = Depends(require_permission("expense:approve")),
    db: AsyncSession = Depends(get_db)
):
    """
    Approve an expense.
    """
    expense = _expenses_db.get(expense_id)
    
    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found"
        )
    
    if expense["status"] != "submitted":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only submitted expenses can be approved"
        )
    
    # Can't approve own expenses
    if expense["employee_id"] == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot approve your own expenses"
        )
    
    expense["status"] = "approved"
    expense["approved_at"] = datetime.utcnow()
    expense["approved_by"] = current_user.id
    expense["reimbursement_amount"] = expense["amount"]
    expense["approval_notes"] = notes
    
    _expenses_db[expense_id] = expense
    
    logger.info(
        "expense_approved",
        expense_id=expense_id,
        approved_by=current_user.id
    )
    
    return {
        "message": "Expense approved",
        "expense_id": expense_id,
        "reimbursement_amount": expense["amount"]
    }


@router.post("/{expense_id}/reject")
async def reject_expense(
    expense_id: str,
    reason: str = Query(..., description="Rejection reason"),
    current_user: User = Depends(require_permission("expense:approve")),
    db: AsyncSession = Depends(get_db)
):
    """
    Reject an expense.
    """
    expense = _expenses_db.get(expense_id)
    
    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found"
        )
    
    if expense["status"] != "submitted":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only submitted expenses can be rejected"
        )
    
    expense["status"] = "rejected"
    expense["rejection_reason"] = reason
    expense["rejected_by"] = current_user.id
    expense["rejected_at"] = datetime.utcnow()
    
    _expenses_db[expense_id] = expense
    
    logger.info(
        "expense_rejected",
        expense_id=expense_id,
        rejected_by=current_user.id
    )
    
    return {
        "message": "Expense rejected",
        "expense_id": expense_id,
        "reason": reason
    }


@router.post("/{expense_id}/attach-receipt")
async def attach_receipt(
    expense_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Attach a receipt to an expense and process with OCR.
    """
    expense = get_expense_by_id(expense_id, current_user.id)
    
    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found"
        )
    
    # Save receipt
    storage_path = os.path.join(
        settings.local_storage_path,
        str(current_user.organization_id or 1),
        "receipts"
    )
    os.makedirs(storage_path, exist_ok=True)
    
    file_ext = os.path.splitext(file.filename or "")[1]
    receipt_filename = f"{expense_id}{file_ext}"
    receipt_path = os.path.join(storage_path, receipt_filename)
    
    content = await file.read()
    with open(receipt_path, "wb") as f:
        f.write(content)
    
    expense["receipt_attached"] = True
    expense["receipt_path"] = receipt_path
    
    _expenses_db[expense_id] = expense
    
    logger.info(
        "receipt_attached",
        expense_id=expense_id,
        filename=file.filename
    )
    
    return {
        "message": "Receipt attached successfully",
        "expense_id": expense_id,
        "receipt_filename": receipt_filename
    }


@router.delete("/{expense_id}")
async def delete_expense(
    expense_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete an expense (only allowed for draft expenses).
    """
    expense = get_expense_by_id(expense_id, current_user.id)
    
    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found"
        )
    
    if expense["status"] not in ["draft", "rejected"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only draft or rejected expenses can be deleted"
        )
    
    del _expenses_db[expense_id]
    
    logger.info("expense_deleted", expense_id=expense_id)
    
    return {"message": "Expense deleted", "expense_id": expense_id}


# Helper functions
def _check_expense_policy(expense: dict) -> List[str]:
    """Check expense against company policies."""
    violations = []
    amount = expense["amount"]
    category = expense["category"]
    
    # Meal policy
    if category == "meals":
        if amount > 75:
            violations.append(f"Meal expense ${amount:.2f} exceeds daily limit of $75")
        if amount > 50 and not expense.get("attendees"):
            violations.append("Attendee list required for meals over $50")
    
    # Entertainment policy
    if category == "entertainment":
        if amount > 200:
            violations.append(f"Entertainment expense ${amount:.2f} exceeds limit of $200")
        if not expense.get("business_purpose"):
            violations.append("Business purpose required for entertainment expenses")
    
    # Travel policy
    if category == "travel" and amount > 500:
        violations.append(f"Travel expense ${amount:.2f} may require pre-approval")
    
    return violations



