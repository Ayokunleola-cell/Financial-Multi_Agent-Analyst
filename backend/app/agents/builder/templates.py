"""
Agent Template System
Pre-built agent templates for various industries and use cases.
"""
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import uuid
import structlog

logger = structlog.get_logger()


class TemplateCategory(str, Enum):
    """Template categories by industry/function."""
    FINANCIAL = "financial"
    SALES = "sales"
    HR = "hr"
    OPERATIONS = "operations"
    CUSTOMER_SUCCESS = "customer_success"
    HEALTHCARE = "healthcare"
    INSURANCE = "insurance"
    MANUFACTURING = "manufacturing"
    RETAIL = "retail"
    CUSTOM = "custom"


class TemplateDifficulty(str, Enum):
    """Template complexity level."""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class NodeType(str, Enum):
    """Workflow node types."""
    TRIGGER = "trigger"
    ACTION = "action"
    CONDITION = "condition"
    LOOP = "loop"
    INTEGRATION = "integration"
    AI = "ai"
    HUMAN_REVIEW = "human_review"
    TRANSFORM = "transform"
    NOTIFICATION = "notification"
    DELAY = "delay"


class TriggerType(str, Enum):
    """Trigger types for starting workflows."""
    SCHEDULE = "schedule"
    WEBHOOK = "webhook"
    EMAIL = "email"
    FILE_UPLOAD = "file_upload"
    API_CALL = "api_call"
    EVENT = "event"
    MANUAL = "manual"


@dataclass
class NodeConfig:
    """Configuration for a workflow node."""
    id: str
    type: NodeType
    name: str
    description: str = ""
    config: Dict[str, Any] = field(default_factory=dict)
    position: Dict[str, float] = field(default_factory=lambda: {"x": 0, "y": 0})
    inputs: List[str] = field(default_factory=list)
    outputs: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type.value,
            "name": self.name,
            "description": self.description,
            "config": self.config,
            "position": self.position,
            "inputs": self.inputs,
            "outputs": self.outputs,
        }


@dataclass
class EdgeConfig:
    """Configuration for a workflow edge (connection)."""
    id: str
    source: str
    target: str
    source_handle: str = "output"
    target_handle: str = "input"
    label: Optional[str] = None
    condition: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source,
            "target": self.target,
            "sourceHandle": self.source_handle,
            "targetHandle": self.target_handle,
            "label": self.label,
            "condition": self.condition,
        }


@dataclass
class WorkflowDefinition:
    """Complete workflow definition for an agent."""
    id: str
    name: str
    description: str
    nodes: List[NodeConfig] = field(default_factory=list)
    edges: List[EdgeConfig] = field(default_factory=list)
    variables: Dict[str, Any] = field(default_factory=dict)
    settings: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
            "variables": self.variables,
            "settings": self.settings,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkflowDefinition":
        """Create from dictionary."""
        nodes = [
            NodeConfig(
                id=n["id"],
                type=NodeType(n["type"]),
                name=n["name"],
                description=n.get("description", ""),
                config=n.get("config", {}),
                position=n.get("position", {"x": 0, "y": 0}),
                inputs=n.get("inputs", []),
                outputs=n.get("outputs", []),
            )
            for n in data.get("nodes", [])
        ]
        
        edges = [
            EdgeConfig(
                id=e["id"],
                source=e["source"],
                target=e["target"],
                source_handle=e.get("sourceHandle", "output"),
                target_handle=e.get("targetHandle", "input"),
                label=e.get("label"),
                condition=e.get("condition"),
            )
            for e in data.get("edges", [])
        ]
        
        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description", ""),
            nodes=nodes,
            edges=edges,
            variables=data.get("variables", {}),
            settings=data.get("settings", {}),
        )


@dataclass
class AgentTemplate:
    """Pre-built agent template."""
    id: str
    name: str
    description: str
    category: TemplateCategory
    difficulty: TemplateDifficulty
    
    # Workflow
    workflow: WorkflowDefinition
    
    # Metadata
    tags: List[str] = field(default_factory=list)
    icon: str = "agent"
    color: str = "#6366f1"
    estimated_setup_time: int = 30  # minutes
    
    # Features
    required_integrations: List[str] = field(default_factory=list)
    required_permissions: List[str] = field(default_factory=list)
    
    # Usage
    use_count: int = 0
    rating: float = 0.0
    rating_count: int = 0
    
    # Author
    author: str = "system"
    is_official: bool = True
    is_public: bool = True
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "difficulty": self.difficulty.value,
            "workflow": self.workflow.to_dict(),
            "tags": self.tags,
            "icon": self.icon,
            "color": self.color,
            "estimated_setup_time": self.estimated_setup_time,
            "required_integrations": self.required_integrations,
            "required_permissions": self.required_permissions,
            "use_count": self.use_count,
            "rating": self.rating,
            "rating_count": self.rating_count,
            "author": self.author,
            "is_official": self.is_official,
            "is_public": self.is_public,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


