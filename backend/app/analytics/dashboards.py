"""
Dashboard System
Pre-built and custom dashboards with widgets.
"""
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import uuid
import structlog

logger = structlog.get_logger()


class WidgetType(str, Enum):
    """Types of dashboard widgets."""
    KPI_CARD = "kpi_card"
    LINE_CHART = "line_chart"
    BAR_CHART = "bar_chart"
    PIE_CHART = "pie_chart"
    AREA_CHART = "area_chart"
    TABLE = "table"
    GAUGE = "gauge"
    HEATMAP = "heatmap"
    MAP = "map"
    TEXT = "text"
    ALERT_LIST = "alert_list"
    PROGRESS = "progress"


class DashboardType(str, Enum):
    """Types of dashboards."""
    EXECUTIVE = "executive"
    FINANCIAL = "financial"
    SALES = "sales"
    OPERATIONS = "operations"
    CUSTOMER_HEALTH = "customer_health"
    AGENT_PERFORMANCE = "agent_performance"
    CUSTOM = "custom"


@dataclass
class WidgetConfig:
    """Configuration for a dashboard widget."""
    id: str
    type: WidgetType
    title: str
    
    # Position and size
    x: int = 0
    y: int = 0
    width: int = 4
    height: int = 3
    
    # Data source
    metric_names: List[str] = field(default_factory=list)
    query: Optional[str] = None
    
    # Display options
    options: Dict[str, Any] = field(default_factory=dict)
    
    # Refresh
    refresh_interval_seconds: int = 300
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type.value,
            "title": self.title,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "metric_names": self.metric_names,
            "query": self.query,
            "options": self.options,
            "refresh_interval_seconds": self.refresh_interval_seconds,
        }


@dataclass
class Dashboard:
    """A dashboard configuration."""
    id: str
    name: str
    description: str
    type: DashboardType
    
    # Widgets
    widgets: List[WidgetConfig] = field(default_factory=list)
    
    # Layout
    columns: int = 12
    row_height: int = 60
    
    # Access
    is_default: bool = False
    is_public: bool = False
    tenant_id: Optional[str] = None
    owner_id: Optional[str] = None
    
    # Metadata
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "type": self.type.value,
            "widgets": [w.to_dict() for w in self.widgets],
            "columns": self.columns,
            "row_height": self.row_height,
            "is_default": self.is_default,
            "is_public": self.is_public,
            "tags": self.tags,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


def create_executive_dashboard() -> Dashboard:
    """Create executive overview dashboard."""
    return Dashboard(
        id="dashboard-executive",
        name="Executive Overview",
        description="High-level business metrics and insights",
        type=DashboardType.EXECUTIVE,
        is_default=True,
        widgets=[
            WidgetConfig(
                id="w-revenue",
                type=WidgetType.KPI_CARD,
                title="Total Revenue",
                x=0, y=0, width=3, height=2,
                metric_names=["revenue"],
                options={"format": "currency", "trend": True, "icon": "💰"},
            ),
            WidgetConfig(
                id="w-profit",
                type=WidgetType.KPI_CARD,
                title="Net Profit",
                x=3, y=0, width=3, height=2,
                metric_names=["profit"],
                options={"format": "currency", "trend": True, "icon": "📈"},
            ),
            WidgetConfig(
                id="w-customers",
                type=WidgetType.KPI_CARD,
                title="Active Customers",
                x=6, y=0, width=3, height=2,
                metric_names=["active_customers"],
                options={"format": "number", "trend": True, "icon": "👥"},
            ),
            WidgetConfig(
                id="w-efficiency",
                type=WidgetType.KPI_CARD,
                title="Operational Efficiency",
                x=9, y=0, width=3, height=2,
                metric_names=["efficiency_score"],
                options={"format": "percentage", "trend": True, "icon": "⚡"},
            ),
            WidgetConfig(
                id="w-revenue-trend",
                type=WidgetType.LINE_CHART,
                title="Revenue Trend",
                x=0, y=2, width=6, height=4,
                metric_names=["revenue", "profit"],
                options={"show_legend": True, "color_scheme": "blue-green"},
            ),
            WidgetConfig(
                id="w-department-breakdown",
                type=WidgetType.PIE_CHART,
                title="Expenses by Department",
                x=6, y=2, width=6, height=4,
                metric_names=["expenses_by_department"],
                options={"show_labels": True, "donut": True},
            ),
            WidgetConfig(
                id="w-alerts",
                type=WidgetType.ALERT_LIST,
                title="Recent Alerts",
                x=0, y=6, width=4, height=4,
                options={"max_items": 10, "severity_filter": ["critical", "high"]},
            ),
            WidgetConfig(
                id="w-goals-progress",
                type=WidgetType.PROGRESS,
                title="Goals Progress",
                x=4, y=6, width=8, height=4,
                metric_names=["goal_revenue", "goal_customers", "goal_efficiency"],
                options={"show_percentage": True},
            ),
        ],
    )


