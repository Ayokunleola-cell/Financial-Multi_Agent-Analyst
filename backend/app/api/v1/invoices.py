"""
Invoice Management API Endpoints
Invoice CRUD operations and processing
Stage 2: Essential Agents
"""
from typing import List, Optional
from datetime import datetime
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
import structlog

from app.core.database import get_db
from app.api.deps import get_current_user, require_permission, get_current_active_user
from app.models import Invoice, User, InvoiceStatus, Vendor

logger = structlog.get_logger()

router = APIRouter(prefix="/invoices", tags=["invoices"])


# Schemas
class LineItemSchema(BaseModel):
    """Invoice line item."""
    description: str
    quantity: float = 1
    unit_price: float
    amount: Optional[float] = None


class InvoiceCreateRequest(BaseModel):
    """Request to create an invoice."""
    invoice_number: str
    vendor_id: Optional[int] = None
    vendor_name: Optional[str] = None
    invoice_date: datetime
    due_date: Optional[datetime] = None
    subtotal: float
    tax_amount: float = 0
    total_amount: float
    currency: str = "USD"
    payment_terms: Optional[str] = None
    po_number: Optional[str] = None
    line_items: List[LineItemSchema] = []
    notes: Optional[str] = None


class InvoiceUpdateRequest(BaseModel):
    """Request to update an invoice."""
    invoice_number: Optional[str] = None
    vendor_id: Optional[int] = None
    invoice_date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    subtotal: Optional[float] = None
    tax_amount: Optional[float] = None
    total_amount: Optional[float] = None
    payment_terms: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None


class InvoiceResponse(BaseModel):
    """Invoice response model."""
    id: int
    invoice_number: str
    vendor_id: Optional[int]
    vendor_name: Optional[str]
    invoice_date: datetime
    due_date: Optional[datetime]
    subtotal: float
    tax_amount: float
    total_amount: float
    currency: str
    status: str
    payment_terms: Optional[str]
    po_number: Optional[str]
    paid_amount: float
    balance_due: float
    line_items: Optional[List[dict]]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class InvoiceListResponse(BaseModel):
    """Invoice list with pagination."""
    items: List[InvoiceResponse]
    total: int
    page: int
    page_size: int
    summary: dict


class InvoiceSummary(BaseModel):
    """Invoice summary statistics."""
    total_invoices: int
    total_amount: float
    total_paid: float
    total_outstanding: float
    overdue_count: int
    overdue_amount: float