# Pre-built templates
def create_invoice_processing_template() -> AgentTemplate:
    """Create invoice processing template."""
    workflow = WorkflowDefinition(
        id="wf-invoice-processing",
        name="Invoice Processing Workflow",
        description="Automated invoice extraction and approval",
        nodes=[
            NodeConfig(
                id="trigger-1",
                type=NodeType.TRIGGER,
                name="Document Upload",
                description="Triggered when invoice is uploaded",
                config={"trigger_type": "file_upload", "file_types": ["pdf", "png", "jpg"]},
                position={"x": 100, "y": 100},
                outputs=["extract-1"],
            ),
            NodeConfig(
                id="extract-1",
                type=NodeType.AI,
                name="Extract Invoice Data",
                description="Use AI to extract invoice fields",
                config={
                    "model": "document-ai",
                    "extract_fields": ["vendor", "amount", "date", "invoice_number", "line_items"],
                },
                position={"x": 300, "y": 100},
                inputs=["trigger-1"],
                outputs=["validate-1"],
            ),
            NodeConfig(
                id="validate-1",
                type=NodeType.CONDITION,
                name="Validate Amount",
                description="Check if amount exceeds approval threshold",
                config={"condition": "amount > 10000"},
                position={"x": 500, "y": 100},
                inputs=["extract-1"],
                outputs=["review-1", "auto-approve-1"],
            ),
            NodeConfig(
                id="review-1",
                type=NodeType.HUMAN_REVIEW,
                name="Manager Review",
                description="Route to manager for approval",
                config={"assignee_role": "manager", "timeout_hours": 48},
                position={"x": 700, "y": 50},
                inputs=["validate-1"],
                outputs=["process-1"],
            ),
            NodeConfig(
                id="auto-approve-1",
                type=NodeType.ACTION,
                name="Auto Approve",
                description="Automatically approve low-value invoices",
                config={"action": "approve", "status": "approved"},
                position={"x": 700, "y": 150},
                inputs=["validate-1"],
                outputs=["process-1"],
            ),
            NodeConfig(
                id="process-1",
                type=NodeType.INTEGRATION,
                name="Create in Accounting",
                description="Create invoice in accounting system",
                config={"integration": "quickbooks", "action": "create_bill"},
                position={"x": 900, "y": 100},
                inputs=["review-1", "auto-approve-1"],
                outputs=["notify-1"],
            ),
            NodeConfig(
                id="notify-1",
                type=NodeType.NOTIFICATION,
                name="Send Confirmation",
                description="Notify relevant parties",
                config={"channels": ["email", "slack"], "template": "invoice_processed"},
                position={"x": 1100, "y": 100},
                inputs=["process-1"],
            ),
        ],
        edges=[
            EdgeConfig(id="e1", source="trigger-1", target="extract-1"),
            EdgeConfig(id="e2", source="extract-1", target="validate-1"),
            EdgeConfig(id="e3", source="validate-1", target="review-1", label="High Value", condition="amount > 10000"),
            EdgeConfig(id="e4", source="validate-1", target="auto-approve-1", label="Low Value", condition="amount <= 10000"),
            EdgeConfig(id="e5", source="review-1", target="process-1"),
            EdgeConfig(id="e6", source="auto-approve-1", target="process-1"),
            EdgeConfig(id="e7", source="process-1", target="notify-1"),
        ],
        variables={
            "approval_threshold": 10000,
            "review_timeout_hours": 48,
        },
    )
    
    return AgentTemplate(
        id="tpl-invoice-processing",
        name="Invoice Processing Agent",
        description="Automatically extract, validate, and process invoices with intelligent routing for approvals.",
        category=TemplateCategory.FINANCIAL,
        difficulty=TemplateDifficulty.INTERMEDIATE,
        workflow=workflow,
        tags=["invoice", "accounts-payable", "automation", "document-processing"],
        icon="file-invoice",
        color="#10b981",
        estimated_setup_time=30,
        required_integrations=["quickbooks"],
        required_permissions=["documents:read", "documents:write", "workflow:execute"],
    )