def create_financial_dashboard() -> Dashboard:
    """Create financial performance dashboard."""
    return Dashboard(
        id="dashboard-financial",
        name="Financial Performance",
        description="Detailed financial metrics and analysis",
        type=DashboardType.FINANCIAL,
        is_default=True,
        widgets=[
            WidgetConfig(
                id="w-revenue-total",
                type=WidgetType.KPI_CARD,
                title="Total Revenue",
                x=0, y=0, width=3, height=2,
                metric_names=["revenue"],
                options={"format": "currency", "trend": True},
            ),
            WidgetConfig(
                id="w-expenses-total",
                type=WidgetType.KPI_CARD,
                title="Total Expenses",
                x=3, y=0, width=3, height=2,
                metric_names=["expenses"],
                options={"format": "currency", "trend": True},
            ),
            WidgetConfig(
                id="w-profit-margin",
                type=WidgetType.GAUGE,
                title="Profit Margin",
                x=6, y=0, width=3, height=2,
                metric_names=["profit_margin"],
                options={"min": 0, "max": 50, "thresholds": [15, 25, 35]},
            ),
            WidgetConfig(
                id="w-cash-flow",
                type=WidgetType.KPI_CARD,
                title="Cash Flow",
                x=9, y=0, width=3, height=2,
                metric_names=["cash_flow"],
                options={"format": "currency", "trend": True},
            ),
            WidgetConfig(
                id="w-revenue-expenses",
                type=WidgetType.AREA_CHART,
                title="Revenue vs Expenses",
                x=0, y=2, width=8, height=4,
                metric_names=["revenue", "expenses"],
                options={"stacked": False, "fill": 0.3},
            ),
            WidgetConfig(
                id="w-expense-categories",
                type=WidgetType.BAR_CHART,
                title="Expense Categories",
                x=8, y=2, width=4, height=4,
                metric_names=["expense_categories"],
                options={"horizontal": True, "sorted": True},
            ),
            WidgetConfig(
                id="w-accounts-receivable",
                type=WidgetType.TABLE,
                title="Accounts Receivable Aging",
                x=0, y=6, width=6, height=4,
                query="SELECT * FROM ar_aging ORDER BY age_days DESC LIMIT 10",
                options={"columns": ["customer", "amount", "age_days", "status"]},
            ),
            WidgetConfig(
                id="w-accounts-payable",
                type=WidgetType.TABLE,
                title="Accounts Payable",
                x=6, y=6, width=6, height=4,
                query="SELECT * FROM ap_summary ORDER BY due_date LIMIT 10",
                options={"columns": ["vendor", "amount", "due_date", "status"]},
            ),
        ],
    )


