"""
AI-Powered Insights Engine
Generates intelligent insights from business data using LLM.
"""
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import json
import structlog

from app.analytics.engine import get_analytics_engine, AnalyticsEngine

logger = structlog.get_logger()


class InsightPriority(str, Enum):
    """Priority levels for insights."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class InsightCategory(str, Enum):
    """Categories of insights."""
    OPPORTUNITY = "opportunity"
    RISK = "risk"
    TREND = "trend"
    ANOMALY = "anomaly"
    RECOMMENDATION = "recommendation"
    FORECAST = "forecast"


@dataclass
class Insight:
    """An AI-generated insight."""
    id: str
    title: str
    description: str
    category: InsightCategory
    priority: InsightPriority
    
    # Context
    metric_names: List[str] = field(default_factory=list)
    data_points: Dict[str, Any] = field(default_factory=dict)
    
    # Actions
    recommended_actions: List[str] = field(default_factory=list)
    
    # Metadata
    confidence: float = 0.8
    generated_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category.value,
            "priority": self.priority.value,
            "metric_names": self.metric_names,
            "data_points": self.data_points,
            "recommended_actions": self.recommended_actions,
            "confidence": self.confidence,
            "generated_at": self.generated_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
        }


@dataclass
class InsightReport:
    """A collection of insights for a report."""
    id: str
    title: str
    period: str
    
    # Content
    executive_summary: str
    key_insights: List[Insight] = field(default_factory=list)
    kpis: List[Dict[str, Any]] = field(default_factory=list)
    trends: List[Dict[str, Any]] = field(default_factory=list)
    anomalies: List[Dict[str, Any]] = field(default_factory=list)
    
    # Forecasts
    forecasts: Dict[str, Any] = field(default_factory=dict)
    
    # Questions
    questions_to_explore: List[str] = field(default_factory=list)
    
    # Metadata
    generated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "period": self.period,
            "executive_summary": self.executive_summary,
            "key_insights": [i.to_dict() for i in self.key_insights],
            "kpis": self.kpis,
            "trends": self.trends,
            "anomalies": self.anomalies,
            "forecasts": self.forecasts,
            "questions_to_explore": self.questions_to_explore,
            "generated_at": self.generated_at.isoformat(),
        }


class InsightEngine:
    """
    AI-powered insight generation engine.
    
    Analyzes business data and generates actionable insights using:
    - Statistical analysis
    - Pattern recognition
    - LLM-based natural language generation
    """
    
    def __init__(self, analytics_engine: Optional[AnalyticsEngine] = None):
        self.analytics = analytics_engine or get_analytics_engine()
        self.logger = structlog.get_logger()
        self._insight_cache: Dict[str, InsightReport] = {}
    
    async def generate_insights(
        self,
        dashboard_type: str = "executive",
        time_range_days: int = 30,
    ) -> InsightReport:
        """Generate AI-powered insights for a dashboard."""
        import uuid
        
        self.logger.info(
            "generating_insights",
            dashboard_type=dashboard_type,
            time_range_days=time_range_days
        )
        
        # Get dashboard data
        data = self.analytics.get_dashboard_data(dashboard_type, time_range_days)
        
        # Get additional analysis
        kpis = self.analytics.get_kpis()
        trends = self.analytics.get_trends()
        anomalies = self.analytics.get_anomalies()
        
        # Generate insights based on data
        insights = await self._analyze_and_generate_insights(
            data, kpis, trends, anomalies
        )
        
        # Generate executive summary
        summary = self._generate_summary(data, insights)
        
        # Generate questions
        questions = self._generate_questions(data, insights)
        
        # Create report
        report = InsightReport(
            id=f"report-{uuid.uuid4().hex[:8]}",
            title=f"{dashboard_type.title()} Insights Report",
            period=f"Last {time_range_days} days",
            executive_summary=summary,
            key_insights=insights,
            kpis=kpis,
            trends=trends,
            anomalies=anomalies[:10],  # Limit to top 10
            forecasts=self._generate_forecasts(trends),
            questions_to_explore=questions,
        )
        
        # Cache report
        self._insight_cache[report.id] = report
        
        return report
    
    async def _analyze_and_generate_insights(
        self,
        data: Dict[str, Any],
        kpis: List[Dict],
        trends: List[Dict],
        anomalies: List[Dict],
    ) -> List[Insight]:
        """Analyze data and generate insights."""
        insights = []
        import uuid
        
        # Insight 1: KPI performance
        critical_kpis = [k for k in kpis if k.get("status") in ["critical", "warning"]]
        if critical_kpis:
            insights.append(Insight(
                id=f"insight-{uuid.uuid4().hex[:8]}",
                title="KPIs Require Attention",
                description=f"{len(critical_kpis)} KPIs are below target thresholds and require immediate attention.",
                category=InsightCategory.RISK,
                priority=InsightPriority.HIGH,
                metric_names=[k["name"] for k in critical_kpis],
                data_points={"critical_count": len(critical_kpis)},
                recommended_actions=[
                    "Review underperforming KPIs in detail",
                    "Identify root causes for each metric",
                    "Create action plans to address gaps",
                ],
                confidence=0.95,
            ))
        
        # Insight 2: Positive trends
        upward_trends = [t for t in trends if t.get("direction") == "up" and t.get("confidence", 0) > 0.7]
        if upward_trends:
            insights.append(Insight(
                id=f"insight-{uuid.uuid4().hex[:8]}",
                title="Positive Growth Trends Detected",
                description=f"{len(upward_trends)} metrics show consistent upward trends with high confidence.",
                category=InsightCategory.OPPORTUNITY,
                priority=InsightPriority.MEDIUM,
                metric_names=[t["metric_name"] for t in upward_trends],
                recommended_actions=[
                    "Identify factors driving growth",
                    "Consider scaling successful strategies",
                    "Monitor to ensure sustainability",
                ],
                confidence=0.85,
            ))
        
        # Insight 3: Negative trends
        downward_trends = [t for t in trends if t.get("direction") == "down" and t.get("confidence", 0) > 0.7]
        if downward_trends:
            insights.append(Insight(
                id=f"insight-{uuid.uuid4().hex[:8]}",
                title="Declining Metrics Identified",
                description=f"{len(downward_trends)} metrics show declining trends that may require intervention.",
                category=InsightCategory.RISK,
                priority=InsightPriority.HIGH,
                metric_names=[t["metric_name"] for t in downward_trends],
                recommended_actions=[
                    "Investigate cause of decline",
                    "Develop remediation strategies",
                    "Set up enhanced monitoring",
                ],
                confidence=0.85,
            ))
        
        # Insight 4: Anomalies
        critical_anomalies = [a for a in anomalies if a.get("severity") in ["critical", "high"]]
        if critical_anomalies:
            insights.append(Insight(
                id=f"insight-{uuid.uuid4().hex[:8]}",
                title="Significant Anomalies Detected",
                description=f"{len(critical_anomalies)} critical anomalies detected that deviate significantly from expected patterns.",
                category=InsightCategory.ANOMALY,
                priority=InsightPriority.CRITICAL,
                metric_names=[a["metric_name"] for a in critical_anomalies],
                data_points={
                    "count": len(critical_anomalies),
                    "max_deviation": max(abs(a.get("deviation_percent", 0)) for a in critical_anomalies),
                },
                recommended_actions=[
                    "Investigate each anomaly immediately",
                    "Verify data accuracy",
                    "Take corrective action if needed",
                ],
                confidence=0.9,
            ))
        
        # Insight 5: Forecasts
        forecasts = [t for t in trends if t.get("forecast_next_value") is not None]
        if forecasts:
            insights.append(Insight(
                id=f"insight-{uuid.uuid4().hex[:8]}",
                title="Next Period Forecast Available",
                description=f"Based on current trends, forecasts are available for {len(forecasts)} metrics.",
                category=InsightCategory.FORECAST,
                priority=InsightPriority.INFO,
                metric_names=[t["metric_name"] for t in forecasts],
                recommended_actions=[
                    "Review forecasts for planning",
                    "Adjust strategies based on predictions",
                    "Monitor actuals vs. forecasts",
                ],
                confidence=0.7,
            ))
        
        # Sort by priority
        priority_order = {
            InsightPriority.CRITICAL: 0,
            InsightPriority.HIGH: 1,
            InsightPriority.MEDIUM: 2,
            InsightPriority.LOW: 3,
            InsightPriority.INFO: 4,
        }
        insights.sort(key=lambda i: priority_order.get(i.priority, 5))
        
        return insights
    
    def _generate_summary(
        self,
        data: Dict[str, Any],
        insights: List[Insight],
    ) -> str:
        """Generate executive summary."""
        # Count insights by priority
        critical_count = len([i for i in insights if i.priority == InsightPriority.CRITICAL])
        high_count = len([i for i in insights if i.priority == InsightPriority.HIGH])
        
        if critical_count > 0:
            status = "requires immediate attention"
        elif high_count > 0:
            status = "has some areas of concern"
        else:
            status = "is performing well overall"
        
        summary = f"Your business {status}. "
        summary += f"This analysis identified {len(insights)} key insights. "
        
        if critical_count > 0:
            summary += f"There are {critical_count} critical issues that need immediate action. "
        
        if high_count > 0:
            summary += f"Additionally, {high_count} high-priority items warrant your attention. "
        
        # Add specific highlights
        opportunity_insights = [i for i in insights if i.category == InsightCategory.OPPORTUNITY]
        if opportunity_insights:
            summary += f"On the positive side, {len(opportunity_insights)} growth opportunities have been identified. "
        
        return summary.strip()
    
    def _generate_questions(
        self,
        data: Dict[str, Any],
        insights: List[Insight],
    ) -> List[str]:
        """Generate questions for leadership to explore."""
        questions = []
        
        # Base questions
        questions.extend([
            "What external factors might be influencing our current performance?",
            "Are there any market changes we should be aware of?",
            "How do our competitors compare on similar metrics?",
        ])
        
        # Add insight-specific questions
        for insight in insights[:3]:  # Top 3 insights
            if insight.category == InsightCategory.RISK:
                questions.append(f"What is our contingency plan for addressing the {insight.title.lower()}?")
            elif insight.category == InsightCategory.OPPORTUNITY:
                questions.append(f"How can we capitalize on the {insight.title.lower()}?")
            elif insight.category == InsightCategory.ANOMALY:
                questions.append(f"Have we verified the data accuracy for {', '.join(insight.metric_names[:2])}?")
        
        return questions[:7]  # Limit to 7 questions
    
    def _generate_forecasts(self, trends: List[Dict]) -> Dict[str, Any]:
        """Generate forecast summary from trends."""
        forecasts = {}
        
        for trend in trends:
            if trend.get("forecast_next_value") is not None:
                forecasts[trend["metric_name"]] = {
                    "current_trend": trend["direction"],
                    "confidence": trend["confidence"],
                    "forecast_value": trend["forecast_next_value"],
                    "forecast_period": trend.get("forecast_next_period", "Next period"),
                }
        
        return forecasts
    
    def get_cached_report(self, report_id: str) -> Optional[InsightReport]:
        """Get a cached insight report."""
        return self._insight_cache.get(report_id)
    
    async def generate_natural_language_insight(
        self,
        data: Dict[str, Any],
        context: str = "business performance",
    ) -> str:
        """
        Generate natural language insight using LLM.
        
        Note: In production, this would call an actual LLM API.
        """
        # Simplified insight generation without actual LLM
        # In production, replace with OpenAI/Anthropic API call
        
        try:
            # Build context
            kpis = data.get("kpis", [])
            trends = data.get("trends", [])
            anomalies = data.get("anomalies", [])
            
            # Generate a structured response
            insight_text = f"Analysis of {context}:\n\n"
            
            if kpis:
                critical_kpis = [k for k in kpis if k.get("status") == "critical"]
                if critical_kpis:
                    insight_text += f"⚠️ {len(critical_kpis)} KPIs are in critical status.\n"
                else:
                    insight_text += "✅ All KPIs are performing within acceptable ranges.\n"
            
            if trends:
                up_trends = len([t for t in trends if t.get("direction") == "up"])
                down_trends = len([t for t in trends if t.get("direction") == "down"])
                insight_text += f"📈 {up_trends} metrics trending up, {down_trends} trending down.\n"
            
            if anomalies:
                insight_text += f"🔍 {len(anomalies)} anomalies detected requiring attention.\n"
            
            return insight_text
        
        except Exception as e:
            self.logger.error("insight_generation_failed", error=str(e))
            return "Unable to generate insight at this time."


# Global insight engine instance
_insight_engine: Optional[InsightEngine] = None


def get_insight_engine() -> InsightEngine:
    """Get the global insight engine instance."""
    global _insight_engine
    if _insight_engine is None:
        _insight_engine = InsightEngine()
    return _insight_engine