def create_expense_management_template() -> AgentTemplate:
    """Create expense management template."""
    workflow = WorkflowDefinition(
        id="wf-expense-management",
        name="Expense Management Workflow",
        description="Automated expense report processing",
        nodes=[
            NodeConfig(
                id="trigger-1",
                type=NodeType.TRIGGER,
                name="Expense Submitted",
                description="Triggered when expense report is submitted",
                config={"trigger_type": "api_call", "endpoint": "/expenses"},
                position={"x": 100, "y": 100},
                outputs=["categorize-1"],
            ),
            NodeConfig(
                id="categorize-1",
                type=NodeType.AI,
                name="Categorize Expenses",
                description="AI categorization of expense items",
                config={"model": "expense-categorizer", "detect_duplicates": True},
                position={"x": 300, "y": 100},
                inputs=["trigger-1"],
                outputs=["policy-check-1"],
            ),
            NodeConfig(
                id="policy-check-1",
                type=NodeType.CONDITION,
                name="Policy Compliance",
                description="Check against expense policy",
                config={"rules": ["max_meal_50", "max_hotel_200", "receipt_required_25"]},
                position={"x": 500, "y": 100},
                inputs=["categorize-1"],
                outputs=["flag-1", "approve-route-1"],
            ),
            NodeConfig(
                id="flag-1",
                type=NodeType.HUMAN_REVIEW,
                name="Policy Violation Review",
                description="Review policy violations",
                config={"assignee_role": "finance", "highlight_violations": True},
                position={"x": 700, "y": 50},
                inputs=["policy-check-1"],
                outputs=["decision-1"],
            ),
            NodeConfig(
                id="approve-route-1",
                type=NodeType.CONDITION,
                name="Amount Check",
                description="Route based on total amount",
                config={"condition": "total_amount > 500"},
                position={"x": 700, "y": 150},
                inputs=["policy-check-1"],
                outputs=["manager-approve-1", "auto-process-1"],
            ),
            NodeConfig(
                id="manager-approve-1",
                type=NodeType.HUMAN_REVIEW,
                name="Manager Approval",
                description="Manager approval for high amounts",
                config={"assignee": "{{submitter.manager}}"},
                position={"x": 900, "y": 100},
                inputs=["approve-route-1"],
                outputs=["reimburse-1"],
            ),
            NodeConfig(
                id="auto-process-1",
                type=NodeType.ACTION,
                name="Auto Approve",
                description="Auto-approve compliant expenses",
                config={"action": "approve"},
                position={"x": 900, "y": 200},
                inputs=["approve-route-1"],
                outputs=["reimburse-1"],
            ),
            NodeConfig(
                id="reimburse-1",
                type=NodeType.INTEGRATION,
                name="Process Reimbursement",
                description="Submit for payment",
                config={"integration": "payroll", "action": "create_reimbursement"},
                position={"x": 1100, "y": 150},
                inputs=["manager-approve-1", "auto-process-1", "decision-1"],
            ),
        ],
        edges=[
            EdgeConfig(id="e1", source="trigger-1", target="categorize-1"),
            EdgeConfig(id="e2", source="categorize-1", target="policy-check-1"),
            EdgeConfig(id="e3", source="policy-check-1", target="flag-1", label="Violation", condition="has_violations"),
            EdgeConfig(id="e4", source="policy-check-1", target="approve-route-1", label="Compliant"),
            EdgeConfig(id="e5", source="flag-1", target="decision-1"),
            EdgeConfig(id="e6", source="approve-route-1", target="manager-approve-1", condition="total > 500"),
            EdgeConfig(id="e7", source="approve-route-1", target="auto-process-1", condition="total <= 500"),
            EdgeConfig(id="e8", source="manager-approve-1", target="reimburse-1"),
            EdgeConfig(id="e9", source="auto-process-1", target="reimburse-1"),
        ],
    )
    
    return AgentTemplate(
        id="tpl-expense-management",
        name="Expense Management Agent",
        description="Intelligent expense categorization, policy compliance checking, and automated approvals.",
        category=TemplateCategory.FINANCIAL,
        difficulty=TemplateDifficulty.INTERMEDIATE,
        workflow=workflow,
        tags=["expense", "reimbursement", "policy", "automation"],
        icon="receipt",
        color="#f59e0b",
        estimated_setup_time=45,
        required_integrations=["payroll"],
        required_permissions=["expenses:read", "expenses:write", "workflow:execute"],
    )


