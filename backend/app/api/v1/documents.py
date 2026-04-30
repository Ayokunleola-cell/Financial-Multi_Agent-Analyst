"""
Document Management API Endpoints
Document upload, processing, and management
Stage 2: Essential Agents
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
import structlog
import uuid
import os

from app.core.config import settings
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models import Document, User, DocumentType, ProcessingStatus
from app.services.ocr import OCRService
from app.services.extraction import ExtractionService
from app.agents.registry import AgentRegistry

logger = structlog.get_logger()

router = APIRouter(prefix="/documents", tags=["documents"])


# Schemas
class DocumentResponse(BaseModel):
    """Document response model."""
    id: int
    filename: str
    document_type: str
    file_size: int
    status: str
    processing_status: Optional[str]
    extracted_data: Optional[dict]
    created_at: datetime
    processed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """List of documents with pagination."""
    items: List[DocumentResponse]
    total: int
    page: int
    page_size: int


class ProcessDocumentRequest(BaseModel):
    """Request to process a document with an agent."""
    agent_name: str = Field(..., description="Agent to use for processing")
    options: Optional[dict] = Field(default={}, description="Processing options")


class ProcessDocumentResponse(BaseModel):
    """Response from document processing."""
    document_id: int
    agent_name: str
    execution_id: str
    status: str
    result: Optional[dict]


# Helper functions
async def save_upload_file(upload_file: UploadFile, organization_id: int) -> tuple:
    """Save uploaded file to storage and return path and size."""
    # Create storage directory
    storage_path = os.path.join(settings.local_storage_path, str(organization_id), "documents")
    os.makedirs(storage_path, exist_ok=True)
    
    # Generate unique filename
    file_ext = os.path.splitext(upload_file.filename)[1] if upload_file.filename else ""
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(storage_path, unique_filename)
    
    # Save file
    content = await upload_file.read()
    file_size = len(content)
    
    with open(file_path, "wb") as f:
        f.write(content)
    
    return file_path, file_size


def detect_document_type(filename: str, content_type: str = None) -> DocumentType:
    """Detect document type from filename or content type."""
    ext = os.path.splitext(filename)[1].lower() if filename else ""
    
    type_mapping = {
        ".pdf": DocumentType.PDF,
        ".png": DocumentType.IMAGE,
        ".jpg": DocumentType.IMAGE,
        ".jpeg": DocumentType.IMAGE,
        ".csv": DocumentType.CSV,
        ".xlsx": DocumentType.SPREADSHEET,
        ".xls": DocumentType.SPREADSHEET,
    }
    
    return type_mapping.get(ext, DocumentType.OTHER)


# Endpoints
@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    document_category: str = Form(default="general"),
    process_immediately: bool = Form(default=False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload a document for processing.
    
    Supports: PDF, PNG, JPG, JPEG, CSV, XLSX, XLS
    """
    # Validate file type
    if file.filename:
        ext = os.path.splitext(file.filename)[1].lower().replace(".", "")
        if ext not in settings.supported_document_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file type: {ext}. Supported types: {settings.supported_document_types}"
            )
    
    # Validate file size
    content = await file.read()
    await file.seek(0)  # Reset for saving
    
    file_size_mb = len(content) / (1024 * 1024)
    if file_size_mb > settings.max_document_size_mb:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large: {file_size_mb:.1f}MB. Maximum size: {settings.max_document_size_mb}MB"
        )
    
    # Save file
    organization_id = current_user.organization_id or settings.default_tenant_id
    file_path, file_size = await save_upload_file(file, organization_id)
    
    # Detect document type
    doc_type = detect_document_type(file.filename or "", file.content_type)
    
    # Create document record
    document = Document(
        organization_id=organization_id,
        filename=file.filename or "unknown",
        original_filename=file.filename,
        file_path=file_path,
        file_size=file_size,
        mime_type=file.content_type,
        document_type=doc_type,
        category=document_category,
        processing_status=ProcessingStatus.PENDING,
        uploaded_by=current_user.id,
        created_at=datetime.utcnow()
    )
    
    db.add(document)
    await db.commit()
    await db.refresh(document)
    
    logger.info(
        "document_uploaded",
        document_id=document.id,
        filename=file.filename,
        size=file_size,
        user_id=current_user.id
    )
    
    # Process immediately if requested
    if process_immediately:
        # Determine agent based on category
        agent_mapping = {
            "invoice": "InvoiceProcessingAgent",
            "receipt": "ExpenseManagementAgent",
            "expense": "ExpenseManagementAgent",
            "bank_statement": "BankReconciliationAgent",
        }
        
        agent_name = agent_mapping.get(document_category, "InvoiceProcessingAgent")
        
        # Queue processing (would use Celery in production)
        document.processing_status = ProcessingStatus.PROCESSING
        await db.commit()
    
    return document


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    document_type: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List documents with pagination and filtering.
    """
    query = select(Document)
    
    # Filter by organization
    if current_user.organization_id:
        query = query.where(Document.organization_id == current_user.organization_id)
    
    # Apply filters
    if document_type:
        query = query.where(Document.document_type == document_type)
    
    if category:
        query = query.where(Document.category == category)
    
    if status:
        query = query.where(Document.processing_status == status)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Apply pagination
    offset = (page - 1) * page_size
    query = query.order_by(Document.created_at.desc()).offset(offset).limit(page_size)
    
    result = await db.execute(query)
    documents = list(result.scalars().all())
    
    return DocumentListResponse(
        items=documents,
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get document details by ID.
    """
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Check organization access
    if current_user.organization_id and document.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return document


