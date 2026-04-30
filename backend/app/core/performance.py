"""
Performance Monitoring and Auto-Scaling
System performance monitoring and auto-scaling capabilities.
"""
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import time
import asyncio
import structlog

logger = structlog.get_logger()


class MetricType(str, Enum):
    """Types of performance metrics."""
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"
    LATENCY = "latency"
    THROUGHPUT = "throughput"
    ERROR_RATE = "error_rate"
    QUEUE_SIZE = "queue_size"


class AlertSeverity(str, Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ScaleDirection(str, Enum):
    """Scaling direction."""
    UP = "up"
    DOWN = "down"
    NONE = "none"


@dataclass
class PerformanceMetric:
    """A performance metric reading."""
    metric_type: MetricType
    value: float
    unit: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    labels: Dict[str, str] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.metric_type.value,
            "value": self.value,
            "unit": self.unit,
            "timestamp": self.timestamp.isoformat(),
            "labels": self.labels,
        }


@dataclass
class Alert:
    """Performance alert."""
    id: str
    severity: AlertSeverity
    title: str
    message: str
    metric_type: MetricType
    threshold: float
    current_value: float
    created_at: datetime = field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None
    acknowledged: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "severity": self.severity.value,
            "title": self.title,
            "message": self.message,
            "metric_type": self.metric_type.value,
            "threshold": self.threshold,
            "current_value": self.current_value,
            "created_at": self.created_at.isoformat(),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "acknowledged": self.acknowledged,
        }


@dataclass
class ScalingRule:
    """Auto-scaling rule configuration."""
    id: str
    name: str
    metric_type: MetricType
    
    # Thresholds
    scale_up_threshold: float
    scale_down_threshold: float
    
    # Cooldown
    cooldown_seconds: int = 300
    
    # Scaling
    min_instances: int = 1
    max_instances: int = 10
    scale_increment: int = 1
    
    # Enabled
    enabled: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "metric_type": self.metric_type.value,
            "scale_up_threshold": self.scale_up_threshold,
            "scale_down_threshold": self.scale_down_threshold,
            "cooldown_seconds": self.cooldown_seconds,
            "min_instances": self.min_instances,
            "max_instances": self.max_instances,
            "enabled": self.enabled,
        }


@dataclass
class ScalingEvent:
    """Record of a scaling event."""
    id: str
    rule_id: str
    direction: ScaleDirection
    previous_count: int
    new_count: int
    trigger_value: float
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "rule_id": self.rule_id,
            "direction": self.direction.value,
            "previous_count": self.previous_count,
            "new_count": self.new_count,
            "trigger_value": self.trigger_value,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class ServiceHealth:
    """Health status of a service."""
    name: str
    status: str  # healthy, degraded, unhealthy
    latency_ms: float
    last_check: datetime = field(default_factory=datetime.utcnow)
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "status": self.status,
            "latency_ms": self.latency_ms,
            "last_check": self.last_check.isoformat(),
            "error": self.error,
        }