def create_lead_scoring_template() -> AgentTemplate:
    """Create lead scoring template."""
    workflow = WorkflowDefinition(
        id="wf-lead-scoring",
        name="Lead Scoring Workflow",
        description="AI-powered lead qualification and scoring",
        nodes=[
            NodeConfig(
                id="trigger-1",
                type=NodeType.TRIGGER,
                name="New Lead",
                description="Triggered when new lead is created",
                config={"trigger_type": "webhook", "source": "crm"},
                position={"x": 100, "y": 100},
                outputs=["enrich-1"],
            ),
            NodeConfig(
                id="enrich-1",
                type=NodeType.INTEGRATION,
                name="Enrich Lead Data",
                description="Pull additional data from sources",
                config={"integrations": ["clearbit", "linkedin"], "fields": ["company_size", "industry", "revenue"]},
                position={"x": 300, "y": 100},
                inputs=["trigger-1"],
                outputs=["score-1"],
            ),
            NodeConfig(
                id="score-1",
                type=NodeType.AI,
                name="Calculate Lead Score",
                description="ML-based lead scoring",
                config={
                    "model": "lead-scorer",
                    "features": ["company_size", "industry", "engagement", "website_visits"],
                },
                position={"x": 500, "y": 100},
                inputs=["enrich-1"],
                outputs=["segment-1"],
            ),
            NodeConfig(
                id="segment-1",
                type=NodeType.CONDITION,
                name="Segment Lead",
                description="Route based on score",
                config={"thresholds": {"hot": 80, "warm": 50, "cold": 0}},
                position={"x": 700, "y": 100},
                inputs=["score-1"],
                outputs=["hot-1", "warm-1", "cold-1"],
            ),
            NodeConfig(
                id="hot-1",
                type=NodeType.ACTION,
                name="Priority Assignment",
                description="Assign to senior sales rep",
                config={"assignment": "round_robin", "team": "senior_sales"},
                position={"x": 900, "y": 50},
                inputs=["segment-1"],
                outputs=["notify-sales-1"],
            ),
            NodeConfig(
                id="warm-1",
                type=NodeType.ACTION,
                name="Nurture Sequence",
                description="Add to nurture campaign",
                config={"campaign": "warm_leads", "sequence": "standard"},
                position={"x": 900, "y": 150},
                inputs=["segment-1"],
            ),
            NodeConfig(
                id="cold-1",
                type=NodeType.ACTION,
                name="Marketing Queue",
                description="Add to marketing automation",
                config={"list": "cold_leads", "drip_campaign": True},
                position={"x": 900, "y": 250},
                inputs=["segment-1"],
            ),
            NodeConfig(
                id="notify-sales-1",
                type=NodeType.NOTIFICATION,
                name="Alert Sales",
                description="Notify assigned rep",
                config={"channels": ["slack", "email"], "priority": "high"},
                position={"x": 1100, "y": 50},
                inputs=["hot-1"],
            ),
        ],
        edges=[
            EdgeConfig(id="e1", source="trigger-1", target="enrich-1"),
            EdgeConfig(id="e2", source="enrich-1", target="score-1"),
            EdgeConfig(id="e3", source="score-1", target="segment-1"),
            EdgeConfig(id="e4", source="segment-1", target="hot-1", label="Hot (80+)", condition="score >= 80"),
            EdgeConfig(id="e5", source="segment-1", target="warm-1", label="Warm (50-79)", condition="score >= 50"),
            EdgeConfig(id="e6", source="segment-1", target="cold-1", label="Cold (<50)", condition="score < 50"),
            EdgeConfig(id="e7", source="hot-1", target="notify-sales-1"),
        ],
    )
    
    return AgentTemplate(
        id="tpl-lead-scoring",
        name="Lead Scoring Agent",
        description="Automatically score and qualify leads using AI, with intelligent routing to sales teams.",
        category=TemplateCategory.SALES,
        difficulty=TemplateDifficulty.INTERMEDIATE,
        workflow=workflow,
        tags=["leads", "scoring", "sales", "qualification", "ai"],
        icon="target",
        color="#3b82f6",
        estimated_setup_time=40,
        required_integrations=["salesforce", "clearbit"],
        required_permissions=["leads:read", "leads:write", "workflow:execute"],
    )


