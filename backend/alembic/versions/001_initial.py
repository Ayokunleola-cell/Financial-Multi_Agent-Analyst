"""Initial migration - Stage 1 Foundation

Revision ID: 001_initial
Revises: 
Create Date: 2026-02-03

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ===========================================
    # Organizations Table
    # ===========================================
    op.create_table(
        'organizations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('slug', sa.String(100), nullable=False),
        sa.Column('subscription_tier', sa.String(20), default='starter'),
        sa.Column('max_users', sa.Integer(), default=5),
        sa.Column('max_agents', sa.Integer(), default=3),
        sa.Column('max_documents_per_month', sa.Integer(), default=1000),
        sa.Column('storage_limit_gb', sa.Integer(), default=10),
        sa.Column('stripe_customer_id', sa.String(255)),
        sa.Column('subscription_status', sa.String(50), default='active'),
        sa.Column('settings', sa.JSON(), default={}),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('slug')
    )
    op.create_index('ix_organizations_id', 'organizations', ['id'])

    # ===========================================
    # Users Table (Updated)
    # ===========================================
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('organization_id', sa.Integer(), sa.ForeignKey('organizations.id'), nullable=True),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(255)),
        sa.Column('company', sa.String(255)),
        sa.Column('role', sa.String(50), default='user'),
        sa.Column('permissions', sa.JSON(), default=[]),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('is_superuser', sa.Boolean(), default=False),
        sa.Column('email_verified', sa.Boolean(), default=False),
        sa.Column('two_factor_enabled', sa.Boolean(), default=False),
        sa.Column('two_factor_secret', sa.String(255)),
        sa.Column('preferences', sa.JSON(), default={}),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('last_login', sa.DateTime()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_users_id', 'users', ['id'])
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
    op.create_index('ix_users_org_email', 'users', ['organization_id', 'email'])

    # ===========================================
    # Agent Executions Table
    # ===========================================
    op.create_table(
        'agent_executions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('execution_id', sa.String(36), nullable=False),
        sa.Column('organization_id', sa.Integer(), sa.ForeignKey('organizations.id'), nullable=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('agent_type', sa.String(100), nullable=False),
        sa.Column('agent_version', sa.String(20), default='1.0.0'),
        sa.Column('status', sa.String(20), default='pending'),
        sa.Column('input_data', sa.JSON()),
        sa.Column('output_data', sa.JSON()),
        sa.Column('error_message', sa.Text()),
        sa.Column('started_at', sa.DateTime()),
        sa.Column('completed_at', sa.DateTime()),
        sa.Column('execution_time_ms', sa.Integer()),
        sa.Column('tokens_used', sa.Integer(), default=0),
        sa.Column('cost_usd', sa.Numeric(10, 6), default=0),
        sa.Column('retry_count', sa.Integer(), default=0),
        sa.Column('max_retries', sa.Integer(), default=3),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_agent_executions_id', 'agent_executions', ['id'])
    op.create_index('ix_agent_executions_execution_id', 'agent_executions', ['execution_id'], unique=True)
    op.create_index('ix_agent_executions_org_status', 'agent_executions', ['organization_id', 'status'])
    op.create_index('ix_agent_executions_created', 'agent_executions', ['created_at'])

    # ===========================================
    # Agent Tasks Table
    # ===========================================
    op.create_table(
        'agent_tasks',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('execution_id', sa.Integer(), sa.ForeignKey('agent_executions.id'), nullable=False),
        sa.Column('task_name', sa.String(100), nullable=False),
        sa.Column('task_type', sa.String(50)),
        sa.Column('sequence_number', sa.Integer(), default=0),
        sa.Column('status', sa.String(20), default='pending'),
        sa.Column('input_data', sa.JSON()),
        sa.Column('output_data', sa.JSON()),
        sa.Column('error_message', sa.Text()),
        sa.Column('confidence_score', sa.Float()),
        sa.Column('requires_review', sa.Boolean(), default=False),
        sa.Column('started_at', sa.DateTime()),
        sa.Column('completed_at', sa.DateTime()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_agent_tasks_id', 'agent_tasks', ['id'])

    # ===========================================
    # Documents Table
    # ===========================================
    op.create_table(
        'documents',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('document_id', sa.String(36), nullable=False),
        sa.Column('organization_id', sa.Integer(), sa.ForeignKey('organizations.id'), nullable=True),
        sa.Column('uploaded_by', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('filename', sa.String(500), nullable=False),
        sa.Column('file_type', sa.String(10)),
        sa.Column('file_size', sa.BigInteger()),
        sa.Column('mime_type', sa.String(100)),
        sa.Column('storage_path', sa.String(1000)),
        sa.Column('document_type', sa.String(50), default='other'),
        sa.Column('classification_confidence', sa.Float()),
        sa.Column('processing_status', sa.String(20), default='pending'),
        sa.Column('ocr_completed', sa.Boolean(), default=False),
        sa.Column('ocr_confidence', sa.Float()),
        sa.Column('extracted_text', sa.Text()),
        sa.Column('embedding_generated', sa.Boolean(), default=False),
        sa.Column('embedding_id', sa.String(100)),
        sa.Column('metadata', sa.JSON(), default={}),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('processed_at', sa.DateTime()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_documents_id', 'documents', ['id'])
    op.create_index('ix_documents_document_id', 'documents', ['document_id'], unique=True)
    op.create_index('ix_documents_org_type', 'documents', ['organization_id', 'document_type'])
    op.create_index('ix_documents_status', 'documents', ['processing_status'])

    # ===========================================
    # Extracted Entities Table
    # ===========================================
    op.create_table(
        'extracted_entities',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('document_id', sa.Integer(), sa.ForeignKey('documents.id'), nullable=False),
        sa.Column('entity_type', sa.String(50), nullable=False),
        sa.Column('entity_value', sa.Text()),
        sa.Column('normalized_value', sa.Text()),
        sa.Column('confidence_score', sa.Float()),
        sa.Column('extraction_method', sa.String(50)),
        sa.Column('page_number', sa.Integer()),
        sa.Column('bounding_box', sa.JSON()),
        sa.Column('validated', sa.Boolean(), default=False),
        sa.Column('validated_by', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('validated_at', sa.DateTime()),
        sa.Column('original_value', sa.Text()),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_extracted_entities_id', 'extracted_entities', ['id'])

    # ===========================================
    # Review Queue Table
    # ===========================================
    op.create_table(
        'review_queue',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('organization_id', sa.Integer(), sa.ForeignKey('organizations.id'), nullable=True),
        sa.Column('source_type', sa.String(50), nullable=False),
        sa.Column('source_id', sa.Integer(), nullable=False),
        sa.Column('review_type', sa.String(50)),
        sa.Column('priority', sa.Integer(), default=5),
        sa.Column('reason', sa.Text()),
        sa.Column('ai_suggestion', sa.JSON()),
        sa.Column('confidence_score', sa.Float()),
        sa.Column('status', sa.String(20), default='pending'),
        sa.Column('assigned_to', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('resolution', sa.String(20)),
        sa.Column('resolution_notes', sa.Text()),
        sa.Column('corrections', sa.JSON()),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('assigned_at', sa.DateTime()),
        sa.Column('completed_at', sa.DateTime()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_review_queue_id', 'review_queue', ['id'])
    op.create_index('ix_review_queue_org_status', 'review_queue', ['organization_id', 'status'])
    op.create_index('ix_review_queue_priority', 'review_queue', ['priority', 'created_at'])

    # ===========================================
    # Vendors Table
    # ===========================================
    op.create_table(
        'vendors',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('organization_id', sa.Integer(), sa.ForeignKey('organizations.id'), nullable=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('legal_name', sa.String(255)),
        sa.Column('tax_id', sa.String(50)),
        sa.Column('email', sa.String(255)),
        sa.Column('phone', sa.String(50)),
        sa.Column('address', sa.Text()),
        sa.Column('payment_terms', sa.String(50)),
        sa.Column('preferred_payment_method', sa.String(50)),
        sa.Column('bank_account', sa.JSON()),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('is_preferred', sa.Boolean(), default=False),
        sa.Column('performance_score', sa.Float()),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_vendors_id', 'vendors', ['id'])
    op.create_index('ix_vendors_org_name', 'vendors', ['organization_id', 'name'])

    # ===========================================
    # Invoices Table
    # ===========================================
    op.create_table(
        'invoices',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('organization_id', sa.Integer(), sa.ForeignKey('organizations.id'), nullable=True),
        sa.Column('vendor_id', sa.Integer(), sa.ForeignKey('vendors.id')),
        sa.Column('document_id', sa.Integer(), sa.ForeignKey('documents.id')),
        sa.Column('invoice_number', sa.String(100)),
        sa.Column('invoice_date', sa.DateTime()),
        sa.Column('due_date', sa.DateTime()),
        sa.Column('subtotal', sa.Numeric(15, 2)),
        sa.Column('tax_amount', sa.Numeric(15, 2)),
        sa.Column('total_amount', sa.Numeric(15, 2)),
        sa.Column('currency', sa.String(3), default='USD'),
        sa.Column('line_items', sa.JSON(), default=[]),
        sa.Column('po_number', sa.String(100)),
        sa.Column('match_status', sa.String(50)),
        sa.Column('approval_status', sa.String(20), default='pending'),
        sa.Column('approved_by', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('approved_at', sa.DateTime()),
        sa.Column('payment_status', sa.String(50), default='unpaid'),
        sa.Column('payment_date', sa.DateTime()),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_invoices_id', 'invoices', ['id'])
    op.create_index('ix_invoices_org_vendor', 'invoices', ['organization_id', 'vendor_id'])
    op.create_index('ix_invoices_status', 'invoices', ['approval_status', 'payment_status'])

    # ===========================================
    # Legacy Tables (Updated with organization_id)
    # ===========================================
    op.create_table(
        'queries',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('organization_id', sa.Integer(), sa.ForeignKey('organizations.id'), nullable=True),
        sa.Column('query_text', sa.Text(), nullable=False),
        sa.Column('ticker', sa.String(20)),
        sa.Column('query_type', sa.String(50)),
        sa.Column('status', sa.String(20), default='pending'),
        sa.Column('result', sa.JSON()),
        sa.Column('error_message', sa.Text()),
        sa.Column('execution_time', sa.Float()),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('completed_at', sa.DateTime()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_queries_id', 'queries', ['id'])
    op.create_index('ix_queries_org_user', 'queries', ['organization_id', 'user_id'])

    op.create_table(
        'market_data',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('ticker', sa.String(20), nullable=False),
        sa.Column('data_type', sa.String(50)),
        sa.Column('data', sa.JSON(), nullable=False),
        sa.Column('fetched_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('expires_at', sa.DateTime()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_market_data_id', 'market_data', ['id'])
    op.create_index('ix_market_data_ticker', 'market_data', ['ticker'])

    op.create_table(
        'news_articles',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('ticker', sa.String(20)),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('url', sa.String(1000)),
        sa.Column('source', sa.String(255)),
        sa.Column('published_at', sa.DateTime()),
        sa.Column('sentiment_score', sa.Float()),
        sa.Column('sentiment_label', sa.String(20)),
        sa.Column('fetched_at', sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_news_articles_id', 'news_articles', ['id'])
    op.create_index('ix_news_articles_ticker', 'news_articles', ['ticker'])

    op.create_table(
        'watchlists',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('organization_id', sa.Integer(), sa.ForeignKey('organizations.id'), nullable=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('tickers', sa.JSON(), default=[]),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_watchlists_id', 'watchlists', ['id'])

    op.create_table(
        'reports',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('organization_id', sa.Integer(), sa.ForeignKey('organizations.id'), nullable=True),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('report_type', sa.String(50)),
        sa.Column('ticker', sa.String(20)),
        sa.Column('content', sa.JSON()),
        sa.Column('file_path', sa.String(500)),
        sa.Column('format', sa.String(20)),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_reports_id', 'reports', ['id'])

    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('organization_id', sa.Integer(), sa.ForeignKey('organizations.id'), nullable=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('action', sa.String(100), nullable=False),
        sa.Column('resource_type', sa.String(100)),
        sa.Column('resource_id', sa.String(100)),
        sa.Column('old_value', sa.JSON()),
        sa.Column('new_value', sa.JSON()),
        sa.Column('ip_address', sa.String(50)),
        sa.Column('user_agent', sa.String(500)),
        sa.Column('request_id', sa.String(36)),
        sa.Column('agent_name', sa.String(100)),
        sa.Column('execution_id', sa.String(36)),
        sa.Column('checksum', sa.String(64)),
        sa.Column('timestamp', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_audit_logs_id', 'audit_logs', ['id'])
    op.create_index('ix_audit_logs_org_timestamp', 'audit_logs', ['organization_id', 'timestamp'])
    op.create_index('ix_audit_logs_resource', 'audit_logs', ['resource_type', 'resource_id'])
    op.create_index('ix_audit_logs_timestamp', 'audit_logs', ['timestamp'])


def downgrade() -> None:
    # Drop all tables in reverse order
    op.drop_table('audit_logs')
    op.drop_table('reports')
    op.drop_table('watchlists')
    op.drop_table('news_articles')
    op.drop_table('market_data')
    op.drop_table('queries')
    op.drop_table('invoices')
    op.drop_table('vendors')
    op.drop_table('review_queue')
    op.drop_table('extracted_entities')
    op.drop_table('documents')
    op.drop_table('agent_tasks')
    op.drop_table('agent_executions')
    op.drop_table('users')
    op.drop_table('organizations')