class PerformanceMonitor:
    """
    Performance monitoring system.
    
    Collects and analyzes system performance metrics.
    """
    
    def __init__(self):
        self._metrics: Dict[str, List[PerformanceMetric]] = {}
        self._alerts: List[Alert] = []
        self._thresholds: Dict[str, Dict[str, float]] = {}
        self.logger = structlog.get_logger()
        
        self._init_default_thresholds()
    
    def _init_default_thresholds(self):
        """Initialize default alert thresholds."""
        self._thresholds = {
            MetricType.CPU.value: {
                "warning": 70.0,
                "error": 85.0,
                "critical": 95.0,
            },
            MetricType.MEMORY.value: {
                "warning": 75.0,
                "error": 85.0,
                "critical": 95.0,
            },
            MetricType.DISK.value: {
                "warning": 80.0,
                "error": 90.0,
                "critical": 95.0,
            },
            MetricType.LATENCY.value: {
                "warning": 200.0,  # ms
                "error": 500.0,
                "critical": 1000.0,
            },
            MetricType.ERROR_RATE.value: {
                "warning": 1.0,  # %
                "error": 5.0,
                "critical": 10.0,
            },
            MetricType.QUEUE_SIZE.value: {
                "warning": 100,
                "error": 500,
                "critical": 1000,
            },
        }
    
    def record_metric(
        self,
        metric_type: MetricType,
        value: float,
        unit: str = "",
        labels: Dict[str, str] = None,
    ):
        """Record a performance metric."""
        metric = PerformanceMetric(
            metric_type=metric_type,
            value=value,
            unit=unit,
            labels=labels or {},
        )
        
        key = metric_type.value
        if key not in self._metrics:
            self._metrics[key] = []
        
        self._metrics[key].append(metric)
        
        # Keep only last hour of metrics
        cutoff = datetime.utcnow() - timedelta(hours=1)
        self._metrics[key] = [m for m in self._metrics[key] if m.timestamp > cutoff]
        
        # Check thresholds
        self._check_threshold(metric)
    
    def _check_threshold(self, metric: PerformanceMetric):
        """Check if metric exceeds thresholds."""
        import uuid
        
        thresholds = self._thresholds.get(metric.metric_type.value)
        if not thresholds:
            return
        
        severity = None
        threshold = 0.0
        
        if metric.value >= thresholds.get("critical", float("inf")):
            severity = AlertSeverity.CRITICAL
            threshold = thresholds["critical"]
        elif metric.value >= thresholds.get("error", float("inf")):
            severity = AlertSeverity.ERROR
            threshold = thresholds["error"]
        elif metric.value >= thresholds.get("warning", float("inf")):
            severity = AlertSeverity.WARNING
            threshold = thresholds["warning"]
        
        if severity:
            alert = Alert(
                id=f"alert-{uuid.uuid4().hex[:8]}",
                severity=severity,
                title=f"{metric.metric_type.value.title()} threshold exceeded",
                message=f"{metric.metric_type.value.title()} at {metric.value:.1f}{metric.unit} exceeds {severity.value} threshold of {threshold}{metric.unit}",
                metric_type=metric.metric_type,
                threshold=threshold,
                current_value=metric.value,
            )
            
            self._alerts.append(alert)
            
            self.logger.warning(
                "threshold_exceeded",
                metric=metric.metric_type.value,
                value=metric.value,
                severity=severity.value
            )
    
    def get_metrics(
        self,
        metric_type: Optional[MetricType] = None,
        minutes: int = 60,
    ) -> Dict[str, List[PerformanceMetric]]:
        """Get recorded metrics."""
        cutoff = datetime.utcnow() - timedelta(minutes=minutes)
        
        if metric_type:
            key = metric_type.value
            metrics = self._metrics.get(key, [])
            return {key: [m for m in metrics if m.timestamp > cutoff]}
        
        result = {}
        for key, metrics in self._metrics.items():
            result[key] = [m for m in metrics if m.timestamp > cutoff]
        
        return result
    
    def get_latest(self, metric_type: MetricType) -> Optional[PerformanceMetric]:
        """Get the latest value for a metric."""
        key = metric_type.value
        metrics = self._metrics.get(key, [])
        
        if metrics:
            return max(metrics, key=lambda m: m.timestamp)
        
        return None
    
    def get_average(
        self,
        metric_type: MetricType,
        minutes: int = 5,
    ) -> Optional[float]:
        """Get average value for a metric over time."""
        cutoff = datetime.utcnow() - timedelta(minutes=minutes)
        key = metric_type.value
        metrics = [m for m in self._metrics.get(key, []) if m.timestamp > cutoff]
        
        if not metrics:
            return None
        
        return sum(m.value for m in metrics) / len(metrics)
    
    def get_alerts(
        self,
        active_only: bool = True,
        severity: Optional[AlertSeverity] = None,
    ) -> List[Alert]:
        """Get performance alerts."""
        alerts = self._alerts
        
        if active_only:
            alerts = [a for a in alerts if a.resolved_at is None]
        
        if severity:
            alerts = [a for a in alerts if a.severity == severity]
        
        return sorted(alerts, key=lambda a: a.created_at, reverse=True)
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert."""
        for alert in self._alerts:
            if alert.id == alert_id:
                alert.acknowledged = True
                return True
        return False
    
    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert."""
        for alert in self._alerts:
            if alert.id == alert_id:
                alert.resolved_at = datetime.utcnow()
                return True
        return False
    
    def set_threshold(
        self,
        metric_type: MetricType,
        warning: float,
        error: float,
        critical: float,
    ):
        """Set custom thresholds for a metric."""
        self._thresholds[metric_type.value] = {
            "warning": warning,
            "error": error,
            "critical": critical,
        }
    
    def get_summary(self) -> Dict[str, Any]:
        """Get performance summary."""
        summary = {}
        
        for metric_type in MetricType:
            latest = self.get_latest(metric_type)
            avg_5m = self.get_average(metric_type, 5)
            avg_60m = self.get_average(metric_type, 60)
            
            if latest:
                summary[metric_type.value] = {
                    "current": latest.value,
                    "unit": latest.unit,
                    "avg_5m": avg_5m,
                    "avg_60m": avg_60m,
                }
        
        active_alerts = len(self.get_alerts(active_only=True))
        
        return {
            "metrics": summary,
            "active_alerts": active_alerts,
            "timestamp": datetime.utcnow().isoformat(),
        }