def create_bank_reconciliation_template() -> AgentTemplate:
    """Create bank reconciliation template."""
    workflow = WorkflowDefinition(
        id="wf-bank-reconciliation",
        name="Bank Reconciliation Workflow",
        description="Automated bank statement matching",
        nodes=[
            NodeConfig(
                id="trigger-1",
                type=NodeType.TRIGGER,
                name="Daily Schedule",
                description="Run daily at 6 AM",
                config={"trigger_type": "schedule", "cron": "0 6 * * *"},
                position={"x": 100, "y": 100},
                outputs=["fetch-1"],
            ),
            NodeConfig(
                id="fetch-1",
                type=NodeType.INTEGRATION,
                name="Fetch Bank Transactions",
                description="Pull transactions from bank",
                config={"integration": "plaid", "days_back": 1},
                position={"x": 300, "y": 100},
                inputs=["trigger-1"],
                outputs=["match-1"],
            ),
            NodeConfig(
                id="match-1",
                type=NodeType.AI,
                name="Auto-Match Transactions",
                description="AI-powered transaction matching",
                config={
                    "model": "transaction-matcher",
                    "confidence_threshold": 0.95,
                    "match_fields": ["amount", "date", "description"],
                },
                position={"x": 500, "y": 100},
                inputs=["fetch-1"],
                outputs=["review-check-1"],
            ),
            NodeConfig(
                id="review-check-1",
                type=NodeType.CONDITION,
                name="Confidence Check",
                description="Route low-confidence matches for review",
                config={"condition": "confidence < 0.95"},
                position={"x": 700, "y": 100},
                inputs=["match-1"],
                outputs=["review-1", "apply-1"],
            ),
            NodeConfig(
                id="review-1",
                type=NodeType.HUMAN_REVIEW,
                name="Manual Review",
                description="Review uncertain matches",
                config={"assignee_role": "accountant", "batch_mode": True},
                position={"x": 900, "y": 50},
                inputs=["review-check-1"],
                outputs=["apply-1"],
            ),
            NodeConfig(
                id="apply-1",
                type=NodeType.INTEGRATION,
                name="Apply Reconciliation",
                description="Update accounting system",
                config={"integration": "quickbooks", "action": "reconcile"},
                position={"x": 1100, "y": 100},
                inputs=["review-check-1", "review-1"],
                outputs=["report-1"],
            ),
            NodeConfig(
                id="report-1",
                type=NodeType.ACTION,
                name="Generate Report",
                description="Create reconciliation report",
                config={"template": "reconciliation_summary", "format": "pdf"},
                position={"x": 1300, "y": 100},
                inputs=["apply-1"],
            ),
        ],
        edges=[
            EdgeConfig(id="e1", source="trigger-1", target="fetch-1"),
            EdgeConfig(id="e2", source="fetch-1", target="match-1"),
            EdgeConfig(id="e3", source="match-1", target="review-check-1"),
            EdgeConfig(id="e4", source="review-check-1", target="review-1", condition="confidence < 0.95"),
            EdgeConfig(id="e5", source="review-check-1", target="apply-1", condition="confidence >= 0.95"),
            EdgeConfig(id="e6", source="review-1", target="apply-1"),
            EdgeConfig(id="e7", source="apply-1", target="report-1"),
        ],
    )
    
    return AgentTemplate(
        id="tpl-bank-reconciliation",
        name="Bank Reconciliation Agent",
        description="Automate daily bank reconciliation with AI-powered transaction matching.",
        category=TemplateCategory.FINANCIAL,
        difficulty=TemplateDifficulty.ADVANCED,
        workflow=workflow,
        tags=["banking", "reconciliation", "automation", "accounting"],
        icon="bank",
        color="#8b5cf6",
        estimated_setup_time=60,
        required_integrations=["plaid", "quickbooks"],
        required_permissions=["banking:read", "transactions:write", "workflow:execute"],
    )