# Endpoints
@router.post("", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
async def create_invoice(
    request: InvoiceCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new invoice.
    """
    organization_id = current_user.organization_id or 1
    
    # Calculate line items if not provided
    line_items_data = []
    for item in request.line_items:
        amount = item.amount or (item.quantity * item.unit_price)
        line_items_data.append({
            "description": item.description,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "amount": amount
        })
    
    invoice = Invoice(
        organization_id=organization_id,
        invoice_number=request.invoice_number,
        vendor_id=request.vendor_id,
        vendor_name=request.vendor_name,
        invoice_date=request.invoice_date,
        due_date=request.due_date,
        subtotal=Decimal(str(request.subtotal)),
        tax_amount=Decimal(str(request.tax_amount)),
        total_amount=Decimal(str(request.total_amount)),
        currency=request.currency,
        payment_terms=request.payment_terms,
        po_number=request.po_number,
        line_items=line_items_data,
        notes=request.notes,
        status=InvoiceStatus.PENDING,
        paid_amount=Decimal("0"),
        balance_due=Decimal(str(request.total_amount)),
        created_by=current_user.id,
        created_at=datetime.utcnow()
    )
    
    db.add(invoice)
    await db.commit()
    await db.refresh(invoice)
    
    logger.info(
        "invoice_created",
        invoice_id=invoice.id,
        invoice_number=invoice.invoice_number,
        amount=float(invoice.total_amount)
    )
    
    return invoice


@router.get("", response_model=InvoiceListResponse)
async def list_invoices(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    vendor_id: Optional[int] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    overdue_only: bool = Query(False),
    search: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List invoices with filtering and pagination.
    """
    query = select(Invoice)
    
    # Filter by organization
    if current_user.organization_id:
        query = query.where(Invoice.organization_id == current_user.organization_id)
    
    # Apply filters
    if status_filter:
        query = query.where(Invoice.status == status_filter)
    
    if vendor_id:
        query = query.where(Invoice.vendor_id == vendor_id)
    
    if date_from:
        query = query.where(Invoice.invoice_date >= date_from)
    
    if date_to:
        query = query.where(Invoice.invoice_date <= date_to)
    
    if overdue_only:
        query = query.where(
            and_(
                Invoice.due_date < datetime.utcnow(),
                Invoice.status.in_([InvoiceStatus.PENDING, InvoiceStatus.APPROVED])
            )
        )
    
    if search:
        query = query.where(
            Invoice.invoice_number.ilike(f"%{search}%") |
            Invoice.vendor_name.ilike(f"%{search}%")
        )
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get summary statistics
    summary_query = select(
        func.sum(Invoice.total_amount),
        func.sum(Invoice.paid_amount),
        func.sum(Invoice.balance_due)
    )
    if current_user.organization_id:
        summary_query = summary_query.where(Invoice.organization_id == current_user.organization_id)
    
    summary_result = await db.execute(summary_query)
    summary_row = summary_result.one_or_none()
    
    summary = {
        "total_amount": float(summary_row[0] or 0) if summary_row else 0,
        "total_paid": float(summary_row[1] or 0) if summary_row else 0,
        "total_outstanding": float(summary_row[2] or 0) if summary_row else 0
    }
    
    # Apply pagination
    offset = (page - 1) * page_size
    query = query.order_by(Invoice.created_at.desc()).offset(offset).limit(page_size)
    
    result = await db.execute(query)
    invoices = list(result.scalars().all())
    
    return InvoiceListResponse(
        items=invoices,
        total=total,
        page=page,
        page_size=page_size,
        summary=summary
    )


@router.get("/summary", response_model=InvoiceSummary)
async def get_invoice_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get invoice summary statistics.
    """
    org_filter = Invoice.organization_id == current_user.organization_id if current_user.organization_id else True
    
    # Total invoices
    total_result = await db.execute(
        select(func.count(Invoice.id)).where(org_filter)
    )
    total_invoices = total_result.scalar() or 0
    
    # Amounts
    amounts_result = await db.execute(
        select(
            func.sum(Invoice.total_amount),
            func.sum(Invoice.paid_amount)
        ).where(org_filter)
    )
    amounts_row = amounts_result.one_or_none()
    total_amount = float(amounts_row[0] or 0) if amounts_row else 0
    total_paid = float(amounts_row[1] or 0) if amounts_row else 0
    
    # Overdue
    overdue_result = await db.execute(
        select(
            func.count(Invoice.id),
            func.sum(Invoice.balance_due)
        ).where(
            and_(
                org_filter,
                Invoice.due_date < datetime.utcnow(),
                Invoice.status.in_([InvoiceStatus.PENDING, InvoiceStatus.APPROVED])
            )
        )
    )
    overdue_row = overdue_result.one_or_none()
    overdue_count = overdue_row[0] or 0 if overdue_row else 0
    overdue_amount = float(overdue_row[1] or 0) if overdue_row else 0
    
    return InvoiceSummary(
        total_invoices=total_invoices,
        total_amount=total_amount,
        total_paid=total_paid,
        total_outstanding=total_amount - total_paid,
        overdue_count=overdue_count,
        overdue_amount=overdue_amount
    )


@router.get("/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get invoice details by ID.
    """
    result = await db.execute(
        select(Invoice).where(Invoice.id == invoice_id)
    )
    invoice = result.scalar_one_or_none()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    
    # Check organization access
    if current_user.organization_id and invoice.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return invoice


@router.put("/{invoice_id}", response_model=InvoiceResponse)
async def update_invoice(
    invoice_id: int,
    request: InvoiceUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update an invoice.
    """
    result = await db.execute(
        select(Invoice).where(Invoice.id == invoice_id)
    )
    invoice = result.scalar_one_or_none()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    
    # Check organization access
    if current_user.organization_id and invoice.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Update fields
    update_data = request.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field in ["subtotal", "tax_amount", "total_amount"]:
            value = Decimal(str(value)) if value is not None else None
        if field == "status":
            value = InvoiceStatus(value)
        setattr(invoice, field, value)
    
    invoice.updated_at = datetime.utcnow()
    
    # Recalculate balance if total changed
    if "total_amount" in update_data:
        invoice.balance_due = invoice.total_amount - invoice.paid_amount
    
    await db.commit()
    await db.refresh(invoice)
    
    logger.info("invoice_updated", invoice_id=invoice_id, user_id=current_user.id)
    
    return invoice


@router.post("/{invoice_id}/approve")
async def approve_invoice(
    invoice_id: int,
    current_user: User = Depends(require_permission("invoice:approve")),
    db: AsyncSession = Depends(get_db)
):
    """
    Approve an invoice for payment.
    """
    result = await db.execute(
        select(Invoice).where(Invoice.id == invoice_id)
    )
    invoice = result.scalar_one_or_none()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    
    if invoice.status != InvoiceStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invoice cannot be approved. Current status: {invoice.status.value}"
        )
    
    invoice.status = InvoiceStatus.APPROVED
    invoice.approved_by = current_user.id
    invoice.approved_at = datetime.utcnow()
    invoice.updated_at = datetime.utcnow()
    
    await db.commit()
    
    logger.info(
        "invoice_approved",
        invoice_id=invoice_id,
        approved_by=current_user.id
    )
    
    return {"message": "Invoice approved", "invoice_id": invoice_id}


@router.post("/{invoice_id}/reject")
async def reject_invoice(
    invoice_id: int,
    reason: str = Query(..., description="Rejection reason"),
    current_user: User = Depends(require_permission("invoice:approve")),
    db: AsyncSession = Depends(get_db)
):
    """
    Reject an invoice.
    """
    result = await db.execute(
        select(Invoice).where(Invoice.id == invoice_id)
    )
    invoice = result.scalar_one_or_none()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    
    invoice.status = InvoiceStatus.REJECTED
    invoice.rejection_reason = reason
    invoice.updated_at = datetime.utcnow()
    
    await db.commit()
    
    logger.info(
        "invoice_rejected",
        invoice_id=invoice_id,
        rejected_by=current_user.id,
        reason=reason
    )
    
    return {"message": "Invoice rejected", "invoice_id": invoice_id, "reason": reason}


@router.post("/{invoice_id}/record-payment")
async def record_payment(
    invoice_id: int,
    amount: float = Query(..., gt=0, description="Payment amount"),
    payment_date: Optional[datetime] = Query(None),
    payment_method: Optional[str] = Query(None),
    reference: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Record a payment against an invoice.
    """
    result = await db.execute(
        select(Invoice).where(Invoice.id == invoice_id)
    )
    invoice = result.scalar_one_or_none()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    
    # Check organization access
    if current_user.organization_id and invoice.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    payment_decimal = Decimal(str(amount))
    
    # Update payment tracking
    invoice.paid_amount += payment_decimal
    invoice.balance_due = invoice.total_amount - invoice.paid_amount
    invoice.updated_at = datetime.utcnow()
    
    # Update status
    if invoice.balance_due <= 0:
        invoice.status = InvoiceStatus.PAID
        invoice.paid_at = payment_date or datetime.utcnow()
    elif invoice.paid_amount > 0:
        invoice.status = InvoiceStatus.PARTIALLY_PAID
    
    await db.commit()
    
    logger.info(
        "payment_recorded",
        invoice_id=invoice_id,
        amount=amount,
        new_balance=float(invoice.balance_due)
    )
    
    return {
        "message": "Payment recorded",
        "invoice_id": invoice_id,
        "payment_amount": amount,
        "total_paid": float(invoice.paid_amount),
        "balance_due": float(invoice.balance_due),
        "status": invoice.status.value
    }


@router.delete("/{invoice_id}")
async def delete_invoice(
    invoice_id: int,
    current_user: User = Depends(require_permission("invoice:delete")),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete an invoice.
    """
    result = await db.execute(
        select(Invoice).where(Invoice.id == invoice_id)
    )
    invoice = result.scalar_one_or_none()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    
    # Don't allow deletion of paid invoices
    if invoice.status == InvoiceStatus.PAID:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete paid invoices"
        )
    
    await db.delete(invoice)
    await db.commit()
    
    return {"message": "Invoice deleted", "invoice_id": invoice_id}


from fastapi import File, UploadFile, Form
import uuid
from app.agents.financial.invoice_processing import InvoiceProcessingAgent
from app.agents.state import create_initial_state

@router.post("/process")
async def process_invoice(
    file: UploadFile = File(...),
    organization_id: int = Form(1),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Upload and process an invoice PDF/Image.
    Triggers the InvoiceProcessingAgent.
    """
    try:
        contents = await file.read()
        file_type = file.filename.split('.')[-1]
        
        # Initialize Agent
        agent = InvoiceProcessingAgent()
        
        # Create State
        execution_id = str(uuid.uuid4())
        
        input_data = {
            "document_bytes": contents,
            "document_name": file.filename,
            "file_type": file_type
        }
        
        state = create_initial_state(input_data=input_data)
        state["execution_id"] = execution_id
        state["user_id"] = str(current_user.id)
        state["organization_id"] = current_user.organization_id or organization_id
        state["db_session"] = db  # Pass DB session to agent
        
        # Run asynchronously (background task would be better but simple await for now)
        # Note: In a real app, use BackgroundTasks
        result_state = await agent.execute(state)
        
        return {
            "execution_id": execution_id,
            "status": "completed",
            "invoice_data": result_state.get("output_data", {})
        }

    except Exception as e:
        logger.error("invoice_processing_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))