def create_agent_performance_dashboard() -> Dashboard:
    """Create agent performance dashboard."""
    return Dashboard(
        id="dashboard-agents",
        name="Agent Performance",
        description="AI agent execution metrics and performance",
        type=DashboardType.AGENT_PERFORMANCE,
        is_default=True,
        widgets=[
            WidgetConfig(
                id="w-total-executions",
                type=WidgetType.KPI_CARD,
                title="Total Executions",
                x=0, y=0, width=3, height=2,
                metric_names=["agent_executions"],
                options={"format": "number", "trend": True, "icon": "🤖"},
            ),
            WidgetConfig(
                id="w-success-rate",
                type=WidgetType.GAUGE,
                title="Success Rate",
                x=3, y=0, width=3, height=2,
                metric_names=["agent_success_rate"],
                options={"min": 0, "max": 100, "thresholds": [80, 90, 95], "format": "percentage"},
            ),
            WidgetConfig(
                id="w-avg-duration",
                type=WidgetType.KPI_CARD,
                title="Avg Processing Time",
                x=6, y=0, width=3, height=2,
                metric_names=["agent_duration"],
                options={"format": "duration", "unit": "seconds", "trend": True},
            ),
            WidgetConfig(
                id="w-error-count",
                type=WidgetType.KPI_CARD,
                title="Total Errors",
                x=9, y=0, width=3, height=2,
                metric_names=["agent_errors"],
                options={"format": "number", "trend": True, "icon": "⚠️"},
            ),
            WidgetConfig(
                id="w-executions-timeline",
                type=WidgetType.LINE_CHART,
                title="Executions Over Time",
                x=0, y=2, width=8, height=4,
                metric_names=["agent_executions", "agent_errors"],
                options={"show_legend": True, "granularity": "hour"},
            ),
            WidgetConfig(
                id="w-agent-breakdown",
                type=WidgetType.PIE_CHART,
                title="Executions by Agent Type",
                x=8, y=2, width=4, height=4,
                metric_names=["executions_by_agent"],
                options={"donut": True},
            ),
            WidgetConfig(
                id="w-top-agents",
                type=WidgetType.TABLE,
                title="Top Performing Agents",
                x=0, y=6, width=6, height=4,
                metric_names=["agent_performance"],
                options={"columns": ["agent", "executions", "success_rate", "avg_duration"]},
            ),
            WidgetConfig(
                id="w-recent-errors",
                type=WidgetType.ALERT_LIST,
                title="Recent Errors",
                x=6, y=6, width=6, height=4,
                metric_names=["agent_errors"],
                options={"max_items": 10, "show_timestamp": True},
            ),
        ],
    )


def create_sales_dashboard() -> Dashboard:
    """Create sales analytics dashboard."""
    return Dashboard(
        id="dashboard-sales",
        name="Sales Analytics",
        description="Sales performance and pipeline metrics",
        type=DashboardType.SALES,
        is_default=True,
        widgets=[
            WidgetConfig(
                id="w-total-sales",
                type=WidgetType.KPI_CARD,
                title="Total Sales",
                x=0, y=0, width=3, height=2,
                metric_names=["total_sales"],
                options={"format": "currency", "trend": True, "icon": "💵"},
            ),
            WidgetConfig(
                id="w-deals-won",
                type=WidgetType.KPI_CARD,
                title="Deals Won",
                x=3, y=0, width=3, height=2,
                metric_names=["deals_won"],
                options={"format": "number", "trend": True, "icon": "🏆"},
            ),
            WidgetConfig(
                id="w-conversion-rate",
                type=WidgetType.GAUGE,
                title="Conversion Rate",
                x=6, y=0, width=3, height=2,
                metric_names=["conversion_rate"],
                options={"min": 0, "max": 100, "thresholds": [10, 20, 30]},
            ),
            WidgetConfig(
                id="w-avg-deal-size",
                type=WidgetType.KPI_CARD,
                title="Avg Deal Size",
                x=9, y=0, width=3, height=2,
                metric_names=["avg_deal_size"],
                options={"format": "currency", "trend": True},
            ),
            WidgetConfig(
                id="w-sales-pipeline",
                type=WidgetType.BAR_CHART,
                title="Sales Pipeline",
                x=0, y=2, width=6, height=4,
                metric_names=["pipeline_stages"],
                options={"horizontal": True, "color_scheme": "gradient"},
            ),
            WidgetConfig(
                id="w-sales-trend",
                type=WidgetType.AREA_CHART,
                title="Sales Trend",
                x=6, y=2, width=6, height=4,
                metric_names=["monthly_sales"],
                options={"fill": 0.3, "show_goal": True},
            ),
            WidgetConfig(
                id="w-top-performers",
                type=WidgetType.TABLE,
                title="Top Sales Reps",
                x=0, y=6, width=6, height=4,
                metric_names=["sales_rep_performance"],
                options={"columns": ["rep", "sales", "deals", "conversion"]},
            ),
            WidgetConfig(
                id="w-products-sold",
                type=WidgetType.PIE_CHART,
                title="Sales by Product",
                x=6, y=6, width=6, height=4,
                metric_names=["sales_by_product"],
                options={"donut": True, "show_labels": True},
            ),
        ],
    )


