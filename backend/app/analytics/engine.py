"""
Analytics Engine
Core analytics and metrics system for the financial platform.
"""
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import statistics
import math
import uuid
import structlog

logger = structlog.get_logger()


class MetricType(str, Enum):
    """Types of metrics."""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


class AggregationType(str, Enum):
    """Aggregation methods."""
    SUM = "sum"
    AVG = "avg"
    MIN = "min"
    MAX = "max"
    COUNT = "count"
    LAST = "last"
    PERCENTILE_50 = "p50"
    PERCENTILE_90 = "p90"
    PERCENTILE_99 = "p99"


class TimeGranularity(str, Enum):
    """Time granularities for aggregation."""
    MINUTE = "minute"
    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    QUARTER = "quarter"
    YEAR = "year"


@dataclass
class MetricPoint:
    """A single metric data point."""
    timestamp: datetime
    value: float
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class MetricSeries:
    """A series of metric data points."""
    name: str
    metric_type: MetricType
    points: List[MetricPoint] = field(default_factory=list)
    labels: Dict[str, str] = field(default_factory=dict)
    
    def add_point(self, value: float, timestamp: Optional[datetime] = None, labels: Dict[str, str] = None):
        """Add a data point."""
        point = MetricPoint(
            timestamp=timestamp or datetime.utcnow(),
            value=value,
            labels=labels or {},
        )
        self.points.append(point)
    
    def get_values(self) -> List[float]:
        """Get all values."""
        return [p.value for p in self.points]
    
    def aggregate(self, method: AggregationType) -> float:
        """Aggregate values using specified method."""
        values = self.get_values()
        if not values:
            return 0.0
        
        if method == AggregationType.SUM:
            return sum(values)
        elif method == AggregationType.AVG:
            return statistics.mean(values)
        elif method == AggregationType.MIN:
            return min(values)
        elif method == AggregationType.MAX:
            return max(values)
        elif method == AggregationType.COUNT:
            return len(values)
        elif method == AggregationType.LAST:
            return values[-1]
        elif method == AggregationType.PERCENTILE_50:
            return statistics.median(values)
        elif method == AggregationType.PERCENTILE_90:
            sorted_values = sorted(values)
            idx = int(len(sorted_values) * 0.9)
            return sorted_values[min(idx, len(sorted_values) - 1)]
        elif method == AggregationType.PERCENTILE_99:
            sorted_values = sorted(values)
            idx = int(len(sorted_values) * 0.99)
            return sorted_values[min(idx, len(sorted_values) - 1)]
        
        return 0.0


@dataclass
class KPI:
    """Key Performance Indicator definition."""
    id: str
    name: str
    description: str
    
    # Calculation
    metric_name: str
    aggregation: AggregationType
    
    # Thresholds
    target: Optional[float] = None
    warning_threshold: Optional[float] = None
    critical_threshold: Optional[float] = None
    
    # Display
    unit: str = ""
    format_type: str = "number"  # number, currency, percentage
    trend_direction: str = "up"  # up = higher is better, down = lower is better
    
    # Current value
    current_value: Optional[float] = None
    previous_value: Optional[float] = None
    change_percent: Optional[float] = None
    status: str = "normal"  # normal, warning, critical
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "current_value": self.current_value,
            "previous_value": self.previous_value,
            "change_percent": self.change_percent,
            "target": self.target,
            "status": self.status,
            "unit": self.unit,
            "format_type": self.format_type,
            "trend_direction": self.trend_direction,
        }


@dataclass
class Anomaly:
    """Detected anomaly in metrics."""
    id: str
    metric_name: str
    detected_at: datetime
    severity: str  # low, medium, high, critical
    
    # Details
    expected_value: float
    actual_value: float
    deviation_percent: float
    
    # Context
    description: str
    possible_causes: List[str] = field(default_factory=list)
    recommended_actions: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "metric_name": self.metric_name,
            "detected_at": self.detected_at.isoformat(),
            "severity": self.severity,
            "expected_value": self.expected_value,
            "actual_value": self.actual_value,
            "deviation_percent": self.deviation_percent,
            "description": self.description,
            "possible_causes": self.possible_causes,
            "recommended_actions": self.recommended_actions,
        }


