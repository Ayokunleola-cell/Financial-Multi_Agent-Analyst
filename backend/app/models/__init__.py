"""
Database Models for the Financial Multi-Agent Platform
Stage 1: Enhanced with multi-tenancy, new agent models, and document processing
"""
from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Text, Boolean, 
    ForeignKey, JSON, Enum as SQLEnum, Index, UniqueConstraint,
    BigInteger, Numeric
)
from sqlalchemy.orm import relationship
from enum import Enum
from app.core.database import Base


# ===========================================
# Enums
# ===========================================

class SubscriptionTier(str, Enum):
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class AgentStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DocumentType(str, Enum):
    INVOICE = "invoice"
    RECEIPT = "receipt"
    CONTRACT = "contract"
    BANK_STATEMENT = "bank_statement"
    FINANCIAL_REPORT = "financial_report"
    EMAIL = "email"
    PDF = "pdf"
    IMAGE = "image"
    CSV = "csv"
    SPREADSHEET = "spreadsheet"
    OTHER = "other"


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    AUTO_APPROVED = "auto_approved"


class InvoiceStatus(str, Enum):
    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    CANCELLED = "cancelled"
    OVERDUE = "overdue"


# ===========================================
# Organization & Users (Multi-Tenancy)
# ===========================================

class Organization(Base):
    """Organization for multi-tenancy."""
    __tablename__ = "organizations"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False)  # URL-friendly name
    subscription_tier = Column(SQLEnum(SubscriptionTier), default=SubscriptionTier.STARTER)
    
    # Limits based on tier
    max_users = Column(Integer, default=5)
    max_agents = Column(Integer, default=3)
    max_documents_per_month = Column(Integer, default=1000)
    storage_limit_gb = Column(Integer, default=10)
    
    # Billing
    stripe_customer_id = Column(String(255))
    subscription_status = Column(String(50), default="active")
    
    # Settings
    settings = Column(JSON, default=dict)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    users = relationship("User", back_populates="organization")
    agent_executions = relationship("AgentExecution", back_populates="organization")
    documents = relationship("Document", back_populates="organization")