def create_contract_renewal_template() -> AgentTemplate:
    """Create contract renewal template."""
    workflow = WorkflowDefinition(
        id="wf-contract-renewal",
        name="Contract Renewal Workflow",
        description="Proactive contract renewal management",
        nodes=[
            NodeConfig(
                id="trigger-1",
                type=NodeType.TRIGGER,
                name="Renewal Check",
                description="Daily check for upcoming renewals",
                config={"trigger_type": "schedule", "cron": "0 9 * * 1"},
                position={"x": 100, "y": 100},
                outputs=["scan-1"],
            ),
            NodeConfig(
                id="scan-1",
                type=NodeType.ACTION,
                name="Scan Contracts",
                description="Find contracts expiring in 90 days",
                config={"query": "expiry_date BETWEEN NOW() AND NOW() + 90 DAYS"},
                position={"x": 300, "y": 100},
                inputs=["trigger-1"],
                outputs=["analyze-1"],
            ),
            NodeConfig(
                id="analyze-1",
                type=NodeType.AI,
                name="Account Health Analysis",
                description="Analyze customer health and usage",
                config={
                    "model": "account-health",
                    "metrics": ["usage", "support_tickets", "nps", "payment_history"],
                },
                position={"x": 500, "y": 100},
                inputs=["scan-1"],
                outputs=["risk-check-1"],
            ),
            NodeConfig(
                id="risk-check-1",
                type=NodeType.CONDITION,
                name="Churn Risk Assessment",
                description="Identify at-risk accounts",
                config={"thresholds": {"high_risk": 0.7, "medium_risk": 0.4}},
                position={"x": 700, "y": 100},
                inputs=["analyze-1"],
                outputs=["escalate-1", "standard-1", "auto-1"],
            ),
            NodeConfig(
                id="escalate-1",
                type=NodeType.ACTION,
                name="Escalate to CS",
                description="Assign to customer success for intervention",
                config={"assignment": "customer_success_manager", "priority": "urgent"},
                position={"x": 900, "y": 50},
                inputs=["risk-check-1"],
            ),
            NodeConfig(
                id="standard-1",
                type=NodeType.ACTION,
                name="Standard Renewal",
                description="Send renewal proposal",
                config={"template": "renewal_proposal", "discount": "loyalty_5"},
                position={"x": 900, "y": 150},
                inputs=["risk-check-1"],
            ),
            NodeConfig(
                id="auto-1",
                type=NodeType.ACTION,
                name="Auto Renewal",
                description="Process automatic renewal",
                config={"action": "auto_renew", "notify_customer": True},
                position={"x": 900, "y": 250},
                inputs=["risk-check-1"],
            ),
        ],
        edges=[
            EdgeConfig(id="e1", source="trigger-1", target="scan-1"),
            EdgeConfig(id="e2", source="scan-1", target="analyze-1"),
            EdgeConfig(id="e3", source="analyze-1", target="risk-check-1"),
            EdgeConfig(id="e4", source="risk-check-1", target="escalate-1", label="High Risk", condition="risk >= 0.7"),
            EdgeConfig(id="e5", source="risk-check-1", target="standard-1", label="Medium Risk", condition="risk >= 0.4"),
            EdgeConfig(id="e6", source="risk-check-1", target="auto-1", label="Low Risk", condition="risk < 0.4"),
        ],
    )
    
    return AgentTemplate(
        id="tpl-contract-renewal",
        name="Contract Renewal Agent",
        description="Proactively manage contract renewals with AI-powered churn prediction.",
        category=TemplateCategory.SALES,
        difficulty=TemplateDifficulty.ADVANCED,
        workflow=workflow,
        tags=["contracts", "renewal", "churn", "customer-success"],
        icon="file-signature",
        color="#ec4899",
        estimated_setup_time=50,
        required_integrations=["salesforce"],
        required_permissions=["contracts:read", "contracts:write", "workflow:execute"],
    )


def create_employee_onboarding_template() -> AgentTemplate:
    """Create employee onboarding template."""
    workflow = WorkflowDefinition(
        id="wf-employee-onboarding",
        name="Employee Onboarding Workflow",
        description="Automated new hire onboarding",
        nodes=[
            NodeConfig(
                id="trigger-1",
                type=NodeType.TRIGGER,
                name="New Hire Accepted",
                description="Triggered when offer is accepted",
                config={"trigger_type": "event", "event": "offer_accepted"},
                position={"x": 100, "y": 100},
                outputs=["setup-1"],
            ),
            NodeConfig(
                id="setup-1",
                type=NodeType.ACTION,
                name="Create Accounts",
                description="Provision email, Slack, etc.",
                config={"systems": ["email", "slack", "github", "notion"]},
                position={"x": 300, "y": 100},
                inputs=["trigger-1"],
                outputs=["equipment-1"],
            ),
            NodeConfig(
                id="equipment-1",
                type=NodeType.ACTION,
                name="Order Equipment",
                description="Request laptop and equipment",
                config={"template": "standard_dev_setup", "approval_required": False},
                position={"x": 500, "y": 100},
                inputs=["setup-1"],
                outputs=["access-1"],
            ),
            NodeConfig(
                id="access-1",
                type=NodeType.ACTION,
                name="Grant Access",
                description="Set up role-based access",
                config={"role_template": "{{employee.role}}", "manager_approval": True},
                position={"x": 700, "y": 100},
                inputs=["equipment-1"],
                outputs=["welcome-1"],
            ),
            NodeConfig(
                id="welcome-1",
                type=NodeType.NOTIFICATION,
                name="Welcome Package",
                description="Send welcome email and materials",
                config={"template": "welcome_email", "include_handbook": True},
                position={"x": 900, "y": 100},
                inputs=["access-1"],
                outputs=["schedule-1"],
            ),
            NodeConfig(
                id="schedule-1",
                type=NodeType.INTEGRATION,
                name="Schedule Meetings",
                description="Book onboarding meetings",
                config={
                    "integration": "google_calendar",
                    "meetings": ["hr_intro", "team_intro", "it_setup", "manager_1on1"],
                },
                position={"x": 1100, "y": 100},
                inputs=["welcome-1"],
                outputs=["task-1"],
            ),
            NodeConfig(
                id="task-1",
                type=NodeType.ACTION,
                name="Create Tasks",
                description="Create onboarding checklist",
                config={"template": "onboarding_tasks", "assignee": "new_hire"},
                position={"x": 1300, "y": 100},
                inputs=["schedule-1"],
            ),
        ],
        edges=[
            EdgeConfig(id="e1", source="trigger-1", target="setup-1"),
            EdgeConfig(id="e2", source="setup-1", target="equipment-1"),
            EdgeConfig(id="e3", source="equipment-1", target="access-1"),
            EdgeConfig(id="e4", source="access-1", target="welcome-1"),
            EdgeConfig(id="e5", source="welcome-1", target="schedule-1"),
            EdgeConfig(id="e6", source="schedule-1", target="task-1"),
        ],
    )
    
    return AgentTemplate(
        id="tpl-employee-onboarding",
        name="Employee Onboarding Agent",
        description="Streamline new hire onboarding with automated provisioning and scheduling.",
        category=TemplateCategory.HR,
        difficulty=TemplateDifficulty.INTERMEDIATE,
        workflow=workflow,
        tags=["hr", "onboarding", "employees", "automation"],
        icon="user-plus",
        color="#06b6d4",
        estimated_setup_time=60,
        required_integrations=["google_workspace", "slack"],
        required_permissions=["users:create", "access:manage", "workflow:execute"],
    )


