"""
Analytics API Endpoints
REST API for analytics, dashboards, and reports.
"""
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Query, BackgroundTasks
from pydantic import BaseModel, Field
import structlog

from app.analytics import (
    get_analytics_engine,
    get_insight_engine,
    get_dashboard_manager,
    get_report_generator,
    AggregationType,
    WidgetType,
    WidgetConfig,
    ReportFormat,
    ReportFrequency,
)

logger = structlog.get_logger()
router = APIRouter(prefix="/analytics", tags=["Analytics"])


# ============================================================
# Request/Response Models
# ============================================================

class MetricRecordRequest(BaseModel):
    """Record a metric value."""
    name: str = Field(..., min_length=1, max_length=100)
    value: float
    labels: Dict[str, str] = {}


class KPIResponse(BaseModel):
    """KPI response model."""
    id: str
    name: str
    description: str
    current_value: Optional[float]
    previous_value: Optional[float]
    change_percent: Optional[float]
    target: Optional[float]
    status: str
    unit: str
    format_type: str
    trend_direction: str


class AnomalyResponse(BaseModel):
    """Anomaly response model."""
    id: str
    metric_name: str
    detected_at: str
    severity: str
    expected_value: float
    actual_value: float
    deviation_percent: float
    description: str
    possible_causes: List[str]
    recommended_actions: List[str]


class TrendResponse(BaseModel):
    """Trend response model."""
    metric_name: str
    direction: str
    slope: float
    confidence: float
    period_days: int
    forecast_next_value: Optional[float]
    forecast_next_period: Optional[str]


class DashboardResponse(BaseModel):
    """Dashboard response model."""
    id: str
    name: str
    description: str
    type: str
    widgets: List[Dict[str, Any]]
    columns: int
    row_height: int
    is_default: bool
    tags: List[str]


class CreateDashboardRequest(BaseModel):
    """Request to create a custom dashboard."""
    name: str = Field(..., min_length=2, max_length=100)
    description: str = Field(..., max_length=500)
    copy_from: Optional[str] = None


class AddWidgetRequest(BaseModel):
    """Request to add a widget to a dashboard."""
    type: str
    title: str = Field(..., min_length=1, max_length=100)
    x: int = 0
    y: int = 0
    width: int = 4
    height: int = 3
    metric_names: List[str] = []
    options: Dict[str, Any] = {}


class ReportTemplateResponse(BaseModel):
    """Report template response."""
    id: str
    name: str
    description: str
    default_format: str
    available_formats: List[str]
    is_default: bool


class GenerateReportRequest(BaseModel):
    """Request to generate a report."""
    template_id: str
    format: str = "pdf"
    period_days: int = 30


class ScheduleReportRequest(BaseModel):
    """Request to schedule a recurring report."""
    template_id: str
    name: str = Field(..., min_length=2, max_length=100)
    frequency: str = "weekly"
    format: str = "pdf"
    time_of_day: str = "08:00"
    recipients: List[str] = []


class InsightReportResponse(BaseModel):
    """Insight report response."""
    id: str
    title: str
    period: str
    executive_summary: str
    key_insights: List[Dict[str, Any]]
    kpis: List[Dict[str, Any]]
    trends: List[Dict[str, Any]]
    anomalies: List[Dict[str, Any]]
    forecasts: Dict[str, Any]
    questions_to_explore: List[str]
    generated_at: str


# ============================================================
# Metrics Endpoints
# ============================================================

@router.post("/metrics")
async def record_metric(request: MetricRecordRequest):
    """Record a metric value."""
    engine = get_analytics_engine()
    engine.record_metric(request.name, request.value, request.labels)
    
    return {"status": "recorded", "metric": request.name}


