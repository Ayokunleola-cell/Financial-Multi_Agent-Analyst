"""
Report Generation System
Generate, schedule, and export reports in various formats.
"""
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import uuid
import io
import json
import structlog

logger = structlog.get_logger()


class ReportFormat(str, Enum):
    """Report output formats."""
    PDF = "pdf"
    EXCEL = "excel"
    CSV = "csv"
    JSON = "json"
    HTML = "html"


class ReportFrequency(str, Enum):
    """Report scheduling frequencies."""
    ONCE = "once"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"


class ReportStatus(str, Enum):
    """Report generation status."""
    PENDING = "pending"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"
    SCHEDULED = "scheduled"


@dataclass
class ReportSection:
    """A section within a report."""
    id: str
    title: str
    content_type: str  # text, table, chart, kpi_grid
    content: Any
    order: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "content_type": self.content_type,
            "content": self.content,
            "order": self.order,
        }


@dataclass
class ReportTemplate:
    """Template for generating reports."""
    id: str
    name: str
    description: str
    
    # Sections
    sections: List[ReportSection] = field(default_factory=list)
    
    # Data sources
    dashboard_ids: List[str] = field(default_factory=list)
    metric_names: List[str] = field(default_factory=list)
    
    # Format options
    default_format: ReportFormat = ReportFormat.PDF
    available_formats: List[ReportFormat] = field(default_factory=lambda: [ReportFormat.PDF, ReportFormat.EXCEL])
    
    # Styling
    logo_url: Optional[str] = None
    color_scheme: str = "default"
    
    # Metadata
    is_default: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "sections": [s.to_dict() for s in self.sections],
            "default_format": self.default_format.value,
            "available_formats": [f.value for f in self.available_formats],
            "is_default": self.is_default,
        }


@dataclass
class ScheduledReport:
    """A scheduled report configuration."""
    id: str
    template_id: str
    name: str
    
    # Schedule
    frequency: ReportFrequency
    day_of_week: Optional[int] = None  # 0=Monday, for weekly
    day_of_month: Optional[int] = None  # For monthly
    time_of_day: str = "08:00"  # 24h format
    timezone: str = "UTC"
    
    # Output
    format: ReportFormat = ReportFormat.PDF
    
    # Distribution
    recipients: List[str] = field(default_factory=list)
    send_email: bool = True
    save_to_storage: bool = True
    
    # Status
    is_active: bool = True
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    
    # Ownership
    tenant_id: Optional[str] = None
    created_by: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "template_id": self.template_id,
            "name": self.name,
            "frequency": self.frequency.value,
            "time_of_day": self.time_of_day,
            "timezone": self.timezone,
            "format": self.format.value,
            "recipients": self.recipients,
            "is_active": self.is_active,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "next_run": self.next_run.isoformat() if self.next_run else None,
        }


@dataclass
class GeneratedReport:
    """A generated report instance."""
    id: str
    template_id: str
    name: str
    
    # Content
    format: ReportFormat
    content: bytes = b""
    file_path: Optional[str] = None
    file_size: int = 0
    
    # Metadata
    generated_at: datetime = field(default_factory=datetime.utcnow)
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None
    
    # Status
    status: ReportStatus = ReportStatus.COMPLETED
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "template_id": self.template_id,
            "name": self.name,
            "format": self.format.value,
            "file_size": self.file_size,
            "generated_at": self.generated_at.isoformat(),
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "status": self.status.value,
            "error": self.error,
        }


def create_executive_report_template() -> ReportTemplate:
    """Create executive summary report template."""
    return ReportTemplate(
        id="rpt-executive",
        name="Executive Summary Report",
        description="High-level business overview for leadership",
        sections=[
            ReportSection(
                id="s-cover",
                title="Executive Summary Report",
                content_type="text",
                content="A comprehensive overview of business performance",
                order=0,
            ),
            ReportSection(
                id="s-kpis",
                title="Key Performance Indicators",
                content_type="kpi_grid",
                content=["revenue", "profit", "customers", "efficiency"],
                order=1,
            ),
            ReportSection(
                id="s-trends",
                title="Performance Trends",
                content_type="chart",
                content={"chart_type": "line", "metrics": ["revenue", "expenses"]},
                order=2,
            ),
            ReportSection(
                id="s-insights",
                title="AI-Generated Insights",
                content_type="text",
                content="{{ai_insights}}",
                order=3,
            ),
            ReportSection(
                id="s-recommendations",
                title="Recommendations",
                content_type="text",
                content="{{recommendations}}",
                order=4,
            ),
        ],
        dashboard_ids=["dashboard-executive"],
        is_default=True,
    )