def create_customer_health_monitoring_template() -> AgentTemplate:
    """Create customer health monitoring template."""
    workflow = WorkflowDefinition(
        id="wf-customer-health",
        name="Customer Health Monitoring",
        description="Proactive customer health tracking",
        nodes=[
            NodeConfig(
                id="trigger-1",
                type=NodeType.TRIGGER,
                name="Daily Health Check",
                description="Run daily health analysis",
                config={"trigger_type": "schedule", "cron": "0 8 * * *"},
                position={"x": 100, "y": 100},
                outputs=["gather-1"],
            ),
            NodeConfig(
                id="gather-1",
                type=NodeType.INTEGRATION,
                name="Gather Metrics",
                description="Collect customer data from multiple sources",
                config={
                    "sources": ["product_usage", "support_tickets", "billing", "nps"],
                },
                position={"x": 300, "y": 100},
                inputs=["trigger-1"],
                outputs=["score-1"],
            ),
            NodeConfig(
                id="score-1",
                type=NodeType.AI,
                name="Calculate Health Score",
                description="AI-powered health scoring",
                config={
                    "model": "customer-health",
                    "weights": {"usage": 0.4, "support": 0.2, "billing": 0.2, "engagement": 0.2},
                },
                position={"x": 500, "y": 100},
                inputs=["gather-1"],
                outputs=["detect-1"],
            ),
            NodeConfig(
                id="detect-1",
                type=NodeType.CONDITION,
                name="Detect Changes",
                description="Identify significant health changes",
                config={"threshold": 10, "direction": "decline"},
                position={"x": 700, "y": 100},
                inputs=["score-1"],
                outputs=["alert-1", "monitor-1"],
            ),
            NodeConfig(
                id="alert-1",
                type=NodeType.NOTIFICATION,
                name="Alert CSM",
                description="Notify customer success manager",
                config={"channels": ["slack", "email"], "priority": "high"},
                position={"x": 900, "y": 50},
                inputs=["detect-1"],
                outputs=["playbook-1"],
            ),
            NodeConfig(
                id="playbook-1",
                type=NodeType.ACTION,
                name="Suggest Playbook",
                description="Recommend intervention playbook",
                config={"ai_recommendation": True, "playbooks": ["engagement", "training", "executive_sponsor"]},
                position={"x": 1100, "y": 50},
                inputs=["alert-1"],
            ),
            NodeConfig(
                id="monitor-1",
                type=NodeType.ACTION,
                name="Update Dashboard",
                description="Update health dashboard",
                config={"dashboard": "customer_health", "metrics": ["score", "trend"]},
                position={"x": 900, "y": 150},
                inputs=["detect-1"],
            ),
        ],
        edges=[
            EdgeConfig(id="e1", source="trigger-1", target="gather-1"),
            EdgeConfig(id="e2", source="gather-1", target="score-1"),
            EdgeConfig(id="e3", source="score-1", target="detect-1"),
            EdgeConfig(id="e4", source="detect-1", target="alert-1", label="Decline", condition="change <= -10"),
            EdgeConfig(id="e5", source="detect-1", target="monitor-1", label="Stable"),
            EdgeConfig(id="e6", source="alert-1", target="playbook-1"),
        ],
    )
    
    return AgentTemplate(
        id="tpl-customer-health",
        name="Customer Health Monitor Agent",
        description="Continuously monitor customer health and proactively alert on risk signals.",
        category=TemplateCategory.CUSTOMER_SUCCESS,
        difficulty=TemplateDifficulty.ADVANCED,
        workflow=workflow,
        tags=["customer-success", "health", "churn", "monitoring"],
        icon="heart-pulse",
        color="#f43f5e",
        estimated_setup_time=45,
        required_integrations=["salesforce", "intercom"],
        required_permissions=["customers:read", "analytics:read", "workflow:execute"],
    )