def create_operations_dashboard() -> Dashboard:
    """Create operations dashboard."""
    return Dashboard(
        id="dashboard-operations",
        name="Operational Efficiency",
        description="Operational metrics and document processing",
        type=DashboardType.OPERATIONS,
        is_default=True,
        widgets=[
            WidgetConfig(
                id="w-docs-processed",
                type=WidgetType.KPI_CARD,
                title="Documents Processed",
                x=0, y=0, width=3, height=2,
                metric_names=["documents_processed"],
                options={"format": "number", "trend": True, "icon": "📄"},
            ),
            WidgetConfig(
                id="w-queue-size",
                type=WidgetType.KPI_CARD,
                title="Queue Size",
                x=3, y=0, width=3, height=2,
                metric_names=["queue_size"],
                options={"format": "number", "trend": True, "icon": "📋"},
            ),
            WidgetConfig(
                id="w-processing-time",
                type=WidgetType.KPI_CARD,
                title="Avg Processing Time",
                x=6, y=0, width=3, height=2,
                metric_names=["processing_time"],
                options={"format": "duration", "unit": "seconds", "trend": True},
            ),
            WidgetConfig(
                id="w-accuracy",
                type=WidgetType.GAUGE,
                title="Extraction Accuracy",
                x=9, y=0, width=3, height=2,
                metric_names=["extraction_accuracy"],
                options={"min": 0, "max": 100, "thresholds": [85, 92, 97]},
            ),
            WidgetConfig(
                id="w-throughput",
                type=WidgetType.LINE_CHART,
                title="Processing Throughput",
                x=0, y=2, width=8, height=4,
                metric_names=["documents_per_hour"],
                options={"granularity": "hour", "show_average": True},
            ),
            WidgetConfig(
                id="w-doc-types",
                type=WidgetType.PIE_CHART,
                title="Document Types",
                x=8, y=2, width=4, height=4,
                metric_names=["documents_by_type"],
                options={"donut": True},
            ),
            WidgetConfig(
                id="w-recent-errors",
                type=WidgetType.TABLE,
                title="Processing Errors",
                x=0, y=6, width=6, height=4,
                metric_names=["processing_errors"],
                options={"columns": ["document", "error", "timestamp", "status"]},
            ),
            WidgetConfig(
                id="w-system-health",
                type=WidgetType.HEATMAP,
                title="System Health",
                x=6, y=6, width=6, height=4,
                metric_names=["system_health"],
                options={"color_scheme": "red-green"},
            ),
        ],
    )