@dataclass
class Trend:
    """Detected trend in metrics."""
    metric_name: str
    direction: str  # up, down, stable
    slope: float
    confidence: float
    period_days: int
    forecast_next_value: Optional[float] = None
    forecast_next_period: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "metric_name": self.metric_name,
            "direction": self.direction,
            "slope": self.slope,
            "confidence": self.confidence,
            "period_days": self.period_days,
            "forecast_next_value": self.forecast_next_value,
            "forecast_next_period": self.forecast_next_period,
        }


class MetricsCollector:
    """
    Metrics collector and aggregator.
    
    Collects, stores, and aggregates metrics from various sources.
    """
    
    def __init__(self):
        self._series: Dict[str, MetricSeries] = {}
        self._kpis: Dict[str, KPI] = {}
        self.logger = structlog.get_logger()
    
    def record(
        self,
        name: str,
        value: float,
        metric_type: MetricType = MetricType.GAUGE,
        labels: Dict[str, str] = None,
        timestamp: Optional[datetime] = None,
    ):
        """Record a metric value."""
        if name not in self._series:
            self._series[name] = MetricSeries(
                name=name,
                metric_type=metric_type,
                labels=labels or {},
            )
        
        self._series[name].add_point(value, timestamp, labels)
    
    def increment(
        self,
        name: str,
        value: float = 1,
        labels: Dict[str, str] = None,
    ):
        """Increment a counter metric."""
        if name not in self._series:
            self._series[name] = MetricSeries(
                name=name,
                metric_type=MetricType.COUNTER,
                labels=labels or {},
            )
            self._series[name].add_point(0)
        
        current = self._series[name].points[-1].value if self._series[name].points else 0
        self._series[name].add_point(current + value, datetime.utcnow(), labels)
    
    def get_series(
        self,
        name: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> Optional[MetricSeries]:
        """Get a metric series with optional time filtering."""
        series = self._series.get(name)
        if not series:
            return None
        
        if start_time or end_time:
            filtered_points = [
                p for p in series.points
                if (not start_time or p.timestamp >= start_time)
                and (not end_time or p.timestamp <= end_time)
            ]
            return MetricSeries(
                name=series.name,
                metric_type=series.metric_type,
                points=filtered_points,
                labels=series.labels,
            )
        
        return series
    
    def get_aggregated(
        self,
        name: str,
        aggregation: AggregationType,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> float:
        """Get aggregated metric value."""
        series = self.get_series(name, start_time, end_time)
        if not series:
            return 0.0
        return series.aggregate(aggregation)
    
    def define_kpi(self, kpi: KPI):
        """Define a KPI."""
        self._kpis[kpi.id] = kpi
    
    def get_kpi(self, kpi_id: str) -> Optional[KPI]:
        """Get a KPI with current value calculated."""
        kpi = self._kpis.get(kpi_id)
        if not kpi:
            return None
        
        # Calculate current value
        now = datetime.utcnow()
        current = self.get_aggregated(
            kpi.metric_name,
            kpi.aggregation,
            start_time=now - timedelta(days=30),
            end_time=now,
        )
        
        # Calculate previous value
        previous = self.get_aggregated(
            kpi.metric_name,
            kpi.aggregation,
            start_time=now - timedelta(days=60),
            end_time=now - timedelta(days=30),
        )
        
        # Update KPI
        kpi.current_value = current
        kpi.previous_value = previous
        
        if previous > 0:
            kpi.change_percent = ((current - previous) / previous) * 100
        else:
            kpi.change_percent = 0
        
        # Determine status
        if kpi.critical_threshold and current >= kpi.critical_threshold:
            kpi.status = "critical"
        elif kpi.warning_threshold and current >= kpi.warning_threshold:
            kpi.status = "warning"
        else:
            kpi.status = "normal"
        
        return kpi
    
    def list_kpis(self) -> List[KPI]:
        """List all KPIs with current values."""
        return [self.get_kpi(kpi_id) for kpi_id in self._kpis]


class AnomalyDetector:
    """
    Anomaly detection for metrics.
    
    Uses statistical methods to detect anomalies in time-series data.
    """
    
    def __init__(self, collector: MetricsCollector):
        self.collector = collector
        self.logger = structlog.get_logger()
    
    def detect_anomalies(
        self,
        metric_name: str,
        lookback_days: int = 30,
        sensitivity: float = 2.0,  # Number of standard deviations
    ) -> List[Anomaly]:
        """Detect anomalies in a metric."""
        anomalies = []
        
        now = datetime.utcnow()
        series = self.collector.get_series(
            metric_name,
            start_time=now - timedelta(days=lookback_days),
            end_time=now,
        )
        
        if not series or len(series.points) < 10:
            return anomalies
        
        values = series.get_values()
        mean = statistics.mean(values)
        stdev = statistics.stdev(values) if len(values) > 1 else 0
        
        if stdev == 0:
            return anomalies
        
        # Check recent points
        recent_points = series.points[-5:]
        
        for point in recent_points:
            z_score = abs(point.value - mean) / stdev
            
            if z_score > sensitivity:
                deviation_percent = ((point.value - mean) / mean) * 100 if mean != 0 else 0
                
                # Determine severity
                if z_score > sensitivity * 2:
                    severity = "critical"
                elif z_score > sensitivity * 1.5:
                    severity = "high"
                elif z_score > sensitivity:
                    severity = "medium"
                else:
                    severity = "low"
                
                anomaly = Anomaly(
                    id=f"anomaly-{uuid.uuid4().hex[:8]}",
                    metric_name=metric_name,
                    detected_at=point.timestamp,
                    severity=severity,
                    expected_value=mean,
                    actual_value=point.value,
                    deviation_percent=deviation_percent,
                    description=f"{metric_name} deviates {abs(deviation_percent):.1f}% from expected",
                    possible_causes=self._suggest_causes(metric_name, deviation_percent > 0),
                    recommended_actions=self._suggest_actions(metric_name, severity),
                )
                
                anomalies.append(anomaly)
        
        return anomalies
    
    def _suggest_causes(self, metric_name: str, is_increase: bool) -> List[str]:
        """Suggest possible causes for an anomaly."""
        causes = []
        
        if "revenue" in metric_name.lower():
            if is_increase:
                causes = ["Seasonal surge", "Marketing campaign success", "New customer acquisition"]
            else:
                causes = ["Market conditions", "Customer churn", "Competitor activity"]
        elif "expense" in metric_name.lower():
            if is_increase:
                causes = ["Unexpected costs", "Vendor price increase", "Operational inefficiency"]
            else:
                causes = ["Cost optimization", "Contract renegotiation", "Process automation"]
        elif "agent" in metric_name.lower():
            if is_increase:
                causes = ["Traffic spike", "Complex requests", "Integration issues"]
            else:
                causes = ["Low activity", "Holiday period", "System improvements"]
        else:
            causes = ["Data quality issue", "External factor", "System change"]
        
        return causes
    
    def _suggest_actions(self, metric_name: str, severity: str) -> List[str]:
        """Suggest recommended actions for an anomaly."""
        actions = ["Investigate root cause", "Monitor closely for next 24 hours"]
        
        if severity in ["critical", "high"]:
            actions.insert(0, "Alert stakeholders immediately")
            actions.append("Consider escalation to management")
        
        return actions


class TrendAnalyzer:
    """
    Trend analysis for metrics.
    
    Identifies trends and provides forecasts.
    """
    
    def __init__(self, collector: MetricsCollector):
        self.collector = collector
        self.logger = structlog.get_logger()
    
    def analyze_trend(
        self,
        metric_name: str,
        period_days: int = 30,
    ) -> Optional[Trend]:
        """Analyze trend for a metric."""
        now = datetime.utcnow()
        series = self.collector.get_series(
            metric_name,
            start_time=now - timedelta(days=period_days),
            end_time=now,
        )
        
        if not series or len(series.points) < 5:
            return None
        
        # Simple linear regression
        n = len(series.points)
        x_values = list(range(n))
        y_values = series.get_values()
        
        x_mean = sum(x_values) / n
        y_mean = sum(y_values) / n
        
        numerator = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_values, y_values))
        denominator = sum((x - x_mean) ** 2 for x in x_values)
        
        if denominator == 0:
            slope = 0
        else:
            slope = numerator / denominator
        
        # Calculate R-squared (confidence)
        y_pred = [y_mean + slope * (x - x_mean) for x in x_values]
        ss_res = sum((y - yp) ** 2 for y, yp in zip(y_values, y_pred))
        ss_tot = sum((y - y_mean) ** 2 for y in y_values)
        
        if ss_tot == 0:
            r_squared = 1.0
        else:
            r_squared = 1 - (ss_res / ss_tot)
        
        # Determine direction
        if abs(slope) < 0.01:
            direction = "stable"
        elif slope > 0:
            direction = "up"
        else:
            direction = "down"
        
        # Forecast next value
        forecast = y_mean + slope * (n - x_mean + period_days / n)
        
        return Trend(
            metric_name=metric_name,
            direction=direction,
            slope=slope,
            confidence=max(0, min(1, r_squared)),
            period_days=period_days,
            forecast_next_value=forecast,
            forecast_next_period=f"Next {period_days} days",
        )