@router.get("/metrics/{metric_name}")
async def get_metric(
    metric_name: str,
    aggregation: str = Query("last", description="Aggregation method"),
    days: int = Query(30, description="Time range in days"),
):
    """Get aggregated metric value."""
    engine = get_analytics_engine()
    
    try:
        agg_type = AggregationType(aggregation)
    except ValueError:
        agg_type = AggregationType.LAST
    
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(days=days)
    
    value = engine.collector.get_aggregated(metric_name, agg_type, start_time, end_time)
    
    return {
        "metric_name": metric_name,
        "value": value,
        "aggregation": aggregation,
        "period_days": days,
    }


# ============================================================
# KPI Endpoints
# ============================================================

@router.get("/kpis")
async def list_kpis():
    """Get all KPIs with current values."""
    engine = get_analytics_engine()
    kpis = engine.get_kpis()
    
    return {"kpis": kpis, "count": len(kpis)}


@router.get("/kpis/{kpi_id}")
async def get_kpi(kpi_id: str):
    """Get a specific KPI."""
    engine = get_analytics_engine()
    kpi = engine.collector.get_kpi(kpi_id)
    
    if not kpi:
        raise HTTPException(status_code=404, detail="KPI not found")
    
    return kpi.to_dict()


# ============================================================
# Anomaly & Trend Endpoints
# ============================================================