def create_financial_report_template() -> ReportTemplate:
    """Create financial report template."""
    return ReportTemplate(
        id="rpt-financial",
        name="Financial Performance Report",
        description="Detailed financial analysis and statements",
        sections=[
            ReportSection(
                id="s-cover",
                title="Financial Performance Report",
                content_type="text",
                content="Detailed financial analysis for the reporting period",
                order=0,
            ),
            ReportSection(
                id="s-summary",
                title="Financial Summary",
                content_type="kpi_grid",
                content=["revenue", "expenses", "profit", "cash_flow"],
                order=1,
            ),
            ReportSection(
                id="s-income",
                title="Income Statement",
                content_type="table",
                content={"query": "income_statement"},
                order=2,
            ),
            ReportSection(
                id="s-expenses",
                title="Expense Breakdown",
                content_type="chart",
                content={"chart_type": "bar", "metrics": ["expense_categories"]},
                order=3,
            ),
            ReportSection(
                id="s-ar",
                title="Accounts Receivable",
                content_type="table",
                content={"query": "ar_aging"},
                order=4,
            ),
            ReportSection(
                id="s-ap",
                title="Accounts Payable",
                content_type="table",
                content={"query": "ap_summary"},
                order=5,
            ),
            ReportSection(
                id="s-forecast",
                title="Financial Forecast",
                content_type="text",
                content="{{financial_forecast}}",
                order=6,
            ),
        ],
        dashboard_ids=["dashboard-financial"],
        is_default=True,
    )


def create_agent_performance_report_template() -> ReportTemplate:
    """Create agent performance report template."""
    return ReportTemplate(
        id="rpt-agents",
        name="Agent Performance Report",
        description="AI agent execution and performance metrics",
        sections=[
            ReportSection(
                id="s-cover",
                title="Agent Performance Report",
                content_type="text",
                content="Analysis of AI agent performance and reliability",
                order=0,
            ),
            ReportSection(
                id="s-summary",
                title="Performance Summary",
                content_type="kpi_grid",
                content=["executions", "success_rate", "avg_duration", "errors"],
                order=1,
            ),
            ReportSection(
                id="s-timeline",
                title="Execution Timeline",
                content_type="chart",
                content={"chart_type": "line", "metrics": ["executions_by_hour"]},
                order=2,
            ),
            ReportSection(
                id="s-agents",
                title="Agent Breakdown",
                content_type="table",
                content={"query": "agent_performance"},
                order=3,
            ),
            ReportSection(
                id="s-errors",
                title="Error Analysis",
                content_type="table",
                content={"query": "agent_errors"},
                order=4,
            ),
            ReportSection(
                id="s-recommendations",
                title="Optimization Recommendations",
                content_type="text",
                content="{{agent_recommendations}}",
                order=5,
            ),
        ],
        dashboard_ids=["dashboard-agents"],
        is_default=True,
    )