class User(Base):
    """User model with organization association."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)  # Nullable for migration
    
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    company = Column(String(255))
    
    # Role & Permissions
    role = Column(String(50), default="user")  # admin, manager, user, viewer
    permissions = Column(JSON, default=list)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    email_verified = Column(Boolean, default=False)
    
    # 2FA
    two_factor_enabled = Column(Boolean, default=False)
    two_factor_secret = Column(String(255))
    
    # Preferences
    preferences = Column(JSON, default=dict)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime)
    
    # Relationships
    organization = relationship("Organization", back_populates="users")
    queries = relationship("Query", back_populates="user")
    watchlists = relationship("Watchlist", back_populates="user")
    
    __table_args__ = (
        Index("ix_users_org_email", "organization_id", "email"),
    )


# ===========================================
# Agent Execution & Tasks
# ===========================================

class AgentExecution(Base):
    """Track agent execution runs."""
    __tablename__ = "agent_executions"
    
    id = Column(Integer, primary_key=True, index=True)
    execution_id = Column(String(36), unique=True, nullable=False, index=True)  # UUID
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Agent info
    agent_type = Column(String(100), nullable=False)  # invoice_processing, financial_analysis, etc.
    agent_version = Column(String(20), default="1.0.0")
    
    # Execution state
    status = Column(SQLEnum(AgentStatus), default=AgentStatus.PENDING)
    input_data = Column(JSON)
    output_data = Column(JSON)
    error_message = Column(Text)
    
    # Metrics
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    execution_time_ms = Column(Integer)
    tokens_used = Column(Integer, default=0)
    cost_usd = Column(Numeric(10, 6), default=0)
    
    # Retry info
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="agent_executions")
    tasks = relationship("AgentTask", back_populates="execution")
    
    __table_args__ = (
        Index("ix_agent_executions_org_status", "organization_id", "status"),
        Index("ix_agent_executions_created", "created_at"),
    )


class AgentTask(Base):
    """Individual tasks within an agent execution."""
    __tablename__ = "agent_tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    execution_id = Column(Integer, ForeignKey("agent_executions.id"), nullable=False)
    
    # Task info
    task_name = Column(String(100), nullable=False)
    task_type = Column(String(50))  # extraction, validation, matching, etc.
    sequence_number = Column(Integer, default=0)
    
    # State
    status = Column(SQLEnum(AgentStatus), default=AgentStatus.PENDING)
    input_data = Column(JSON)
    output_data = Column(JSON)
    error_message = Column(Text)
    
    # Confidence scoring
    confidence_score = Column(Float)
    requires_review = Column(Boolean, default=False)
    
    # Timing
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    # Relationships
    execution = relationship("AgentExecution", back_populates="tasks")


# ===========================================
# Document Processing
# ===========================================

class Document(Base):
    """Documents uploaded for processing."""
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(String(36), unique=True, nullable=False, index=True)  # UUID
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    uploaded_by = Column(Integer, ForeignKey("users.id"))
    
    # File info
    filename = Column(String(500), nullable=False)
    original_filename = Column(String(500))  # Original upload name
    file_type = Column(String(10))  # pdf, docx, xlsx, etc.
    file_size = Column(BigInteger)  # in bytes
    mime_type = Column(String(100))
    storage_path = Column(String(1000))  # S3 path or local path
    file_path = Column(String(1000))  # Alternative path field
    
    # Classification
    document_type = Column(SQLEnum(DocumentType), default=DocumentType.OTHER)
    category = Column(String(100))  # invoice, receipt, expense, etc.
    classification_confidence = Column(Float)
    
    # Processing
    processing_status = Column(SQLEnum(ProcessingStatus), default=ProcessingStatus.PENDING)
    processing_error = Column(Text)  # Error message if failed
    ocr_completed = Column(Boolean, default=False)
    ocr_confidence = Column(Float)
    extracted_text = Column(Text)
    extracted_data = Column(JSON, default=dict)  # Structured extraction result
    
    # Vector embedding
    embedding_generated = Column(Boolean, default=False)
    embedding_id = Column(String(100))  # ID in vector database
    
    # Metadata (renamed from 'metadata' which is reserved)
    document_metadata = Column(JSON, default=dict)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime)
    
    # Relationships
    organization = relationship("Organization", back_populates="documents")
    extracted_entities = relationship("ExtractedEntity", back_populates="document")
    
    __table_args__ = (
        Index("ix_documents_org_type", "organization_id", "document_type"),
        Index("ix_documents_status", "processing_status"),
        Index("ix_documents_category", "category"),
    )


class ExtractedEntity(Base):
    """Entities extracted from documents."""
    __tablename__ = "extracted_entities"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    
    # Entity info
    entity_type = Column(String(50), nullable=False)  # vendor_name, amount, date, etc.
    entity_value = Column(Text)
    normalized_value = Column(Text)  # Standardized format
    
    # Confidence
    confidence_score = Column(Float)
    extraction_method = Column(String(50))  # ocr, llm, regex, etc.
    
    # Position in document
    page_number = Column(Integer)
    bounding_box = Column(JSON)  # {x, y, width, height}
    
    # Validation
    validated = Column(Boolean, default=False)
    validated_by = Column(Integer, ForeignKey("users.id"))
    validated_at = Column(DateTime)
    original_value = Column(Text)  # Before correction
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    document = relationship("Document", back_populates="extracted_entities")


# ===========================================
# Review Queue
# ===========================================

class ReviewQueueItem(Base):
    """Items requiring human review."""
    __tablename__ = "review_queue"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    
    # Source
    source_type = Column(String(50), nullable=False)  # document, agent_task, transaction
    source_id = Column(Integer, nullable=False)
    
    # Review info
    review_type = Column(String(50))  # extraction_validation, approval, exception
    priority = Column(Integer, default=5)  # 1-10, 10 being highest
    reason = Column(Text)
    
    # AI suggestions
    ai_suggestion = Column(JSON)
    confidence_score = Column(Float)
    
    # Status
    status = Column(String(20), default="pending")  # pending, in_progress, completed
    assigned_to = Column(Integer, ForeignKey("users.id"))
    
    # Resolution
    resolution = Column(String(20))  # approved, rejected, corrected
    resolution_notes = Column(Text)
    corrections = Column(JSON)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    assigned_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    __table_args__ = (
        Index("ix_review_queue_org_status", "organization_id", "status"),
        Index("ix_review_queue_priority", "priority", "created_at"),
    )


# ===========================================
# Financial Operations (for future agents)
# ===========================================

class Vendor(Base):
    """Vendor master data."""
    __tablename__ = "vendors"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    
    name = Column(String(255), nullable=False)
    legal_name = Column(String(255))
    tax_id = Column(String(50))
    
    # Contact
    email = Column(String(255))
    phone = Column(String(50))
    address = Column(Text)
    
    # Payment
    payment_terms = Column(String(50))  # Net30, Net60, etc.
    preferred_payment_method = Column(String(50))  # ACH, Check, Wire
    bank_account = Column(JSON)  # Encrypted bank details
    
    # Status
    is_active = Column(Boolean, default=True)
    is_preferred = Column(Boolean, default=False)
    performance_score = Column(Float)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index("ix_vendors_org_name", "organization_id", "name"),
    )


class Invoice(Base):
    """Vendor invoices."""
    __tablename__ = "invoices"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"))
    document_id = Column(Integer, ForeignKey("documents.id"))
    
    # Invoice details
    invoice_number = Column(String(100))
    vendor_name = Column(String(255))  # Cached vendor name
    invoice_date = Column(DateTime)
    due_date = Column(DateTime)
    payment_terms = Column(String(50))  # Net 30, Net 60, etc.
    notes = Column(Text)
    
    # Amounts
    subtotal = Column(Numeric(15, 2))
    tax_amount = Column(Numeric(15, 2), default=0)
    total_amount = Column(Numeric(15, 2))
    currency = Column(String(3), default="USD")
    
    # Payment tracking
    paid_amount = Column(Numeric(15, 2), default=0)
    balance_due = Column(Numeric(15, 2))
    paid_at = Column(DateTime)
    
    # Line items stored as JSON
    line_items = Column(JSON, default=list)
    
    # Matching
    po_number = Column(String(100))
    match_status = Column(String(50))  # no_match, partial_match, full_match
    
    # Status (unified)
    status = Column(SQLEnum(InvoiceStatus), default=InvoiceStatus.PENDING)
    
    # Approval
    approval_status = Column(SQLEnum(ApprovalStatus), default=ApprovalStatus.PENDING)
    approved_by = Column(Integer, ForeignKey("users.id"))
    approved_at = Column(DateTime)
    rejection_reason = Column(Text)
    
    # Created/Updated
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index("ix_invoices_org_vendor", "organization_id", "vendor_id"),
        Index("ix_invoices_status", "status"),
        Index("ix_invoices_due_date", "due_date"),
    )


# ===========================================
# Existing Models (Updated)
# ===========================================

class Query(Base):
    """Store user queries and results."""
    __tablename__ = "queries"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    
    query_text = Column(Text, nullable=False)
    ticker = Column(String(20))
    query_type = Column(String(50))
    status = Column(String(20), default="pending")
    result = Column(JSON)
    error_message = Column(Text)
    execution_time = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    
    user = relationship("User", back_populates="queries")
    
    __table_args__ = (
        Index("ix_queries_org_user", "organization_id", "user_id"),
    )


class MarketData(Base):
    """Cache for market data."""
    __tablename__ = "market_data"
    
    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String(20), index=True, nullable=False)
    data_type = Column(String(50))
    data = Column(JSON, nullable=False)
    fetched_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)


class NewsArticle(Base):
    """Store news articles for sentiment analysis."""
    __tablename__ = "news_articles"
    
    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String(20), index=True)
    title = Column(String(500), nullable=False)
    description = Column(Text)
    url = Column(String(1000))
    source = Column(String(255))
    published_at = Column(DateTime)
    sentiment_score = Column(Float)
    sentiment_label = Column(String(20))
    fetched_at = Column(DateTime, default=datetime.utcnow)


class Watchlist(Base):
    """User watchlists for tracking stocks."""
    __tablename__ = "watchlists"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    name = Column(String(255), nullable=False)
    tickers = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="watchlists")


class Report(Base):
    """Generated financial reports."""
    __tablename__ = "reports"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    title = Column(String(255), nullable=False)
    report_type = Column(String(50))
    ticker = Column(String(20))
    content = Column(JSON)
    file_path = Column(String(500))
    format = Column(String(20))
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    """Immutable audit log for compliance and tracking."""
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    # Action details
    action = Column(String(100), nullable=False)
    resource_type = Column(String(100))
    resource_id = Column(String(100))
    
    # Change tracking
    old_value = Column(JSON)
    new_value = Column(JSON)
    
    # Context
    ip_address = Column(String(50))
    user_agent = Column(String(500))
    request_id = Column(String(36))
    
    # Agent tracking
    agent_name = Column(String(100))
    execution_id = Column(String(36))
    
    # Integrity
    checksum = Column(String(64))  # SHA-256 hash for tamper detection
    
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    __table_args__ = (
        Index("ix_audit_logs_org_timestamp", "organization_id", "timestamp"),
        Index("ix_audit_logs_resource", "resource_type", "resource_id"),
    )


# ===========================================
# Expense Management
# ===========================================

class ExpenseStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    REIMBURSED = "reimbursed"
    CANCELLED = "cancelled"


class ExpenseCategory(str, Enum):
    MEALS = "meals"
    TRAVEL = "travel"
    SUPPLIES = "supplies"
    SOFTWARE = "software"
    ENTERTAINMENT = "entertainment"
    TRANSPORTATION = "transportation"
    COMMUNICATIONS = "communications"
    LODGING = "lodging"
    PROFESSIONAL_SERVICES = "professional_services"
    OTHER = "other"


class Expense(Base):
    """Employee expense records."""
    __tablename__ = "expenses"
    
    id = Column(Integer, primary_key=True, index=True)
    expense_uuid = Column(String(36), unique=True, nullable=False, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    
    # Employee info
    employee_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    department = Column(String(100))
    cost_center = Column(String(50))
    
    # Expense details
    merchant_name = Column(String(255), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default="USD")
    category = Column(SQLEnum(ExpenseCategory), default=ExpenseCategory.OTHER)
    
    # Dates
    transaction_date = Column(DateTime, nullable=False)
    submission_date = Column(DateTime)
    
    # Description
    description = Column(Text)
    business_purpose = Column(Text)
    project_code = Column(String(50))
    
    # Receipt
    receipt_attached = Column(Boolean, default=False)
    receipt_document_id = Column(Integer, ForeignKey("documents.id"))
    receipt_url = Column(String(1000))
    
    # Status and workflow
    status = Column(SQLEnum(ExpenseStatus), default=ExpenseStatus.DRAFT)
    submitted_at = Column(DateTime)
    
    # Approval
    approved_by = Column(Integer, ForeignKey("users.id"))
    approved_at = Column(DateTime)
    rejection_reason = Column(Text)
    
    # Reimbursement
    reimbursement_amount = Column(Numeric(10, 2))
    reimbursement_date = Column(DateTime)
    reimbursement_method = Column(String(50))  # direct_deposit, check, payroll
    reimbursement_reference = Column(String(100))
    
    # Policy compliance
    policy_violations = Column(JSON, default=list)
    requires_additional_approval = Column(Boolean, default=False)
    additional_approver_id = Column(Integer, ForeignKey("users.id"))
    
    # Metadata
    ocr_extracted = Column(Boolean, default=False)
    ocr_confidence = Column(Float)
    tags = Column(JSON, default=list)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    employee = relationship("User", foreign_keys=[employee_id], backref="expenses")
    approver = relationship("User", foreign_keys=[approved_by])
    receipt_document = relationship("Document", foreign_keys=[receipt_document_id])
    organization = relationship("Organization")
    
    __table_args__ = (
        Index("ix_expenses_employee_status", "employee_id", "status"),
        Index("ix_expenses_org_date", "organization_id", "transaction_date"),
        Index("ix_expenses_status", "status"),
    )


class ExpenseReport(Base):
    """Grouped expense reports for bulk submission."""
    __tablename__ = "expense_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    report_uuid = Column(String(36), unique=True, nullable=False, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    
    # Report info
    title = Column(String(255), nullable=False)
    description = Column(Text)
    employee_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Period
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    
    # Totals
    total_amount = Column(Numeric(12, 2), default=0)
    expense_count = Column(Integer, default=0)
    
    # Status
    status = Column(SQLEnum(ExpenseStatus), default=ExpenseStatus.DRAFT)
    submitted_at = Column(DateTime)
    approved_by = Column(Integer, ForeignKey("users.id"))
    approved_at = Column(DateTime)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    employee = relationship("User", foreign_keys=[employee_id])
    approver = relationship("User", foreign_keys=[approved_by])


class ExpensePolicy(Base):
    """Expense policies for automatic validation."""
    __tablename__ = "expense_policies"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    
    # Policy info
    name = Column(String(255), nullable=False)
    description = Column(Text)
    category = Column(SQLEnum(ExpenseCategory))  # None means applies to all
    
    # Limits
    daily_limit = Column(Numeric(10, 2))
    single_expense_limit = Column(Numeric(10, 2))
    monthly_limit = Column(Numeric(12, 2))
    
    # Requirements
    requires_receipt = Column(Boolean, default=True)
    requires_approval = Column(Boolean, default=True)
    receipt_threshold = Column(Numeric(10, 2), default=25)  # Require receipt above this amount
    
    # Approval thresholds
    auto_approve_threshold = Column(Numeric(10, 2))  # Auto-approve below this
    manager_approval_threshold = Column(Numeric(10, 2))  # Requires manager above this
    exec_approval_threshold = Column(Numeric(10, 2))  # Requires exec above this
    
    # Status
    is_active = Column(Boolean, default=True)
    effective_from = Column(DateTime)
    effective_until = Column(DateTime)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