@router.post("/{document_id}/process", response_model=ProcessDocumentResponse)
async def process_document(
    document_id: int,
    request: ProcessDocumentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Process a document with a specific agent.
    """
    # Get document
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Check organization access
    if current_user.organization_id and document.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Get agent
    agent_class = AgentRegistry.get(request.agent_name)
    if not agent_class:
        available = [a.__name__ for a in AgentRegistry.list_agents()]
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Agent '{request.agent_name}' not found. Available: {available}"
        )
    
    # Update document status
    document.processing_status = ProcessingStatus.PROCESSING
    await db.commit()
    
    # Create agent and execute
    try:
        from app.agents.state import create_initial_state
        
        agent = agent_class()
        
        # Create state
        state = create_initial_state(
            input_data={
                "document_path": document.file_path,
                "file_type": document.document_type.value if document.document_type else "pdf",
                **request.options
            },
            organization_id=document.organization_id,
            user_id=current_user.id
        )
        state["agent_name"] = request.agent_name
        
        # Execute agent
        result_state = await agent.run(state)
        
        # Update document with results
        document.processing_status = ProcessingStatus.COMPLETED
        document.extracted_data = result_state.get("output_data", {})
        document.processed_at = datetime.utcnow()
        await db.commit()
        
        logger.info(
            "document_processed",
            document_id=document_id,
            agent=request.agent_name,
            execution_id=result_state.get("execution_id")
        )
        
        return ProcessDocumentResponse(
            document_id=document_id,
            agent_name=request.agent_name,
            execution_id=result_state.get("execution_id", ""),
            status=result_state.get("status", "completed"),
            result=result_state.get("output_data")
        )
        
    except Exception as e:
        logger.error(
            "document_processing_failed",
            document_id=document_id,
            agent=request.agent_name,
            error=str(e)
        )
        
        document.processing_status = ProcessingStatus.FAILED
        document.processing_error = str(e)
        await db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Processing failed: {str(e)}"
        )


@router.delete("/{document_id}")
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a document.
    """
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Check organization access
    if current_user.organization_id and document.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Delete file from storage
    if document.file_path and os.path.exists(document.file_path):
        try:
            os.remove(document.file_path)
        except Exception as e:
            logger.warning("failed_to_delete_file", path=document.file_path, error=str(e))
    
    # Delete record
    await db.delete(document)
    await db.commit()
    
    logger.info("document_deleted", document_id=document_id, user_id=current_user.id)
    
    return {"message": "Document deleted successfully"}


@router.post("/{document_id}/extract-text")
async def extract_text_from_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Extract text from a document using OCR.
    """
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Check organization access
    if current_user.organization_id and document.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Extract text
    ocr_service = OCRService()
    
    try:
        ocr_result = await ocr_service.extract_text(document.file_path)
        
        return {
            "document_id": document_id,
            "text": ocr_result.text,
            "confidence": ocr_result.confidence,
            "page_count": len(ocr_result.pages),
            "pages": ocr_result.pages
        }
    except Exception as e:
        logger.error("ocr_extraction_failed", document_id=document_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Text extraction failed: {str(e)}"
        )
