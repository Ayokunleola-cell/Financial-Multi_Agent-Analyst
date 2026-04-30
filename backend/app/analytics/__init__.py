"""
Analytics Package
Comprehensive analytics, dashboards, and reporting system.
"""
from app.analytics.engine import (
    MetricType,
    AggregationType,
    TimeGranularity,
    MetricPoint,
    MetricSeries,
    KPI,
    Anomaly,
    Trend,
    MetricsCollector,
    AnomalyDetector,
    TrendAnalyzer,
    AnalyticsEngine,
    get_analytics_engine,
)

from app.analytics.insights import (
    InsightPriority,
    InsightCategory,
    Insight,
    InsightReport,
    InsightEngine,
    get_insight_engine,
)

from app.analytics.dashboards import (
    WidgetType,
    DashboardType,
    WidgetConfig,
    Dashboard,
    DashboardManager,
    get_dashboard_manager,
)

from app.analytics.reports import (
    ReportFormat,
    ReportFrequency,
    ReportStatus,
    ReportSection,
    ReportTemplate,
    ScheduledReport,
    GeneratedReport,
    ReportGenerator,
    get_report_generator,
)

__all__ = [
    # Engine - Metric types
    "MetricType",
    "AggregationType",
    "TimeGranularity",
    # Engine - Data structures
    "MetricPoint",
    "MetricSeries",
    "KPI",
    "Anomaly",
    "Trend",
    # Engine - Classes
    "MetricsCollector",
    "AnomalyDetector",
    "TrendAnalyzer",
    "AnalyticsEngine",
    "get_analytics_engine",
    # Insights
    "InsightPriority",
    "InsightCategory",
    "Insight",
    "InsightReport",
    "InsightEngine",
    "get_insight_engine",
    # Dashboards
    "WidgetType",
    "DashboardType",
    "WidgetConfig",
    "Dashboard",
    "DashboardManager",
    "get_dashboard_manager",
    # Reports
    "ReportFormat",
    "ReportFrequency",
    "ReportStatus",
    "ReportSection",
    "ReportTemplate",
    "ScheduledReport",
    "GeneratedReport",
    "ReportGenerator",
    "get_report_generator",
]
