"""
Management Agents Package
Stage 5: Advanced Agents

This package contains:
- Executive Dashboard Agent - Real-time insights for executives
"""
from app.agents.management.executive_dashboard import (
    ExecutiveDashboardAgent,
    ExecutiveDashboard,
    Metric,
    AnomalyAlert,
    AIInsight,
    ExecutiveQuestion,
    RecommendedAction,
    TrendDirection,
    InsightSeverity,
    MetricCategory,
)

__all__ = [
    "ExecutiveDashboardAgent",
    "ExecutiveDashboard",
    "Metric",
    "AnomalyAlert",
    "AIInsight",
    "ExecutiveQuestion",
    "RecommendedAction",
    "TrendDirection",
    "InsightSeverity",
    "MetricCategory",
]