class DashboardManager:
    """
    Dashboard manager.
    
    Manages dashboard creation, customization, and data retrieval.
    """
    
    def __init__(self):
        self._dashboards: Dict[str, Dashboard] = {}
        self._custom_dashboards: Dict[str, Dict[str, Dashboard]] = {}  # by tenant
        self.logger = structlog.get_logger()
        
        # Initialize default dashboards
        self._init_default_dashboards()
    
    def _init_default_dashboards(self):
        """Initialize default dashboards."""
        defaults = [
            create_executive_dashboard(),
            create_financial_dashboard(),
            create_agent_performance_dashboard(),
            create_sales_dashboard(),
            create_operations_dashboard(),
        ]
        
        for dashboard in defaults:
            self._dashboards[dashboard.id] = dashboard
    
    def get_dashboard(self, dashboard_id: str) -> Optional[Dashboard]:
        """Get a dashboard by ID."""
        return self._dashboards.get(dashboard_id)
    
    def list_dashboards(
        self,
        tenant_id: Optional[str] = None,
        include_defaults: bool = True,
    ) -> List[Dashboard]:
        """List available dashboards."""
        dashboards = []
        
        if include_defaults:
            dashboards.extend([d for d in self._dashboards.values() if d.is_default])
        
        if tenant_id and tenant_id in self._custom_dashboards:
            dashboards.extend(self._custom_dashboards[tenant_id].values())
        
        return dashboards
    
    def create_custom_dashboard(
        self,
        name: str,
        description: str,
        tenant_id: str,
        owner_id: str,
        widgets: List[WidgetConfig] = None,
        copy_from: Optional[str] = None,
    ) -> Dashboard:
        """Create a custom dashboard."""
        dashboard_id = f"dashboard-custom-{uuid.uuid4().hex[:8]}"
        
        # Copy from existing if specified
        if copy_from and copy_from in self._dashboards:
            source = self._dashboards[copy_from]
            widgets = [
                WidgetConfig(
                    id=f"w-{uuid.uuid4().hex[:8]}",
                    type=w.type,
                    title=w.title,
                    x=w.x, y=w.y, width=w.width, height=w.height,
                    metric_names=w.metric_names.copy(),
                    query=w.query,
                    options=w.options.copy(),
                )
                for w in source.widgets
            ]
        
        dashboard = Dashboard(
            id=dashboard_id,
            name=name,
            description=description,
            type=DashboardType.CUSTOM,
            widgets=widgets or [],
            tenant_id=tenant_id,
            owner_id=owner_id,
        )
        
        if tenant_id not in self._custom_dashboards:
            self._custom_dashboards[tenant_id] = {}
        
        self._custom_dashboards[tenant_id][dashboard_id] = dashboard
        
        self.logger.info(
            "dashboard_created",
            dashboard_id=dashboard_id,
            tenant_id=tenant_id
        )
        
        return dashboard
    
    def update_dashboard(
        self,
        dashboard_id: str,
        tenant_id: str,
        **updates
    ) -> Optional[Dashboard]:
        """Update a custom dashboard."""
        if tenant_id not in self._custom_dashboards:
            return None
        
        dashboard = self._custom_dashboards[tenant_id].get(dashboard_id)
        if not dashboard:
            return None
        
        # Update allowed fields
        allowed_fields = ['name', 'description', 'widgets', 'tags']
        for field_name, value in updates.items():
            if field_name in allowed_fields:
                setattr(dashboard, field_name, value)
        
        dashboard.updated_at = datetime.utcnow()
        
        return dashboard
    
    def add_widget(
        self,
        dashboard_id: str,
        tenant_id: str,
        widget: WidgetConfig,
    ) -> bool:
        """Add a widget to a dashboard."""
        if tenant_id not in self._custom_dashboards:
            return False
        
        dashboard = self._custom_dashboards[tenant_id].get(dashboard_id)
        if not dashboard:
            return False
        
        dashboard.widgets.append(widget)
        dashboard.updated_at = datetime.utcnow()
        
        return True
    
    def remove_widget(
        self,
        dashboard_id: str,
        tenant_id: str,
        widget_id: str,
    ) -> bool:
        """Remove a widget from a dashboard."""
        if tenant_id not in self._custom_dashboards:
            return False
        
        dashboard = self._custom_dashboards[tenant_id].get(dashboard_id)
        if not dashboard:
            return False
        
        dashboard.widgets = [w for w in dashboard.widgets if w.id != widget_id]
        dashboard.updated_at = datetime.utcnow()
        
        return True
    
    def delete_dashboard(self, dashboard_id: str, tenant_id: str) -> bool:
        """Delete a custom dashboard."""
        if tenant_id not in self._custom_dashboards:
            return False
        
        if dashboard_id in self._custom_dashboards[tenant_id]:
            del self._custom_dashboards[tenant_id][dashboard_id]
            return True
        
        return False


# Global dashboard manager instance
_dashboard_manager: Optional[DashboardManager] = None


def get_dashboard_manager() -> DashboardManager:
    """Get the global dashboard manager instance."""
    global _dashboard_manager
    if _dashboard_manager is None:
        _dashboard_manager = DashboardManager()
    return _dashboard_manager