# Initialize all templates
def get_all_templates() -> List[AgentTemplate]:
    """Get all pre-built templates."""
    return [
        create_invoice_processing_template(),
        create_expense_management_template(),
        create_lead_scoring_template(),
        create_bank_reconciliation_template(),
        create_contract_renewal_template(),
        create_employee_onboarding_template(),
        create_customer_health_monitoring_template(),
    ]


class TemplateLibrary:
    """Template library manager."""
    
    def __init__(self):
        self._templates: Dict[str, AgentTemplate] = {}
        self._custom_templates: Dict[str, Dict[str, AgentTemplate]] = {}  # by tenant
        self.logger = structlog.get_logger()
        
        # Initialize with built-in templates
        for template in get_all_templates():
            self._templates[template.id] = template
    
    def get_template(self, template_id: str) -> Optional[AgentTemplate]:
        """Get template by ID."""
        return self._templates.get(template_id)
    
    def list_templates(
        self,
        category: Optional[TemplateCategory] = None,
        difficulty: Optional[TemplateDifficulty] = None,
        search: Optional[str] = None,
    ) -> List[AgentTemplate]:
        """List templates with filters."""
        templates = list(self._templates.values())
        
        if category:
            templates = [t for t in templates if t.category == category]
        
        if difficulty:
            templates = [t for t in templates if t.difficulty == difficulty]
        
        if search:
            search_lower = search.lower()
            templates = [
                t for t in templates
                if search_lower in t.name.lower()
                or search_lower in t.description.lower()
                or any(search_lower in tag for tag in t.tags)
            ]
        
        return sorted(templates, key=lambda t: (-t.use_count, t.name))
    
    def get_categories(self) -> List[Dict[str, Any]]:
        """Get all categories with counts."""
        counts: Dict[TemplateCategory, int] = {}
        
        for template in self._templates.values():
            counts[template.category] = counts.get(template.category, 0) + 1
        
        return [
            {
                "id": cat.value,
                "name": cat.value.replace("_", " ").title(),
                "count": counts.get(cat, 0),
            }
            for cat in TemplateCategory
        ]
    
    def create_custom_template(
        self,
        tenant_id: str,
        name: str,
        description: str,
        category: TemplateCategory,
        workflow: WorkflowDefinition,
        **kwargs
    ) -> AgentTemplate:
        """Create a custom template for a tenant."""
        template = AgentTemplate(
            id=f"tpl-custom-{uuid.uuid4().hex[:8]}",
            name=name,
            description=description,
            category=category,
            difficulty=kwargs.get("difficulty", TemplateDifficulty.INTERMEDIATE),
            workflow=workflow,
            author=kwargs.get("author", tenant_id),
            is_official=False,
            is_public=kwargs.get("is_public", False),
            tags=kwargs.get("tags", []),
        )
        
        if tenant_id not in self._custom_templates:
            self._custom_templates[tenant_id] = {}
        
        self._custom_templates[tenant_id][template.id] = template
        
        self.logger.info(
            "custom_template_created",
            template_id=template.id,
            tenant_id=tenant_id
        )
        
        return template
    
    def increment_use_count(self, template_id: str):
        """Increment template use count."""
        template = self._templates.get(template_id)
        if template:
            template.use_count += 1


# Global template library instance
_template_library: Optional[TemplateLibrary] = None


def get_template_library() -> TemplateLibrary:
    """Get the global template library instance."""
    global _template_library
    if _template_library is None:
        _template_library = TemplateLibrary()
    return _template_library