class AnalyticsEngine:
    """
    Main analytics engine.
    
    Coordinates metrics collection, analysis, and insight generation.
    """
    
    def __init__(self):
        self.collector = MetricsCollector()
        self.anomaly_detector = AnomalyDetector(self.collector)
        self.trend_analyzer = TrendAnalyzer(self.collector)
        self.logger = structlog.get_logger()
        
        # Initialize with default KPIs
        self._init_default_kpis()
    
    def _init_default_kpis(self):
        """Initialize default KPIs."""
        default_kpis = [
            KPI(
                id="total_revenue",
                name="Total Revenue",
                description="Total revenue in current period",
                metric_name="revenue",
                aggregation=AggregationType.SUM,
                unit="$",
                format_type="currency",
                trend_direction="up",
            ),
            KPI(
                id="total_expenses",
                name="Total Expenses",
                description="Total expenses in current period",
                metric_name="expenses",
                aggregation=AggregationType.SUM,
                unit="$",
                format_type="currency",
                trend_direction="down",
            ),
            KPI(
                id="profit_margin",
                name="Profit Margin",
                description="Net profit margin percentage",
                metric_name="profit_margin",
                aggregation=AggregationType.AVG,
                unit="%",
                format_type="percentage",
                trend_direction="up",
                warning_threshold=15,
                critical_threshold=10,
            ),
            KPI(
                id="agent_success_rate",
                name="Agent Success Rate",
                description="Percentage of successful agent executions",
                metric_name="agent_success_rate",
                aggregation=AggregationType.AVG,
                unit="%",
                format_type="percentage",
                trend_direction="up",
                warning_threshold=90,
                critical_threshold=80,
            ),
            KPI(
                id="documents_processed",
                name="Documents Processed",
                description="Number of documents processed",
                metric_name="documents_processed",
                aggregation=AggregationType.SUM,
                format_type="number",
                trend_direction="up",
            ),
            KPI(
                id="avg_processing_time",
                name="Avg Processing Time",
                description="Average document processing time",
                metric_name="processing_time",
                aggregation=AggregationType.AVG,
                unit="s",
                format_type="number",
                trend_direction="down",
            ),
        ]
        
        for kpi in default_kpis:
            self.collector.define_kpi(kpi)
    
    def record_metric(
        self,
        name: str,
        value: float,
        labels: Dict[str, str] = None,
    ):
        """Record a metric."""
        self.collector.record(name, value, labels=labels)
    
    def get_kpis(self) -> List[Dict[str, Any]]:
        """Get all KPIs with current values."""
        return [kpi.to_dict() for kpi in self.collector.list_kpis() if kpi]
    
    def get_anomalies(self, metric_names: List[str] = None) -> List[Dict[str, Any]]:
        """Detect anomalies in metrics."""
        if not metric_names:
            metric_names = list(self.collector._series.keys())
        
        all_anomalies = []
        for name in metric_names:
            anomalies = self.anomaly_detector.detect_anomalies(name)
            all_anomalies.extend([a.to_dict() for a in anomalies])
        
        return sorted(
            all_anomalies,
            key=lambda a: a["detected_at"],
            reverse=True
        )
    
    def get_trends(self, metric_names: List[str] = None) -> List[Dict[str, Any]]:
        """Get trends for metrics."""
        if not metric_names:
            metric_names = list(self.collector._series.keys())
        
        trends = []
        for name in metric_names:
            trend = self.trend_analyzer.analyze_trend(name)
            if trend:
                trends.append(trend.to_dict())
        
        return trends
    
    def get_dashboard_data(
        self,
        dashboard_type: str,
        time_range_days: int = 30,
    ) -> Dict[str, Any]:
        """Get data for a specific dashboard type."""
        now = datetime.utcnow()
        start_time = now - timedelta(days=time_range_days)
        
        if dashboard_type == "executive":
            return self._get_executive_dashboard(start_time, now)
        elif dashboard_type == "financial":
            return self._get_financial_dashboard(start_time, now)
        elif dashboard_type == "agent_performance":
            return self._get_agent_dashboard(start_time, now)
        elif dashboard_type == "operations":
            return self._get_operations_dashboard(start_time, now)
        else:
            return {"error": f"Unknown dashboard type: {dashboard_type}"}
    
    def _get_executive_dashboard(self, start_time: datetime, end_time: datetime) -> Dict:
        """Get executive dashboard data."""
        return {
            "kpis": self.get_kpis(),
            "trends": self.get_trends(),
            "anomalies": self.get_anomalies()[:5],  # Top 5 anomalies
            "summary": {
                "period": f"{start_time.date()} to {end_time.date()}",
                "status": "healthy",  # TODO: Calculate from KPIs
            },
        }
    
    def _get_financial_dashboard(self, start_time: datetime, end_time: datetime) -> Dict:
        """Get financial dashboard data."""
        return {
            "revenue": {
                "total": self.collector.get_aggregated("revenue", AggregationType.SUM, start_time, end_time),
                "trend": self.trend_analyzer.analyze_trend("revenue"),
            },
            "expenses": {
                "total": self.collector.get_aggregated("expenses", AggregationType.SUM, start_time, end_time),
                "trend": self.trend_analyzer.analyze_trend("expenses"),
            },
            "profit_margin": self.collector.get_aggregated("profit_margin", AggregationType.AVG, start_time, end_time),
            "anomalies": self.anomaly_detector.detect_anomalies("revenue"),
        }
    
    def _get_agent_dashboard(self, start_time: datetime, end_time: datetime) -> Dict:
        """Get agent performance dashboard data."""
        return {
            "total_executions": self.collector.get_aggregated("agent_executions", AggregationType.SUM, start_time, end_time),
            "success_rate": self.collector.get_aggregated("agent_success_rate", AggregationType.AVG, start_time, end_time),
            "avg_duration": self.collector.get_aggregated("agent_duration", AggregationType.AVG, start_time, end_time),
            "errors": self.collector.get_aggregated("agent_errors", AggregationType.SUM, start_time, end_time),
        }
    
    def _get_operations_dashboard(self, start_time: datetime, end_time: datetime) -> Dict:
        """Get operations dashboard data."""
        return {
            "documents_processed": self.collector.get_aggregated("documents_processed", AggregationType.SUM, start_time, end_time),
            "avg_processing_time": self.collector.get_aggregated("processing_time", AggregationType.AVG, start_time, end_time),
            "queue_size": self.collector.get_aggregated("queue_size", AggregationType.LAST, start_time, end_time),
        }


# Global analytics engine instance
_analytics_engine: Optional[AnalyticsEngine] = None


def get_analytics_engine() -> AnalyticsEngine:
    """Get the global analytics engine instance."""
    global _analytics_engine
    if _analytics_engine is None:
        _analytics_engine = AnalyticsEngine()
    return _analytics_engine