class AutoScaler:
    """
    Auto-scaling manager.
    
    Automatically scales resources based on performance metrics.
    """
    
    def __init__(self, monitor: PerformanceMonitor):
        self.monitor = monitor
        self._rules: Dict[str, ScalingRule] = {}
        self._events: List[ScalingEvent] = []
        self._current_counts: Dict[str, int] = {}
        self._last_scale: Dict[str, datetime] = {}
        self.logger = structlog.get_logger()
        
        self._init_default_rules()
    
    def _init_default_rules(self):
        """Initialize default scaling rules."""
        default_rules = [
            ScalingRule(
                id="cpu-scaling",
                name="CPU Auto-Scaling",
                metric_type=MetricType.CPU,
                scale_up_threshold=80.0,
                scale_down_threshold=30.0,
                cooldown_seconds=300,
                min_instances=2,
                max_instances=10,
            ),
            ScalingRule(
                id="queue-scaling",
                name="Queue Auto-Scaling",
                metric_type=MetricType.QUEUE_SIZE,
                scale_up_threshold=500,
                scale_down_threshold=50,
                cooldown_seconds=180,
                min_instances=1,
                max_instances=20,
            ),
            ScalingRule(
                id="latency-scaling",
                name="Latency Auto-Scaling",
                metric_type=MetricType.LATENCY,
                scale_up_threshold=500.0,
                scale_down_threshold=100.0,
                cooldown_seconds=300,
                min_instances=2,
                max_instances=10,
            ),
        ]
        
        for rule in default_rules:
            self._rules[rule.id] = rule
            self._current_counts[rule.id] = rule.min_instances
    
    def add_rule(self, rule: ScalingRule):
        """Add a scaling rule."""
        self._rules[rule.id] = rule
        if rule.id not in self._current_counts:
            self._current_counts[rule.id] = rule.min_instances
    
    def remove_rule(self, rule_id: str) -> bool:
        """Remove a scaling rule."""
        if rule_id in self._rules:
            del self._rules[rule_id]
            return True
        return False
    
    def get_rules(self) -> List[ScalingRule]:
        """Get all scaling rules."""
        return list(self._rules.values())
    
    def evaluate(self) -> List[ScalingEvent]:
        """Evaluate all rules and return scaling events."""
        import uuid
        
        events = []
        
        for rule_id, rule in self._rules.items():
            if not rule.enabled:
                continue
            
            # Check cooldown
            last = self._last_scale.get(rule_id)
            if last and (datetime.utcnow() - last).total_seconds() < rule.cooldown_seconds:
                continue
            
            # Get metric average
            avg_value = self.monitor.get_average(rule.metric_type, 5)
            if avg_value is None:
                continue
            
            current_count = self._current_counts.get(rule_id, rule.min_instances)
            new_count = current_count
            direction = ScaleDirection.NONE
            
            # Check scale up
            if avg_value > rule.scale_up_threshold and current_count < rule.max_instances:
                new_count = min(current_count + rule.scale_increment, rule.max_instances)
                direction = ScaleDirection.UP
            
            # Check scale down
            elif avg_value < rule.scale_down_threshold and current_count > rule.min_instances:
                new_count = max(current_count - rule.scale_increment, rule.min_instances)
                direction = ScaleDirection.DOWN
            
            if direction != ScaleDirection.NONE:
                event = ScalingEvent(
                    id=f"scale-{uuid.uuid4().hex[:8]}",
                    rule_id=rule_id,
                    direction=direction,
                    previous_count=current_count,
                    new_count=new_count,
                    trigger_value=avg_value,
                )
                
                events.append(event)
                self._events.append(event)
                self._current_counts[rule_id] = new_count
                self._last_scale[rule_id] = datetime.utcnow()
                
                self.logger.info(
                    "scaling_event",
                    rule_id=rule_id,
                    direction=direction.value,
                    previous=current_count,
                    new=new_count,
                    trigger=avg_value
                )
        
        return events
    
    def get_events(self, limit: int = 50) -> List[ScalingEvent]:
        """Get recent scaling events."""
        return sorted(self._events, key=lambda e: e.timestamp, reverse=True)[:limit]
    
    def get_current_scale(self) -> Dict[str, int]:
        """Get current scale for all rules."""
        return dict(self._current_counts)
    
    def manual_scale(self, rule_id: str, count: int) -> Optional[ScalingEvent]:
        """Manually scale to a specific count."""
        import uuid
        
        rule = self._rules.get(rule_id)
        if not rule:
            return None
        
        # Validate count
        count = max(rule.min_instances, min(count, rule.max_instances))
        
        current = self._current_counts.get(rule_id, rule.min_instances)
        
        if count == current:
            return None
        
        direction = ScaleDirection.UP if count > current else ScaleDirection.DOWN
        
        event = ScalingEvent(
            id=f"manual-{uuid.uuid4().hex[:8]}",
            rule_id=rule_id,
            direction=direction,
            previous_count=current,
            new_count=count,
            trigger_value=0.0,  # Manual
        )
        
        self._events.append(event)
        self._current_counts[rule_id] = count
        
        return event


