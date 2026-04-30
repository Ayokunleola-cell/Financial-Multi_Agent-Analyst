"""
Executive Dashboard Agent
Real-time executive dashboard with AI-generated insights.
"""
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import structlog

from app.agents.base import BaseAgent

logger = structlog.get_logger()


class TrendDirection(str, Enum):
    """Trend direction."""
    UP = "up"
    DOWN = "down"
    STABLE = "stable"


class InsightSeverity(str, Enum):
    """Insight severity/importance."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    POSITIVE = "positive"


class MetricCategory(str, Enum):
    """Metric categories."""
    FINANCIAL = "financial"
    SALES = "sales"
    OPERATIONS = "operations"
    CUSTOMER = "customer"
    HR = "hr"


@dataclass
class Metric:
    """A single dashboard metric."""
    name: str
    value: float
    unit: str  # currency, percentage, number, etc.
    period: str  # current, daily, weekly, monthly, quarterly, yearly
    previous_value: Optional[float] = None
    trend: TrendDirection = TrendDirection.STABLE
    change_percent: float = 0.0
    target: Optional[float] = None
    target_status: Optional[str] = None  # on_track, at_risk, behind
    category: MetricCategory = MetricCategory.FINANCIAL
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "period": self.period,
            "previous_value": self.previous_value,
            "trend": self.trend.value,
            "change_percent": self.change_percent,
            "target": self.target,
            "target_status": self.target_status,
            "category": self.category.value,
        }


@dataclass
class AnomalyAlert:
    """Cross-functional anomaly alert."""
    id: str
    title: str
    description: str
    severity: InsightSeverity
    category: MetricCategory
    metric_name: str
    current_value: float
    expected_range: Tuple[float, float]
    detected_at: datetime = field(default_factory=datetime.utcnow)
    requires_action: bool = False
    recommended_action: Optional[str] = None


@dataclass
class AIInsight:
    """AI-generated insight."""
    id: str
    title: str
    description: str
    severity: InsightSeverity
    category: str  # trend, anomaly, opportunity, risk, comparison
    supporting_data: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    source_metrics: List[str] = field(default_factory=list)


@dataclass
class ExecutiveQuestion:
    """Suggested question for executives to investigate."""
    question: str
    context: str
    priority: str  # high, medium, low
    related_metrics: List[str] = field(default_factory=list)


@dataclass
class RecommendedAction:
    """Recommended action for executives."""
    title: str
    description: str
    priority: str
    expected_impact: str
    owner_suggestion: Optional[str] = None
    deadline_suggestion: Optional[str] = None


@dataclass
class ExecutiveDashboard:
    """Complete executive dashboard."""
    generated_at: datetime
    period: str  # daily, weekly, monthly
    
    # Metrics by category
    financial_metrics: List[Metric] = field(default_factory=list)
    sales_metrics: List[Metric] = field(default_factory=list)
    operations_metrics: List[Metric] = field(default_factory=list)
    customer_metrics: List[Metric] = field(default_factory=list)
    hr_metrics: List[Metric] = field(default_factory=list)
    
    # Analysis
    anomalies: List[AnomalyAlert] = field(default_factory=list)
    trends: List[Dict[str, Any]] = field(default_factory=list)
    insights: List[AIInsight] = field(default_factory=list)
    
    # Recommendations
    actions: List[RecommendedAction] = field(default_factory=list)
    questions: List[ExecutiveQuestion] = field(default_factory=list)
    
    # Summary
    overall_health_score: float = 0.0
    summary: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "generated_at": self.generated_at.isoformat(),
            "period": self.period,
            "metrics": {
                "financial": [m.to_dict() for m in self.financial_metrics],
                "sales": [m.to_dict() for m in self.sales_metrics],
                "operations": [m.to_dict() for m in self.operations_metrics],
                "customer": [m.to_dict() for m in self.customer_metrics],
                "hr": [m.to_dict() for m in self.hr_metrics],
            },
            "anomalies": [
                {
                    "id": a.id,
                    "title": a.title,
                    "description": a.description,
                    "severity": a.severity.value,
                    "category": a.category.value,
                    "requires_action": a.requires_action,
                }
                for a in self.anomalies
            ],
            "trends": self.trends,
            "insights": [
                {
                    "id": i.id,
                    "title": i.title,
                    "description": i.description,
                    "severity": i.severity.value,
                    "category": i.category,
                    "confidence": i.confidence,
                }
                for i in self.insights
            ],
            "actions": [
                {
                    "title": a.title,
                    "description": a.description,
                    "priority": a.priority,
                    "expected_impact": a.expected_impact,
                }
                for a in self.actions
            ],
            "questions": [
                {
                    "question": q.question,
                    "context": q.context,
                    "priority": q.priority,
                }
                for q in self.questions
            ],
            "overall_health_score": self.overall_health_score,
            "summary": self.summary,
        }


class ExecutiveDashboardAgent(BaseAgent):
    """
    Executive Dashboard Agent for real-time insights.
    
    Capabilities:
    - Aggregate metrics across functions
    - Detect cross-functional anomalies
    - Identify trends and patterns
    - Generate AI insights
    - Suggest questions to investigate
    - Recommend actions
    """
    
    agent_name = "ExecutiveDashboardAgent"
    
    # KPI definitions with targets
    KPI_DEFINITIONS = {
        "revenue": {"target_growth": 0.10, "unit": "currency"},
        "gross_margin": {"target": 0.40, "unit": "percentage"},
        "operating_margin": {"target": 0.15, "unit": "percentage"},
        "customer_acquisition_cost": {"target": 500, "unit": "currency"},
        "customer_lifetime_value": {"target": 5000, "unit": "currency"},
        "employee_turnover": {"target": 0.12, "unit": "percentage"},
        "customer_satisfaction": {"target": 4.5, "unit": "score"},
    }
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._last_dashboard: Optional[ExecutiveDashboard] = None
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate executive dashboard."""
        period = state.get("period", "monthly")
        
        self.logger.info("generating_executive_dashboard", period=period)
        
        try:
            # Gather all metrics in parallel
            tasks = [
                self.get_financial_metrics(state),
                self.get_sales_metrics(state),
                self.get_operational_metrics(state),
                self.get_customer_metrics(state),
                self.get_hr_metrics(state),
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            financial = results[0] if not isinstance(results[0], Exception) else []
            sales = results[1] if not isinstance(results[1], Exception) else []
            operations = results[2] if not isinstance(results[2], Exception) else []
            customer = results[3] if not isinstance(results[3], Exception) else []
            hr = results[4] if not isinstance(results[4], Exception) else []
            
            # Combine all metrics
            all_metrics = {
                "financial": financial,
                "sales": sales,
                "operations": operations,
                "customer": customer,
                "hr": hr,
            }
            
            # Detect anomalies
            anomalies = await self.detect_cross_functional_anomalies(all_metrics)
            
            # Identify trends
            trends = await self.identify_trends(all_metrics)
            
            # Generate insights
            insights = await self.generate_executive_insights(
                metrics=all_metrics,
                anomalies=anomalies,
                trends=trends
            )
            
            # Calculate overall health
            health_score = self._calculate_health_score(all_metrics, anomalies)
            
            # Generate summary
            summary = self._generate_summary(all_metrics, anomalies, insights)
            
            # Build dashboard
            dashboard = ExecutiveDashboard(
                generated_at=datetime.utcnow(),
                period=period,
                financial_metrics=financial,
                sales_metrics=sales,
                operations_metrics=operations,
                customer_metrics=customer,
                hr_metrics=hr,
                anomalies=anomalies,
                trends=trends,
                insights=insights.get("key_insights", []),
                actions=insights.get("actions", []),
                questions=insights.get("questions", []),
                overall_health_score=health_score,
                summary=summary,
            )
            
            self._last_dashboard = dashboard
            state["dashboard"] = dashboard.to_dict()
            
            self.logger.info(
                "executive_dashboard_generated",
                health_score=health_score,
                anomalies=len(anomalies),
                insights=len(insights.get("key_insights", []))
            )
            
        except Exception as e:
            self.logger.error("dashboard_generation_failed", error=str(e))
            state["error"] = str(e)
        
        return state
    
    async def get_financial_metrics(
        self,
        state: Dict[str, Any]
    ) -> List[Metric]:
        """Get financial metrics."""
        metrics = []
        
        # Use state data if provided
        fin_data = state.get("financial", {})
        
        # Revenue
        revenue = fin_data.get("revenue", 2500000)
        prev_revenue = fin_data.get("previous_revenue", 2200000)
        change = ((revenue - prev_revenue) / prev_revenue * 100) if prev_revenue else 0
        
        metrics.append(Metric(
            name="Total Revenue",
            value=revenue,
            unit="currency",
            period="monthly",
            previous_value=prev_revenue,
            trend=TrendDirection.UP if change > 0 else TrendDirection.DOWN if change < 0 else TrendDirection.STABLE,
            change_percent=change,
            target=fin_data.get("revenue_target", 2400000),
            target_status="on_track" if revenue >= 2400000 else "at_risk",
            category=MetricCategory.FINANCIAL,
        ))
        
        # Gross Profit Margin
        gross_margin = fin_data.get("gross_margin", 0.42)
        metrics.append(Metric(
            name="Gross Margin",
            value=gross_margin * 100,
            unit="percentage",
            period="monthly",
            target=40,
            target_status="on_track" if gross_margin >= 0.40 else "behind",
            category=MetricCategory.FINANCIAL,
        ))
        
        # Operating Expenses
        opex = fin_data.get("operating_expenses", 850000)
        prev_opex = fin_data.get("previous_opex", 820000)
        opex_change = ((opex - prev_opex) / prev_opex * 100) if prev_opex else 0
        
        metrics.append(Metric(
            name="Operating Expenses",
            value=opex,
            unit="currency",
            period="monthly",
            previous_value=prev_opex,
            trend=TrendDirection.UP if opex_change > 0 else TrendDirection.DOWN,
            change_percent=opex_change,
            category=MetricCategory.FINANCIAL,
        ))
        
        # Net Income
        net_income = fin_data.get("net_income", 425000)
        metrics.append(Metric(
            name="Net Income",
            value=net_income,
            unit="currency",
            period="monthly",
            category=MetricCategory.FINANCIAL,
        ))
        
        # Cash Position
        cash = fin_data.get("cash", 3500000)
        metrics.append(Metric(
            name="Cash Position",
            value=cash,
            unit="currency",
            period="current",
            category=MetricCategory.FINANCIAL,
        ))
        
        # Accounts Receivable
        ar = fin_data.get("accounts_receivable", 580000)
        metrics.append(Metric(
            name="Accounts Receivable",
            value=ar,
            unit="currency",
            period="current",
            category=MetricCategory.FINANCIAL,
        ))
        
        return metrics
    
    async def get_sales_metrics(
        self,
        state: Dict[str, Any]
    ) -> List[Metric]:
        """Get sales metrics."""
        metrics = []
        sales_data = state.get("sales", {})
        
        # New Customers
        new_customers = sales_data.get("new_customers", 45)
        prev_customers = sales_data.get("previous_new_customers", 38)
        change = ((new_customers - prev_customers) / prev_customers * 100) if prev_customers else 0
        
        metrics.append(Metric(
            name="New Customers",
            value=new_customers,
            unit="number",
            period="monthly",
            previous_value=prev_customers,
            trend=TrendDirection.UP if change > 0 else TrendDirection.DOWN,
            change_percent=change,
            target=50,
            target_status="at_risk" if new_customers < 50 else "on_track",
            category=MetricCategory.SALES,
        ))
        
        # Sales Pipeline
        pipeline = sales_data.get("pipeline_value", 4200000)
        metrics.append(Metric(
            name="Sales Pipeline",
            value=pipeline,
            unit="currency",
            period="current",
            category=MetricCategory.SALES,
        ))
        
        # Win Rate
        win_rate = sales_data.get("win_rate", 0.28)
        metrics.append(Metric(
            name="Win Rate",
            value=win_rate * 100,
            unit="percentage",
            period="monthly",
            target=30,
            target_status="behind" if win_rate < 0.30 else "on_track",
            category=MetricCategory.SALES,
        ))
        
        # Average Deal Size
        avg_deal = sales_data.get("average_deal_size", 35000)
        metrics.append(Metric(
            name="Avg Deal Size",
            value=avg_deal,
            unit="currency",
            period="monthly",
            category=MetricCategory.SALES,
        ))
        
        return metrics
    
    async def get_operational_metrics(
        self,
        state: Dict[str, Any]
    ) -> List[Metric]:
        """Get operational metrics."""
        metrics = []
        ops_data = state.get("operations", {})
        
        # Invoice Processing Time
        processing_time = ops_data.get("invoice_processing_days", 3.2)
        metrics.append(Metric(
            name="Avg Invoice Processing",
            value=processing_time,
            unit="days",
            period="monthly",
            target=2,
            target_status="behind" if processing_time > 2 else "on_track",
            category=MetricCategory.OPERATIONS,
        ))
        
        # Automation Rate
        automation = ops_data.get("automation_rate", 0.65)
        metrics.append(Metric(
            name="Automation Rate",
            value=automation * 100,
            unit="percentage",
            period="current",
            target=75,
            target_status="at_risk" if automation < 0.75 else "on_track",
            category=MetricCategory.OPERATIONS,
        ))
        
        # Error Rate
        error_rate = ops_data.get("error_rate", 0.02)
        metrics.append(Metric(
            name="Processing Error Rate",
            value=error_rate * 100,
            unit="percentage",
            period="monthly",
            target=1,
            target_status="behind" if error_rate > 0.01 else "on_track",
            category=MetricCategory.OPERATIONS,
        ))
        
        return metrics
    
    async def get_customer_metrics(
        self,
        state: Dict[str, Any]
    ) -> List[Metric]:
        """Get customer metrics."""
        metrics = []
        cust_data = state.get("customer", {})
        
        # NPS Score
        nps = cust_data.get("nps", 42)
        prev_nps = cust_data.get("previous_nps", 38)
        
        metrics.append(Metric(
            name="NPS Score",
            value=nps,
            unit="score",
            period="monthly",
            previous_value=prev_nps,
            trend=TrendDirection.UP if nps > prev_nps else TrendDirection.DOWN,
            change_percent=((nps - prev_nps) / abs(prev_nps) * 100) if prev_nps else 0,
            target=50,
            target_status="at_risk" if nps < 50 else "on_track",
            category=MetricCategory.CUSTOMER,
        ))
        
        # Customer Churn Rate
        churn = cust_data.get("churn_rate", 0.035)
        metrics.append(Metric(
            name="Churn Rate",
            value=churn * 100,
            unit="percentage",
            period="monthly",
            target=2,
            target_status="behind" if churn > 0.02 else "on_track",
            category=MetricCategory.CUSTOMER,
        ))
        
        # Customer Lifetime Value
        ltv = cust_data.get("average_ltv", 45000)
        metrics.append(Metric(
            name="Avg Customer LTV",
            value=ltv,
            unit="currency",
            period="current",
            target=50000,
            target_status="at_risk" if ltv < 50000 else "on_track",
            category=MetricCategory.CUSTOMER,
        ))
        
        # Support Ticket Volume
        tickets = cust_data.get("support_tickets", 127)
        prev_tickets = cust_data.get("previous_tickets", 145)
        
        metrics.append(Metric(
            name="Support Tickets",
            value=tickets,
            unit="number",
            period="monthly",
            previous_value=prev_tickets,
            trend=TrendDirection.DOWN if tickets < prev_tickets else TrendDirection.UP,
            category=MetricCategory.CUSTOMER,
        ))
        
        return metrics
    
    async def get_hr_metrics(
        self,
        state: Dict[str, Any]
    ) -> List[Metric]:
        """Get HR metrics."""
        metrics = []
        hr_data = state.get("hr", {})
        
        # Employee Count
        employees = hr_data.get("total_employees", 156)
        metrics.append(Metric(
            name="Total Employees",
            value=employees,
            unit="number",
            period="current",
            category=MetricCategory.HR,
        ))
        
        # Turnover Rate
        turnover = hr_data.get("turnover_rate", 0.14)
        metrics.append(Metric(
            name="Employee Turnover",
            value=turnover * 100,
            unit="percentage",
            period="yearly",
            target=12,
            target_status="behind" if turnover > 0.12 else "on_track",
            category=MetricCategory.HR,
        ))
        
        # Open Positions
        open_positions = hr_data.get("open_positions", 12)
        metrics.append(Metric(
            name="Open Positions",
            value=open_positions,
            unit="number",
            period="current",
            category=MetricCategory.HR,
        ))
        
        return metrics
    
    async def detect_cross_functional_anomalies(
        self,
        metrics: Dict[str, List[Metric]]
    ) -> List[AnomalyAlert]:
        """Detect anomalies across all metric categories."""
        anomalies = []
        
        all_metrics = []
        for category_metrics in metrics.values():
            all_metrics.extend(category_metrics)
        
        for metric in all_metrics:
            # Check target status
            if metric.target_status == "behind":
                anomalies.append(AnomalyAlert(
                    id=f"anomaly_{metric.name.lower().replace(' ', '_')}",
                    title=f"{metric.name} Behind Target",
                    description=f"{metric.name} is currently {metric.value:.1f}{self._get_unit_suffix(metric.unit)} vs target of {metric.target:.1f}{self._get_unit_suffix(metric.unit)}",
                    severity=InsightSeverity.WARNING,
                    category=metric.category,
                    metric_name=metric.name,
                    current_value=metric.value,
                    expected_range=(metric.target * 0.9, metric.target * 1.1) if metric.target else (0, 0),
                    requires_action=True,
                    recommended_action=f"Review {metric.name.lower()} drivers and develop improvement plan",
                ))
            
            # Check significant changes
            if metric.previous_value and abs(metric.change_percent) > 20:
                direction = "increased" if metric.change_percent > 0 else "decreased"
                severity = InsightSeverity.WARNING
                
                # Some metrics are good when up, some when down
                if metric.name in ["Churn Rate", "Error Rate", "Operating Expenses", "Support Tickets"]:
                    severity = InsightSeverity.POSITIVE if metric.change_percent < 0 else InsightSeverity.WARNING
                elif metric.name in ["Revenue", "New Customers", "NPS Score", "Win Rate"]:
                    severity = InsightSeverity.POSITIVE if metric.change_percent > 0 else InsightSeverity.WARNING
                
                anomalies.append(AnomalyAlert(
                    id=f"change_{metric.name.lower().replace(' ', '_')}",
                    title=f"{metric.name} {direction.title()} Significantly",
                    description=f"{metric.name} {direction} by {abs(metric.change_percent):.1f}% from {metric.previous_value:.1f} to {metric.value:.1f}",
                    severity=severity,
                    category=metric.category,
                    metric_name=metric.name,
                    current_value=metric.value,
                    expected_range=(metric.previous_value * 0.9, metric.previous_value * 1.1),
                ))
        
        return anomalies
    
    async def identify_trends(
        self,
        metrics: Dict[str, List[Metric]]
    ) -> List[Dict[str, Any]]:
        """Identify trends across metrics."""
        trends = []
        
        for category, category_metrics in metrics.items():
            # Count trends by direction
            up = sum(1 for m in category_metrics if m.trend == TrendDirection.UP)
            down = sum(1 for m in category_metrics if m.trend == TrendDirection.DOWN)
            stable = sum(1 for m in category_metrics if m.trend == TrendDirection.STABLE)
            
            overall_trend = "mixed"
            if up > down + stable:
                overall_trend = "improving"
            elif down > up + stable:
                overall_trend = "declining"
            elif stable >= up + down:
                overall_trend = "stable"
            
            trends.append({
                "category": category,
                "overall_trend": overall_trend,
                "metrics_up": up,
                "metrics_down": down,
                "metrics_stable": stable,
                "notable_changes": [
                    {
                        "metric": m.name,
                        "change": m.change_percent,
                        "trend": m.trend.value,
                    }
                    for m in category_metrics
                    if abs(m.change_percent) > 10
                ],
            })
        
        return trends
    
    async def generate_executive_insights(
        self,
        metrics: Dict[str, List[Metric]],
        anomalies: List[AnomalyAlert],
        trends: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate AI insights for executives."""
        key_insights = []
        actions = []
        questions = []
        
        # Analyze financial health
        financial = metrics.get("financial", [])
        revenue_metric = next((m for m in financial if m.name == "Total Revenue"), None)
        margin_metric = next((m for m in financial if m.name == "Gross Margin"), None)
        
        if revenue_metric and revenue_metric.change_percent > 10:
            key_insights.append(AIInsight(
                id="insight_revenue_growth",
                title="Strong Revenue Growth",
                description=f"Revenue grew {revenue_metric.change_percent:.1f}% month-over-month, indicating strong demand.",
                severity=InsightSeverity.POSITIVE,
                category="trend",
                confidence=0.9,
                source_metrics=["Total Revenue"],
            ))
        elif revenue_metric and revenue_metric.change_percent < -5:
            key_insights.append(AIInsight(
                id="insight_revenue_decline",
                title="Revenue Decline Warning",
                description=f"Revenue declined {abs(revenue_metric.change_percent):.1f}%. Investigate sales pipeline and churn.",
                severity=InsightSeverity.CRITICAL,
                category="risk",
                confidence=0.85,
                source_metrics=["Total Revenue"],
            ))
            
            actions.append(RecommendedAction(
                title="Review Sales Pipeline",
                description="Conduct emergency review of sales pipeline and active deals",
                priority="high",
                expected_impact="Identify and address revenue headwinds",
                owner_suggestion="VP Sales",
                deadline_suggestion="This week",
            ))
        
        # Cross-functional analysis
        customer = metrics.get("customer", [])
        churn_metric = next((m for m in customer if m.name == "Churn Rate"), None)
        nps_metric = next((m for m in customer if m.name == "NPS Score"), None)
        
        if churn_metric and nps_metric:
            if churn_metric.value > 3 and (nps_metric.trend == TrendDirection.DOWN or nps_metric.value < 40):
                key_insights.append(AIInsight(
                    id="insight_customer_health",
                    title="Customer Health Concern",
                    description="Rising churn combined with declining NPS suggests systemic customer satisfaction issues.",
                    severity=InsightSeverity.CRITICAL,
                    category="risk",
                    confidence=0.8,
                    source_metrics=["Churn Rate", "NPS Score"],
                ))
                
                questions.append(ExecutiveQuestion(
                    question="What is driving the increase in churn and decline in NPS?",
                    context="Both metrics are trending negatively, suggesting a deeper issue",
                    priority="high",
                    related_metrics=["Churn Rate", "NPS Score"],
                ))
                
                actions.append(RecommendedAction(
                    title="Customer Experience Review",
                    description="Conduct comprehensive customer experience review and implement immediate improvements",
                    priority="high",
                    expected_impact="Reduce churn by 30-50%",
                    owner_suggestion="Customer Success",
                    deadline_suggestion="30 days",
                ))
        
        # Operational efficiency
        operations = metrics.get("operations", [])
        automation_metric = next((m for m in operations if m.name == "Automation Rate"), None)
        error_metric = next((m for m in operations if m.name == "Processing Error Rate"), None)
        
        if automation_metric and automation_metric.value < 70:
            key_insights.append(AIInsight(
                id="insight_automation",
                title="Automation Opportunity",
                description=f"Automation rate at {automation_metric.value:.1f}% indicates opportunity for efficiency gains.",
                severity=InsightSeverity.INFO,
                category="opportunity",
                confidence=0.75,
                source_metrics=["Automation Rate"],
            ))
            
            questions.append(ExecutiveQuestion(
                question="What processes could be automated to improve efficiency?",
                context="Current automation rate leaves significant room for improvement",
                priority="medium",
                related_metrics=["Automation Rate", "Processing Error Rate"],
            ))
        
        # HR concerns
        hr = metrics.get("hr", [])
        turnover_metric = next((m for m in hr if m.name == "Employee Turnover"), None)
        
        if turnover_metric and turnover_metric.value > 15:
            key_insights.append(AIInsight(
                id="insight_turnover",
                title="High Employee Turnover",
                description=f"Turnover at {turnover_metric.value:.1f}% is above healthy levels. This impacts productivity and costs.",
                severity=InsightSeverity.WARNING,
                category="risk",
                confidence=0.85,
                source_metrics=["Employee Turnover"],
            ))
            
            actions.append(RecommendedAction(
                title="Retention Initiative",
                description="Launch employee retention program with focus on top performers",
                priority="medium",
                expected_impact="Reduce turnover by 25-40%",
                owner_suggestion="HR",
                deadline_suggestion="60 days",
            ))
        
        # Add some standard questions
        questions.extend([
            ExecutiveQuestion(
                question="Are we on track to meet quarterly targets?",
                context="Review progress against key quarterly goals",
                priority="high",
                related_metrics=["Total Revenue", "New Customers", "Gross Margin"],
            ),
            ExecutiveQuestion(
                question="What are the top risks to achieving our goals?",
                context="Identify and prioritize risks that could impact performance",
                priority="high",
                related_metrics=[],
            ),
        ])
        
        return {
            "key_insights": key_insights,
            "actions": actions,
            "questions": questions,
        }
    
    def _calculate_health_score(
        self,
        metrics: Dict[str, List[Metric]],
        anomalies: List[AnomalyAlert]
    ) -> float:
        """Calculate overall organizational health score."""
        score = 100.0
        
        # Deduct for metrics behind target
        for category_metrics in metrics.values():
            for metric in category_metrics:
                if metric.target_status == "behind":
                    score -= 5
                elif metric.target_status == "at_risk":
                    score -= 2
        
        # Deduct for anomalies
        for anomaly in anomalies:
            if anomaly.severity == InsightSeverity.CRITICAL:
                score -= 10
            elif anomaly.severity == InsightSeverity.WARNING:
                score -= 5
        
        return max(0, min(100, score))
    
    def _generate_summary(
        self,
        metrics: Dict[str, List[Metric]],
        anomalies: List[AnomalyAlert],
        insights: Dict[str, Any]
    ) -> str:
        """Generate executive summary text."""
        # Get key metrics
        financial = metrics.get("financial", [])
        revenue = next((m for m in financial if m.name == "Total Revenue"), None)
        
        summary_parts = []
        
        if revenue:
            if revenue.change_percent > 5:
                summary_parts.append(f"Revenue grew {revenue.change_percent:.1f}% to ${revenue.value:,.0f}.")
            elif revenue.change_percent < -5:
                summary_parts.append(f"Revenue declined {abs(revenue.change_percent):.1f}% to ${revenue.value:,.0f}.")
            else:
                summary_parts.append(f"Revenue remained stable at ${revenue.value:,.0f}.")
        
        critical_count = sum(1 for a in anomalies if a.severity == InsightSeverity.CRITICAL)
        warning_count = sum(1 for a in anomalies if a.severity == InsightSeverity.WARNING)
        
        if critical_count > 0:
            summary_parts.append(f"{critical_count} critical issue(s) require immediate attention.")
        if warning_count > 0:
            summary_parts.append(f"{warning_count} warning(s) to monitor.")
        
        action_count = len(insights.get("actions", []))
        if action_count > 0:
            summary_parts.append(f"{action_count} recommended action(s).")
        
        return " ".join(summary_parts)
    
    def _get_unit_suffix(self, unit: str) -> str:
        """Get display suffix for unit type."""
        return {
            "percentage": "%",
            "currency": "",
            "number": "",
            "days": " days",
            "score": "",
        }.get(unit, "")
    
    def get_last_dashboard(self) -> Optional[ExecutiveDashboard]:
        """Get the last generated dashboard."""
        return self._last_dashboard