@router.get("/anomalies")
async def list_anomalies(
    metric_names: Optional[str] = Query(None, description="Comma-separated metric names"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
):
    """Get detected anomalies."""
    engine = get_analytics_engine()
    
    names = metric_names.split(",") if metric_names else None
    anomalies = engine.get_anomalies(names)
    
    if severity:
        anomalies = [a for a in anomalies if a.get("severity") == severity]
    
    return {"anomalies": anomalies, "count": len(anomalies)}


@router.get("/trends")
async def list_trends(
    metric_names: Optional[str] = Query(None, description="Comma-separated metric names"),
):
    """Get metric trends."""
    engine = get_analytics_engine()
    
    names = metric_names.split(",") if metric_names else None
    trends = engine.get_trends(names)
    
    return {"trends": trends, "count": len(trends)}


# ============================================================
# Dashboard Endpoints
# ============================================================

@router.get("/dashboards")
async def list_dashboards(
    tenant_id: Optional[str] = None,
    include_defaults: bool = True,
):
    """List available dashboards."""
    manager = get_dashboard_manager()
    dashboards = manager.list_dashboards(tenant_id, include_defaults)
    
    return {
        "dashboards": [d.to_dict() for d in dashboards],
        "count": len(dashboards),
    }


@router.get("/dashboards/{dashboard_id}")
async def get_dashboard(dashboard_id: str):
    """Get a specific dashboard."""
    manager = get_dashboard_manager()
    dashboard = manager.get_dashboard(dashboard_id)
    
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    return dashboard.to_dict()


@router.get("/dashboards/{dashboard_id}/data")
async def get_dashboard_data(
    dashboard_id: str,
    days: int = Query(30, description="Time range in days"),
):
    """Get data for a dashboard."""
    manager = get_dashboard_manager()
    dashboard = manager.get_dashboard(dashboard_id)
    
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    engine = get_analytics_engine()
    data = engine.get_dashboard_data(dashboard.type.value, days)
    
    return {
        "dashboard_id": dashboard_id,
        "period_days": days,
        "data": data,
    }


@router.post("/dashboards")
async def create_dashboard(
    request: CreateDashboardRequest,
    tenant_id: str = Query(..., description="Tenant ID"),
    user_id: str = Query(..., description="User ID"),
):
    """Create a custom dashboard."""
    manager = get_dashboard_manager()
    
    dashboard = manager.create_custom_dashboard(
        name=request.name,
        description=request.description,
        tenant_id=tenant_id,
        owner_id=user_id,
        copy_from=request.copy_from,
    )
    
    return dashboard.to_dict()


@router.post("/dashboards/{dashboard_id}/widgets")
async def add_widget(
    dashboard_id: str,
    request: AddWidgetRequest,
    tenant_id: str = Query(..., description="Tenant ID"),
):
    """Add a widget to a dashboard."""
    import uuid
    
    manager = get_dashboard_manager()
    
    try:
        widget_type = WidgetType(request.type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid widget type: {request.type}")
    
    widget = WidgetConfig(
        id=f"w-{uuid.uuid4().hex[:8]}",
        type=widget_type,
        title=request.title,
        x=request.x,
        y=request.y,
        width=request.width,
        height=request.height,
        metric_names=request.metric_names,
        options=request.options,
    )
    
    success = manager.add_widget(dashboard_id, tenant_id, widget)
    
    if not success:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    return {"status": "added", "widget": widget.to_dict()}


@router.delete("/dashboards/{dashboard_id}/widgets/{widget_id}")
async def remove_widget(
    dashboard_id: str,
    widget_id: str,
    tenant_id: str = Query(..., description="Tenant ID"),
):
    """Remove a widget from a dashboard."""
    manager = get_dashboard_manager()
    success = manager.remove_widget(dashboard_id, tenant_id, widget_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Dashboard or widget not found")
    
    return {"status": "removed", "widget_id": widget_id}


@router.delete("/dashboards/{dashboard_id}")
async def delete_dashboard(
    dashboard_id: str,
    tenant_id: str = Query(..., description="Tenant ID"),
):
    """Delete a custom dashboard."""
    manager = get_dashboard_manager()
    success = manager.delete_dashboard(dashboard_id, tenant_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    return {"status": "deleted", "dashboard_id": dashboard_id}


# ============================================================
# Insights Endpoints
# ============================================================

@router.get("/insights")
async def generate_insights(
    dashboard_type: str = Query("executive", description="Dashboard type for insights"),
    days: int = Query(30, description="Time range in days"),
):
    """Generate AI-powered insights."""
    engine = get_insight_engine()
    report = await engine.generate_insights(dashboard_type, days)
    
    return report.to_dict()


@router.get("/insights/{report_id}")
async def get_insight_report(report_id: str):
    """Get a cached insight report."""
    engine = get_insight_engine()
    report = engine.get_cached_report(report_id)
    
    if not report:
        raise HTTPException(status_code=404, detail="Insight report not found")
    
    return report.to_dict()


# ============================================================
# Report Endpoints
# ============================================================

@router.get("/reports/templates")
async def list_report_templates():
    """List available report templates."""
    generator = get_report_generator()
    templates = generator.list_templates()
    
    return {
        "templates": [t.to_dict() for t in templates],
        "count": len(templates),
    }


@router.get("/reports/templates/{template_id}")
async def get_report_template(template_id: str):
    """Get a specific report template."""
    generator = get_report_generator()
    template = generator.get_template(template_id)
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    return template.to_dict()


@router.post("/reports/generate")
async def generate_report(
    request: GenerateReportRequest,
    background_tasks: BackgroundTasks,
):
    """Generate a report."""
    generator = get_report_generator()
    
    try:
        format_enum = ReportFormat(request.format)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid format: {request.format}")
    
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(days=request.period_days)
    
    report = await generator.generate_report(
        template_id=request.template_id,
        format=format_enum,
        period_start=start_time,
        period_end=end_time,
    )
    
    return report.to_dict()


@router.get("/reports/generated")
async def list_generated_reports(
    template_id: Optional[str] = None,
    limit: int = Query(50, le=100),
):
    """List generated reports."""
    generator = get_report_generator()
    reports = generator.list_generated_reports(template_id, limit)
    
    return {
        "reports": [r.to_dict() for r in reports],
        "count": len(reports),
    }


@router.get("/reports/generated/{report_id}")
async def get_generated_report(report_id: str):
    """Get a generated report."""
    generator = get_report_generator()
    report = generator.get_generated_report(report_id)
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    return report.to_dict()


@router.get("/reports/generated/{report_id}/download")
async def download_report(report_id: str):
    """Download a generated report."""
    from fastapi.responses import Response
    
    generator = get_report_generator()
    report = generator.get_generated_report(report_id)
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    # Determine content type
    content_types = {
        ReportFormat.PDF: "application/pdf",
        ReportFormat.EXCEL: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ReportFormat.CSV: "text/csv",
        ReportFormat.JSON: "application/json",
        ReportFormat.HTML: "text/html",
    }
    
    content_type = content_types.get(report.format, "application/octet-stream")
    
    return Response(
        content=report.content,
        media_type=content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{report.name}.{report.format.value}"'
        }
    )


@router.post("/reports/schedule")
async def schedule_report(
    request: ScheduleReportRequest,
    tenant_id: str = Query(..., description="Tenant ID"),
    user_id: str = Query(..., description="User ID"),
):
    """Schedule a recurring report."""
    generator = get_report_generator()
    
    try:
        frequency_enum = ReportFrequency(request.frequency)
        format_enum = ReportFormat(request.format)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    schedule = generator.schedule_report(
        template_id=request.template_id,
        name=request.name,
        frequency=frequency_enum,
        format=format_enum,
        time_of_day=request.time_of_day,
        recipients=request.recipients,
        tenant_id=tenant_id,
        created_by=user_id,
    )
    
    return schedule.to_dict()


@router.get("/reports/schedules")
async def list_report_schedules(
    tenant_id: Optional[str] = None,
):
    """List scheduled reports."""
    generator = get_report_generator()
    schedules = generator.list_schedules(tenant_id)
    
    return {
        "schedules": [s.to_dict() for s in schedules],
        "count": len(schedules),
    }


# ============================================================
# Widget Types Endpoint
# ============================================================

@router.get("/widget-types")
async def list_widget_types():
    """List available widget types."""
    widget_types = [
        {
            "type": WidgetType.KPI_CARD.value,
            "name": "KPI Card",
            "description": "Display a single KPI with trend",
            "icon": "📊",
            "default_size": {"width": 3, "height": 2},
        },
        {
            "type": WidgetType.LINE_CHART.value,
            "name": "Line Chart",
            "description": "Time series visualization",
            "icon": "📈",
            "default_size": {"width": 6, "height": 4},
        },
        {
            "type": WidgetType.BAR_CHART.value,
            "name": "Bar Chart",
            "description": "Categorical comparison",
            "icon": "📊",
            "default_size": {"width": 6, "height": 4},
        },
        {
            "type": WidgetType.PIE_CHART.value,
            "name": "Pie Chart",
            "description": "Distribution visualization",
            "icon": "🥧",
            "default_size": {"width": 4, "height": 4},
        },
        {
            "type": WidgetType.AREA_CHART.value,
            "name": "Area Chart",
            "description": "Stacked time series",
            "icon": "📉",
            "default_size": {"width": 6, "height": 4},
        },
        {
            "type": WidgetType.TABLE.value,
            "name": "Table",
            "description": "Data table with sorting",
            "icon": "📋",
            "default_size": {"width": 6, "height": 4},
        },
        {
            "type": WidgetType.GAUGE.value,
            "name": "Gauge",
            "description": "Progress indicator",
            "icon": "⏱️",
            "default_size": {"width": 3, "height": 2},
        },
        {
            "type": WidgetType.HEATMAP.value,
            "name": "Heatmap",
            "description": "Matrix visualization",
            "icon": "🔥",
            "default_size": {"width": 6, "height": 4},
        },
        {
            "type": WidgetType.ALERT_LIST.value,
            "name": "Alert List",
            "description": "Recent alerts and notifications",
            "icon": "🔔",
            "default_size": {"width": 4, "height": 4},
        },
        {
            "type": WidgetType.PROGRESS.value,
            "name": "Progress",
            "description": "Goal progress bars",
            "icon": "🎯",
            "default_size": {"width": 6, "height": 3},
        },
    ]
    
    return {"widget_types": widget_types, "count": len(widget_types)}