class HealthChecker:
    """
    Service health checking.
    
    Monitors the health of dependent services.
    """
    
    def __init__(self):
        self._services: Dict[str, Dict[str, Any]] = {}
        self._health_history: List[Dict[str, ServiceHealth]] = []
        self.logger = structlog.get_logger()
        
        self._init_default_services()
    
    def _init_default_services(self):
        """Initialize default service checks."""
        self._services = {
            "database": {
                "name": "Database",
                "check": self._check_mock,  # Replace with actual check
                "timeout": 5.0,
            },
            "cache": {
                "name": "Cache",
                "check": self._check_mock,
                "timeout": 2.0,
            },
            "llm_api": {
                "name": "LLM API",
                "check": self._check_mock,
                "timeout": 10.0,
            },
            "document_storage": {
                "name": "Document Storage",
                "check": self._check_mock,
                "timeout": 5.0,
            },
        }
    
    async def _check_mock(self) -> tuple[bool, float]:
        """Mock health check - returns (healthy, latency_ms)."""
        import random
        latency = random.uniform(5, 50)
        healthy = random.random() > 0.05  # 95% healthy
        return healthy, latency
    
    async def check_service(self, service_id: str) -> ServiceHealth:
        """Check health of a specific service."""
        config = self._services.get(service_id)
        if not config:
            return ServiceHealth(
                name=service_id,
                status="unknown",
                latency_ms=0,
                error="Service not configured",
            )
        
        start = time.time()
        
        try:
            check_func = config.get("check", self._check_mock)
            healthy, latency = await check_func()
            
            return ServiceHealth(
                name=config["name"],
                status="healthy" if healthy else "unhealthy",
                latency_ms=latency,
            )
        
        except asyncio.TimeoutError:
            return ServiceHealth(
                name=config["name"],
                status="unhealthy",
                latency_ms=config["timeout"] * 1000,
                error="Timeout",
            )
        
        except Exception as e:
            return ServiceHealth(
                name=config["name"],
                status="unhealthy",
                latency_ms=(time.time() - start) * 1000,
                error=str(e),
            )
    
    async def check_all(self) -> Dict[str, ServiceHealth]:
        """Check health of all services."""
        results = {}
        
        for service_id in self._services.keys():
            results[service_id] = await self.check_service(service_id)
        
        self._health_history.append(results)
        
        # Keep limited history
        if len(self._health_history) > 100:
            self._health_history = self._health_history[-50:]
        
        return results
    
    def get_overall_status(self, results: Dict[str, ServiceHealth]) -> str:
        """Get overall system status based on service health."""
        unhealthy = sum(1 for h in results.values() if h.status == "unhealthy")
        
        if unhealthy == 0:
            return "healthy"
        elif unhealthy < len(results) / 2:
            return "degraded"
        else:
            return "unhealthy"
    
    def get_health_history(self, limit: int = 10) -> List[Dict]:
        """Get health check history."""
        history = []
        for results in self._health_history[-limit:]:
            history.append({
                name: h.to_dict() for name, h in results.items()
            })
        return history


# Global instances
_performance_monitor: Optional[PerformanceMonitor] = None
_auto_scaler: Optional[AutoScaler] = None
_health_checker: Optional[HealthChecker] = None


def get_performance_monitor() -> PerformanceMonitor:
    """Get the global performance monitor."""
    global _performance_monitor
    if _performance_monitor is None:
        _performance_monitor = PerformanceMonitor()
    return _performance_monitor


def get_auto_scaler() -> AutoScaler:
    """Get the global auto-scaler."""
    global _auto_scaler
    if _auto_scaler is None:
        _auto_scaler = AutoScaler(get_performance_monitor())
    return _auto_scaler


def get_health_checker() -> HealthChecker:
    """Get the global health checker."""
    global _health_checker
    if _health_checker is None:
        _health_checker = HealthChecker()
    return _health_checker