class ReportGenerator:
    """
    Report generation system.
    
    Generates reports in various formats from templates and data.
    """
    
    def __init__(self):
        self._templates: Dict[str, ReportTemplate] = {}
        self._schedules: Dict[str, ScheduledReport] = {}
        self._generated: Dict[str, GeneratedReport] = {}
        self.logger = structlog.get_logger()
        
        # Initialize default templates
        self._init_default_templates()
    
    def _init_default_templates(self):
        """Initialize default report templates."""
        defaults = [
            create_executive_report_template(),
            create_financial_report_template(),
            create_agent_performance_report_template(),
        ]
        
        for template in defaults:
            self._templates[template.id] = template
    
    def get_template(self, template_id: str) -> Optional[ReportTemplate]:
        """Get a report template."""
        return self._templates.get(template_id)
    
    def list_templates(self) -> List[ReportTemplate]:
        """List all report templates."""
        return list(self._templates.values())
    
    async def generate_report(
        self,
        template_id: str,
        format: ReportFormat = ReportFormat.PDF,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None,
        data: Optional[Dict[str, Any]] = None,
    ) -> GeneratedReport:
        """Generate a report from a template."""
        template = self._templates.get(template_id)
        if not template:
            raise ValueError(f"Template {template_id} not found")
        
        report_id = f"report-{uuid.uuid4().hex[:12]}"
        
        # Set default period
        if not period_end:
            period_end = datetime.utcnow()
        if not period_start:
            period_start = period_end - timedelta(days=30)
        
        self.logger.info(
            "generating_report",
            report_id=report_id,
            template_id=template_id,
            format=format.value
        )
        
        try:
            # Generate content based on format
            if format == ReportFormat.PDF:
                content = await self._generate_pdf(template, data, period_start, period_end)
            elif format == ReportFormat.EXCEL:
                content = await self._generate_excel(template, data, period_start, period_end)
            elif format == ReportFormat.CSV:
                content = await self._generate_csv(template, data, period_start, period_end)
            elif format == ReportFormat.JSON:
                content = await self._generate_json(template, data, period_start, period_end)
            elif format == ReportFormat.HTML:
                content = await self._generate_html(template, data, period_start, period_end)
            else:
                content = b""
            
            report = GeneratedReport(
                id=report_id,
                template_id=template_id,
                name=f"{template.name} - {period_end.strftime('%Y-%m-%d')}",
                format=format,
                content=content,
                file_size=len(content),
                period_start=period_start,
                period_end=period_end,
                status=ReportStatus.COMPLETED,
            )
            
            self._generated[report_id] = report
            
            self.logger.info(
                "report_generated",
                report_id=report_id,
                file_size=len(content)
            )
            
            return report
        
        except Exception as e:
            self.logger.error("report_generation_failed", error=str(e))
            
            return GeneratedReport(
                id=report_id,
                template_id=template_id,
                name=template.name,
                format=format,
                status=ReportStatus.FAILED,
                error=str(e),
            )
    
    async def _generate_pdf(
        self,
        template: ReportTemplate,
        data: Optional[Dict],
        start: datetime,
        end: datetime,
    ) -> bytes:
        """Generate PDF report."""
        # In production, use a library like ReportLab or WeasyPrint
        # For now, return a placeholder
        
        content = f"""
        REPORT: {template.name}
        Generated: {datetime.utcnow().isoformat()}
        Period: {start.date()} to {end.date()}
        
        Sections:
        """
        
        for section in sorted(template.sections, key=lambda s: s.order):
            content += f"\n\n{section.title}\n{'='*len(section.title)}\n"
            if section.content_type == "text":
                content += str(section.content)
            elif section.content_type == "kpi_grid":
                content += f"KPIs: {', '.join(section.content)}"
            elif section.content_type == "chart":
                content += f"Chart: {section.content.get('chart_type', 'unknown')}"
            elif section.content_type == "table":
                content += f"Table: {section.content.get('query', 'data')}"
        
        return content.encode('utf-8')
    
    async def _generate_excel(
        self,
        template: ReportTemplate,
        data: Optional[Dict],
        start: datetime,
        end: datetime,
    ) -> bytes:
        """Generate Excel report."""
        # In production, use openpyxl
        # For now, return CSV-like content
        
        lines = [
            f"Report: {template.name}",
            f"Generated: {datetime.utcnow().isoformat()}",
            f"Period: {start.date()} to {end.date()}",
            "",
        ]
        
        for section in sorted(template.sections, key=lambda s: s.order):
            lines.append(section.title)
            if section.content_type == "kpi_grid":
                lines.append(",".join(section.content))
            lines.append("")
        
        return "\n".join(lines).encode('utf-8')
    
    async def _generate_csv(
        self,
        template: ReportTemplate,
        data: Optional[Dict],
        start: datetime,
        end: datetime,
    ) -> bytes:
        """Generate CSV report."""
        lines = [
            "Metric,Value,Period Start,Period End",
        ]
        
        if data:
            for key, value in data.items():
                lines.append(f"{key},{value},{start.date()},{end.date()}")
        
        return "\n".join(lines).encode('utf-8')
    
    async def _generate_json(
        self,
        template: ReportTemplate,
        data: Optional[Dict],
        start: datetime,
        end: datetime,
    ) -> bytes:
        """Generate JSON report."""
        report_data = {
            "report": template.name,
            "generated_at": datetime.utcnow().isoformat(),
            "period": {
                "start": start.isoformat(),
                "end": end.isoformat(),
            },
            "sections": [s.to_dict() for s in template.sections],
            "data": data or {},
        }
        
        return json.dumps(report_data, indent=2).encode('utf-8')
    
    async def _generate_html(
        self,
        template: ReportTemplate,
        data: Optional[Dict],
        start: datetime,
        end: datetime,
    ) -> bytes:
        """Generate HTML report."""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{template.name}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                h1 {{ color: #6366f1; }}
                h2 {{ color: #333; border-bottom: 1px solid #eee; padding-bottom: 10px; }}
                .metadata {{ color: #666; font-size: 0.9em; margin-bottom: 30px; }}
                .section {{ margin-bottom: 40px; }}
            </style>
        </head>
        <body>
            <h1>{template.name}</h1>
            <div class="metadata">
                <p>Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}</p>
                <p>Period: {start.strftime('%Y-%m-%d')} to {end.strftime('%Y-%m-%d')}</p>
            </div>
        """
        
        for section in sorted(template.sections, key=lambda s: s.order):
            html += f"""
            <div class="section">
                <h2>{section.title}</h2>
                <p>{section.content if section.content_type == 'text' else f'[{section.content_type}]'}</p>
            </div>
            """
        
        html += """
        </body>
        </html>
        """
        
        return html.encode('utf-8')
    
    def schedule_report(
        self,
        template_id: str,
        name: str,
        frequency: ReportFrequency,
        recipients: List[str],
        format: ReportFormat = ReportFormat.PDF,
        time_of_day: str = "08:00",
        tenant_id: Optional[str] = None,
        created_by: Optional[str] = None,
    ) -> ScheduledReport:
        """Schedule a recurring report."""
        schedule_id = f"schedule-{uuid.uuid4().hex[:8]}"
        
        # Calculate next run
        next_run = self._calculate_next_run(frequency, time_of_day)
        
        schedule = ScheduledReport(
            id=schedule_id,
            template_id=template_id,
            name=name,
            frequency=frequency,
            time_of_day=time_of_day,
            format=format,
            recipients=recipients,
            next_run=next_run,
            tenant_id=tenant_id,
            created_by=created_by,
        )
        
        self._schedules[schedule_id] = schedule
        
        self.logger.info(
            "report_scheduled",
            schedule_id=schedule_id,
            frequency=frequency.value,
            next_run=next_run.isoformat()
        )
        
        return schedule
    
    def _calculate_next_run(
        self,
        frequency: ReportFrequency,
        time_of_day: str,
    ) -> datetime:
        """Calculate next run time."""
        now = datetime.utcnow()
        hour, minute = map(int, time_of_day.split(":"))
        
        if frequency == ReportFrequency.DAILY:
            next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if next_run <= now:
                next_run += timedelta(days=1)
        
        elif frequency == ReportFrequency.WEEKLY:
            days_ahead = 7 - now.weekday()  # Monday = 0
            next_run = now + timedelta(days=days_ahead)
            next_run = next_run.replace(hour=hour, minute=minute, second=0, microsecond=0)
        
        elif frequency == ReportFrequency.MONTHLY:
            if now.day <= 1:
                next_run = now.replace(day=1, hour=hour, minute=minute, second=0, microsecond=0)
            else:
                # First day of next month
                if now.month == 12:
                    next_run = now.replace(year=now.year + 1, month=1, day=1)
                else:
                    next_run = now.replace(month=now.month + 1, day=1)
                next_run = next_run.replace(hour=hour, minute=minute, second=0, microsecond=0)
        
        else:
            next_run = now + timedelta(hours=1)
        
        return next_run
    
    def list_schedules(self, tenant_id: Optional[str] = None) -> List[ScheduledReport]:
        """List scheduled reports."""
        schedules = list(self._schedules.values())
        
        if tenant_id:
            schedules = [s for s in schedules if s.tenant_id == tenant_id]
        
        return schedules
    
    def get_generated_report(self, report_id: str) -> Optional[GeneratedReport]:
        """Get a generated report."""
        return self._generated.get(report_id)
    
    def list_generated_reports(
        self,
        template_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[GeneratedReport]:
        """List generated reports."""
        reports = list(self._generated.values())
        
        if template_id:
            reports = [r for r in reports if r.template_id == template_id]
        
        # Sort by generation date
        reports = sorted(reports, key=lambda r: r.generated_at, reverse=True)
        
        return reports[:limit]


# Global report generator instance
_report_generator: Optional[ReportGenerator] = None


def get_report_generator() -> ReportGenerator:
    """Get the global report generator instance."""
    global _report_generator
    if _report_generator is None:
        _report_generator = ReportGenerator()
    return _report_generator
