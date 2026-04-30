"""
Database Repository Layer for Stage 2 Components
Provides database persistence for invoices, expenses, documents, and review items.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import select, update, delete, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
import structlog

from app.models import (
    Invoice, Document, User, Organization,
    ProcessingStatus, ApprovalStatus, InvoiceStatus, DocumentType
)
from app.core.database import AsyncSessionLocal

logger = structlog.get_logger()


class InvoiceRepository:
    """Repository for invoice database operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, invoice_data: Dict[str, Any], user_id: int, org_id: Optional[int] = None) -> Invoice:
        """Create a new invoice."""
        invoice = Invoice(
            organization_id=org_id,
            invoice_number=invoice_data.get("invoice_number"),
            vendor_id=invoice_data.get("vendor_id"),
            vendor_name=invoice_data.get("vendor_name"),
            invoice_date=invoice_data.get("invoice_date", datetime.utcnow()),
            due_date=invoice_data.get("due_date"),
            payment_terms=invoice_data.get("payment_terms"),
            notes=invoice_data.get("notes"),
            subtotal=invoice_data.get("subtotal", 0),
            tax_amount=invoice_data.get("tax_amount", 0),
            total_amount=invoice_data.get("total_amount", 0),
            currency=invoice_data.get("currency", "USD"),
            paid_amount=0,
            balance_due=invoice_data.get("total_amount", 0),
            line_items=invoice_data.get("line_items", []),
            po_number=invoice_data.get("po_number"),
            document_id=invoice_data.get("document_id"),
            status=InvoiceStatus.PENDING,
            approval_status=ApprovalStatus.PENDING,
            created_by=user_id,
        )
        self.db.add(invoice)
        await self.db.commit()
        await self.db.refresh(invoice)
        logger.info("invoice_created", invoice_id=invoice.id, invoice_number=invoice.invoice_number)
        return invoice
    
    async def get_by_id(self, invoice_id: int, org_id: Optional[int] = None) -> Optional[Invoice]:
        """Get invoice by ID."""
        query = select(Invoice).where(Invoice.id == invoice_id)
        if org_id:
            query = query.where(Invoice.organization_id == org_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_by_number(self, invoice_number: str, org_id: Optional[int] = None) -> Optional[Invoice]:
        """Get invoice by invoice number."""
        query = select(Invoice).where(Invoice.invoice_number == invoice_number)
        if org_id:
            query = query.where(Invoice.organization_id == org_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def list_invoices(
        self,
        org_id: Optional[int] = None,
        status: Optional[str] = None,
        vendor_id: Optional[int] = None,
        overdue_only: bool = False,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[List[Invoice], int]:
        """List invoices with filters and pagination."""
        query = select(Invoice)
        count_query = select(func.count(Invoice.id))
        
        if org_id:
            query = query.where(Invoice.organization_id == org_id)
            count_query = count_query.where(Invoice.organization_id == org_id)
        
        if status:
            query = query.where(Invoice.status == status)
            count_query = count_query.where(Invoice.status == status)
        
        if vendor_id:
            query = query.where(Invoice.vendor_id == vendor_id)
            count_query = count_query.where(Invoice.vendor_id == vendor_id)
        
        if overdue_only:
            query = query.where(
                and_(
                    Invoice.due_date < datetime.utcnow(),
                    Invoice.status.notin_([InvoiceStatus.PAID, InvoiceStatus.CANCELLED])
                )
            )
            count_query = count_query.where(
                and_(
                    Invoice.due_date < datetime.utcnow(),
                    Invoice.status.notin_([InvoiceStatus.PAID, InvoiceStatus.CANCELLED])
                )
            )
        
        if search:
            search_filter = or_(
                Invoice.invoice_number.ilike(f"%{search}%"),
                Invoice.vendor_name.ilike(f"%{search}%"),
                Invoice.po_number.ilike(f"%{search}%"),
            )
            query = query.where(search_filter)
            count_query = count_query.where(search_filter)
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0
        
        # Apply pagination
        query = query.order_by(Invoice.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        
        result = await self.db.execute(query)
        invoices = list(result.scalars().all())
        
        return invoices, total
    
    async def update(self, invoice_id: int, update_data: Dict[str, Any]) -> Optional[Invoice]:
        """Update an invoice."""
        invoice = await self.get_by_id(invoice_id)
        if not invoice:
            return None
        
        for key, value in update_data.items():
            if hasattr(invoice, key) and value is not None:
                setattr(invoice, key, value)
        
        invoice.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(invoice)
        return invoice
    
    async def approve(self, invoice_id: int, user_id: int) -> Optional[Invoice]:
        """Approve an invoice."""
        invoice = await self.get_by_id(invoice_id)
        if not invoice:
            return None
        
        invoice.status = InvoiceStatus.APPROVED
        invoice.approval_status = ApprovalStatus.APPROVED
        invoice.approved_by = user_id
        invoice.approved_at = datetime.utcnow()
        invoice.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(invoice)
        logger.info("invoice_approved", invoice_id=invoice_id, approved_by=user_id)
        return invoice
    
    async def reject(self, invoice_id: int, user_id: int, reason: str) -> Optional[Invoice]:
        """Reject an invoice."""
        invoice = await self.get_by_id(invoice_id)
        if not invoice:
            return None
        
        invoice.status = InvoiceStatus.REJECTED
        invoice.approval_status = ApprovalStatus.REJECTED
        invoice.approved_by = user_id
        invoice.approved_at = datetime.utcnow()
        invoice.rejection_reason = reason
        invoice.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(invoice)
        logger.info("invoice_rejected", invoice_id=invoice_id, rejected_by=user_id)
        return invoice
    
    async def record_payment(
        self, invoice_id: int, amount: float, payment_date: Optional[datetime] = None
    ) -> Optional[Invoice]:
        """Record a payment against an invoice."""
        invoice = await self.get_by_id(invoice_id)
        if not invoice:
            return None
        
        invoice.paid_amount = float(invoice.paid_amount or 0) + amount
        invoice.balance_due = float(invoice.total_amount) - float(invoice.paid_amount)
        invoice.paid_at = payment_date or datetime.utcnow()
        
        if invoice.balance_due <= 0:
            invoice.status = InvoiceStatus.PAID
        else:
            invoice.status = InvoiceStatus.PARTIALLY_PAID
        
        invoice.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(invoice)
        logger.info("invoice_payment_recorded", invoice_id=invoice_id, amount=amount)
        return invoice
    
    async def get_summary(self, org_id: Optional[int] = None) -> Dict[str, Any]:
        """Get invoice summary statistics."""
        base_query = select(Invoice)
        if org_id:
            base_query = base_query.where(Invoice.organization_id == org_id)
        
        # Total count and amount
        total_result = await self.db.execute(
            select(func.count(Invoice.id), func.sum(Invoice.total_amount))
            .where(Invoice.organization_id == org_id if org_id else True)
        )
        total_row = total_result.one()
        total_count = total_row[0] or 0
        total_amount = float(total_row[1] or 0)
        
        # Paid amount
        paid_result = await self.db.execute(
            select(func.sum(Invoice.paid_amount))
            .where(Invoice.organization_id == org_id if org_id else True)
        )
        total_paid = float(paid_result.scalar() or 0)
        
        # Overdue
        overdue_result = await self.db.execute(
            select(func.count(Invoice.id), func.sum(Invoice.balance_due))
            .where(
                and_(
                    Invoice.organization_id == org_id if org_id else True,
                    Invoice.due_date < datetime.utcnow(),
                    Invoice.status.notin_([InvoiceStatus.PAID, InvoiceStatus.CANCELLED])
                )
            )
        )
        overdue_row = overdue_result.one()
        
        return {
            "total_invoices": total_count,
            "total_amount": total_amount,
            "total_paid": total_paid,
            "total_outstanding": total_amount - total_paid,
            "overdue_count": overdue_row[0] or 0,
            "overdue_amount": float(overdue_row[1] or 0),
        }
    
    async def delete(self, invoice_id: int) -> bool:
        """Delete an invoice."""
        result = await self.db.execute(
            delete(Invoice).where(Invoice.id == invoice_id)
        )
        await self.db.commit()
        return result.rowcount > 0


class DocumentRepository:
    """Repository for document database operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, doc_data: Dict[str, Any], user_id: int, org_id: Optional[int] = None) -> Document:
        """Create a new document record."""
        import uuid
        
        document = Document(
            document_id=str(uuid.uuid4()),
            organization_id=org_id,
            uploaded_by=user_id,
            filename=doc_data.get("filename"),
            original_filename=doc_data.get("original_filename"),
            file_type=doc_data.get("file_type"),
            file_size=doc_data.get("file_size", 0),
            mime_type=doc_data.get("mime_type"),
            storage_path=doc_data.get("storage_path"),
            file_path=doc_data.get("file_path"),
            document_type=doc_data.get("document_type", DocumentType.OTHER),
            category=doc_data.get("category"),
            processing_status=ProcessingStatus.PENDING,
            document_metadata=doc_data.get("metadata", {}),
        )
        self.db.add(document)
        await self.db.commit()
        await self.db.refresh(document)
        logger.info("document_created", document_id=document.document_id, filename=document.filename)
        return document
    
    async def get_by_id(self, doc_id: int, org_id: Optional[int] = None) -> Optional[Document]:
        """Get document by ID."""
        query = select(Document).where(Document.id == doc_id)
        if org_id:
            query = query.where(Document.organization_id == org_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_by_uuid(self, document_uuid: str, org_id: Optional[int] = None) -> Optional[Document]:
        """Get document by UUID."""
        query = select(Document).where(Document.document_id == document_uuid)
        if org_id:
            query = query.where(Document.organization_id == org_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def list_documents(
        self,
        org_id: Optional[int] = None,
        document_type: Optional[str] = None,
        status: Optional[str] = None,
        category: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[List[Document], int]:
        """List documents with filters and pagination."""
        query = select(Document)
        count_query = select(func.count(Document.id))
        
        if org_id:
            query = query.where(Document.organization_id == org_id)
            count_query = count_query.where(Document.organization_id == org_id)
        
        if document_type:
            query = query.where(Document.document_type == document_type)
            count_query = count_query.where(Document.document_type == document_type)
        
        if status:
            query = query.where(Document.processing_status == status)
            count_query = count_query.where(Document.processing_status == status)
        
        if category:
            query = query.where(Document.category == category)
            count_query = count_query.where(Document.category == category)
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0
        
        # Apply pagination
        query = query.order_by(Document.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        
        result = await self.db.execute(query)
        documents = list(result.scalars().all())
        
        return documents, total
    
    async def update(self, doc_id: int, update_data: Dict[str, Any]) -> Optional[Document]:
        """Update a document."""
        document = await self.get_by_id(doc_id)
        if not document:
            return None
        
        for key, value in update_data.items():
            if hasattr(document, key) and value is not None:
                setattr(document, key, value)
        
        await self.db.commit()
        await self.db.refresh(document)
        return document
    
    async def update_processing_status(
        self,
        doc_id: int,
        status: ProcessingStatus,
        extracted_text: Optional[str] = None,
        extracted_data: Optional[Dict] = None,
        error: Optional[str] = None,
    ) -> Optional[Document]:
        """Update document processing status."""
        document = await self.get_by_id(doc_id)
        if not document:
            return None
        
        document.processing_status = status
        if status == ProcessingStatus.COMPLETED:
            document.processed_at = datetime.utcnow()
            document.ocr_completed = True
        
        if extracted_text:
            document.extracted_text = extracted_text
        if extracted_data:
            document.extracted_data = extracted_data
        if error:
            document.processing_error = error
        
        await self.db.commit()
        await self.db.refresh(document)
        logger.info("document_processing_updated", doc_id=doc_id, status=status.value)
        return document
    
    async def delete(self, doc_id: int) -> bool:
        """Delete a document."""
        result = await self.db.execute(
            delete(Document).where(Document.id == doc_id)
        )
        await self.db.commit()
        return result.rowcount > 0


# Factory functions to create repositories with database sessions
def create_invoice_repository(db: AsyncSession) -> InvoiceRepository:
    """Create invoice repository with provided database session."""
    return InvoiceRepository(db)


def create_document_repository(db: AsyncSession) -> DocumentRepository:
    """Create document repository with provided database session."""
    return DocumentRepository(db)


# Context manager for repository with session management
class RepositorySession:
    """Context manager for using repositories with automatic session management."""
    
    def __init__(self):
        self.session = None
    
    async def __aenter__(self):
        self.session = AsyncSessionLocal()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            if exc_type:
                await self.session.rollback()
            await self.session.close()
    
    def invoice_repo(self) -> InvoiceRepository:
        return InvoiceRepository(self.session)
    
    def document_repo(self) -> DocumentRepository:
        return DocumentRepository(self.session)
