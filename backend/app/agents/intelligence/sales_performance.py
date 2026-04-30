"""
Sales Performance Agent
Analytics and insights for sales team performance optimization.
"""
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import math
import structlog

from app.agents.base import BaseAgent

logger = structlog.get_logger()


class SalesStage(str, Enum):
    """Sales pipeline stages."""
    PROSPECT = "prospect"
    QUALIFIED = "qualified"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"


class PerformanceTier(str, Enum):
    """Rep performance tiers."""
    TOP_PERFORMER = "top_performer"
    ABOVE_AVERAGE = "above_average"
    AVERAGE = "average"
    BELOW_AVERAGE = "below_average"
    UNDERPERFORMING = "underperforming"


class DealHealth(str, Enum):
    """Deal health status."""
    HEALTHY = "healthy"
    AT_RISK = "at_risk"
    STALLED = "stalled"
    SLIPPING = "slipping"


@dataclass
class SalesRep:
    """Sales representative profile."""
    id: str
    name: str
    team: str
    quota: float = 0.0
    closed_revenue: float = 0.0
    pipeline_value: float = 0.0
    deals_closed: int = 0
    deals_lost: int = 0
    avg_deal_size: float = 0.0
    avg_sales_cycle_days: float = 0.0
    win_rate: float = 0.0
    activities_count: int = 0
    performance_tier: PerformanceTier = PerformanceTier.AVERAGE
    quota_attainment: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "team": self.team,
            "quota": self.quota,
            "closed_revenue": self.closed_revenue,
            "pipeline_value": self.pipeline_value,
            "deals_closed": self.deals_closed,
            "deals_lost": self.deals_lost,
            "avg_deal_size": self.avg_deal_size,
            "avg_sales_cycle_days": self.avg_sales_cycle_days,
            "win_rate": self.win_rate,
            "activities_count": self.activities_count,
            "performance_tier": self.performance_tier.value,
            "quota_attainment": self.quota_attainment,
        }


@dataclass
class Deal:
    """Sales deal/opportunity."""
    id: str
    name: str
    amount: float
    stage: SalesStage
    rep_id: str
    customer_id: str
    created_at: datetime
    expected_close_date: Optional[datetime] = None
    last_activity_date: Optional[datetime] = None
    probability: float = 0.0
    days_in_stage: int = 0
    health: DealHealth = DealHealth.HEALTHY
    risk_factors: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "amount": self.amount,
            "stage": self.stage.value,
            "rep_id": self.rep_id,
            "customer_id": self.customer_id,
            "created_at": self.created_at.isoformat(),
            "expected_close_date": self.expected_close_date.isoformat() if self.expected_close_date else None,
            "probability": self.probability,
            "days_in_stage": self.days_in_stage,
            "health": self.health.value,
            "risk_factors": self.risk_factors,
        }


@dataclass
class PipelineAnalysis:
    """Pipeline analysis results."""
    total_value: float
    weighted_value: float
    deal_count: int
    avg_deal_size: float
    by_stage: Dict[str, Dict[str, Any]]
    by_rep: Dict[str, Dict[str, Any]]
    healthy_deals: int
    at_risk_deals: int
    stalled_deals: int
    expected_close_this_month: float
    expected_close_this_quarter: float
    coverage_ratio: float  # Pipeline/Quota ratio


@dataclass
class SalesCoachingRecommendation:
    """AI-generated coaching recommendation."""
    rep_id: str
    rep_name: str
    priority: str  # high, medium, low
    focus_area: str
    recommendation: str
    expected_impact: str
    action_items: List[str] = field(default_factory=list)


@dataclass
class SalesPerformanceInsight:
    """Sales performance insight."""
    id: str
    category: str  # pipeline, rep, deal, forecast, trend
    title: str
    description: str
    severity: str  # info, warning, critical, positive
    metrics: Dict[str, Any] = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)


@dataclass
class SalesPerformanceReport:
    """Complete sales performance report."""
    generated_at: datetime
    period: str
    
    # Pipeline analysis
    pipeline: PipelineAnalysis
    
    # Team performance
    team_quota: float
    team_attainment: float
    team_closed_revenue: float
    
    # Reps
    reps: List[SalesRep]
    top_performers: List[str]
    needs_coaching: List[str]
    
    # Deals
    at_risk_deals: List[Deal]
    top_deals: List[Deal]
    
    # Insights
    insights: List[SalesPerformanceInsight]
    coaching_recommendations: List[SalesCoachingRecommendation]
    
    # Forecast
    forecast_current_month: float
    forecast_current_quarter: float
    forecast_confidence: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "generated_at": self.generated_at.isoformat(),
            "period": self.period,
            "pipeline": {
                "total_value": self.pipeline.total_value,
                "weighted_value": self.pipeline.weighted_value,
                "deal_count": self.pipeline.deal_count,
                "avg_deal_size": self.pipeline.avg_deal_size,
                "by_stage": self.pipeline.by_stage,
                "healthy_deals": self.pipeline.healthy_deals,
                "at_risk_deals": self.pipeline.at_risk_deals,
                "coverage_ratio": self.pipeline.coverage_ratio,
            },
            "team": {
                "quota": self.team_quota,
                "attainment": self.team_attainment,
                "closed_revenue": self.team_closed_revenue,
            },
            "reps": [r.to_dict() for r in self.reps],
            "top_performers": self.top_performers,
            "needs_coaching": self.needs_coaching,
            "at_risk_deals": [d.to_dict() for d in self.at_risk_deals],
            "top_deals": [d.to_dict() for d in self.top_deals],
            "insights": [
                {
                    "id": i.id,
                    "category": i.category,
                    "title": i.title,
                    "description": i.description,
                    "severity": i.severity,
                }
                for i in self.insights
            ],
            "coaching_recommendations": [
                {
                    "rep_id": c.rep_id,
                    "rep_name": c.rep_name,
                    "priority": c.priority,
                    "focus_area": c.focus_area,
                    "recommendation": c.recommendation,
                }
                for c in self.coaching_recommendations
            ],
            "forecast": {
                "current_month": self.forecast_current_month,
                "current_quarter": self.forecast_current_quarter,
                "confidence": self.forecast_confidence,
            },
        }


class SalesPerformanceAgent(BaseAgent):
    """
    Sales Performance Agent for team analytics and optimization.
    
    Capabilities:
    - Pipeline analysis and forecasting
    - Rep performance tracking
    - Deal health monitoring
    - Win/loss analysis
    - Coaching recommendations
    - Activity tracking
    """
    
    agent_name = "SalesPerformanceAgent"
    
    # Stage probability defaults
    STAGE_PROBABILITIES = {
        SalesStage.PROSPECT: 0.10,
        SalesStage.QUALIFIED: 0.25,
        SalesStage.PROPOSAL: 0.50,
        SalesStage.NEGOTIATION: 0.75,
        SalesStage.CLOSED_WON: 1.0,
        SalesStage.CLOSED_LOST: 0.0,
    }
    
    # Days thresholds for deal health
    STALL_THRESHOLD_DAYS = 14
    INACTIVITY_THRESHOLD_DAYS = 7
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._last_report: Optional[SalesPerformanceReport] = None
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate sales performance analysis."""
        period = state.get("period", "monthly")
        
        self.logger.info("analyzing_sales_performance", period=period)
        
        try:
            # Get data
            deals = state.get("deals", [])
            reps = state.get("reps", [])
            activities = state.get("activities", [])
            
            if not deals:
                deals = await self._get_deals(state)
            if not reps:
                reps = await self._get_reps(state)
            
            # Analyze pipeline
            pipeline = await self.analyze_pipeline(deals)
            
            # Analyze rep performance
            rep_performance = await self.analyze_rep_performance(reps, deals, activities)
            
            # Assess deal health
            assessed_deals = await self.assess_deal_health(deals)
            
            # Generate forecast
            forecast = await self.generate_forecast(deals, rep_performance, period)
            
            # Generate insights
            insights = await self.generate_insights(
                pipeline=pipeline,
                reps=rep_performance,
                deals=assessed_deals,
                forecast=forecast
            )
            
            # Generate coaching recommendations
            coaching = await self.generate_coaching_recommendations(rep_performance, deals)
            
            # Build report
            at_risk = [d for d in assessed_deals if d.health in [DealHealth.AT_RISK, DealHealth.STALLED]]
            top_deals = sorted([d for d in assessed_deals if d.stage not in [SalesStage.CLOSED_WON, SalesStage.CLOSED_LOST]], 
                              key=lambda x: x.amount, reverse=True)[:5]
            
            # Calculate team metrics
            team_quota = sum(r.quota for r in rep_performance)
            team_closed = sum(r.closed_revenue for r in rep_performance)
            team_attainment = (team_closed / team_quota * 100) if team_quota > 0 else 0
            
            # Identify top performers and those needing coaching
            sorted_reps = sorted(rep_performance, key=lambda r: r.quota_attainment, reverse=True)
            top_performers = [r.name for r in sorted_reps[:3] if r.quota_attainment >= 80]
            needs_coaching = [r.name for r in sorted_reps if r.quota_attainment < 50]
            
            report = SalesPerformanceReport(
                generated_at=datetime.utcnow(),
                period=period,
                pipeline=pipeline,
                team_quota=team_quota,
                team_attainment=team_attainment,
                team_closed_revenue=team_closed,
                reps=rep_performance,
                top_performers=top_performers,
                needs_coaching=needs_coaching,
                at_risk_deals=at_risk[:10],
                top_deals=top_deals,
                insights=insights,
                coaching_recommendations=coaching,
                forecast_current_month=forecast.get("current_month", 0),
                forecast_current_quarter=forecast.get("current_quarter", 0),
                forecast_confidence=forecast.get("confidence", 0.7),
            )
            
            self._last_report = report
            state["sales_performance"] = report.to_dict()
            
            self.logger.info(
                "sales_performance_analyzed",
                pipeline_value=pipeline.total_value,
                team_attainment=team_attainment,
                at_risk_deals=len(at_risk)
            )
            
        except Exception as e:
            self.logger.error("sales_performance_failed", error=str(e))
            state["error"] = str(e)
        
        return state
    
    async def analyze_pipeline(self, deals: List[Dict]) -> PipelineAnalysis:
        """Analyze sales pipeline."""
        # Filter active deals
        active_deals = [
            d for d in deals 
            if d.get("stage") not in ["closed_won", "closed_lost"]
        ]
        
        total_value = sum(d.get("amount", 0) for d in active_deals)
        weighted_value = sum(
            d.get("amount", 0) * d.get("probability", 0.5) 
            for d in active_deals
        )
        
        deal_count = len(active_deals)
        avg_deal_size = total_value / deal_count if deal_count > 0 else 0
        
        # By stage analysis
        by_stage = {}
        for stage in SalesStage:
            stage_deals = [d for d in active_deals if d.get("stage") == stage.value]
            by_stage[stage.value] = {
                "count": len(stage_deals),
                "value": sum(d.get("amount", 0) for d in stage_deals),
                "avg_days": sum(d.get("days_in_stage", 0) for d in stage_deals) / len(stage_deals) if stage_deals else 0,
            }
        
        # By rep analysis
        by_rep = {}
        for deal in active_deals:
            rep_id = deal.get("rep_id", "unknown")
            if rep_id not in by_rep:
                by_rep[rep_id] = {"count": 0, "value": 0}
            by_rep[rep_id]["count"] += 1
            by_rep[rep_id]["value"] += deal.get("amount", 0)
        
        # Deal health counts
        healthy = sum(1 for d in active_deals if d.get("health", "healthy") == "healthy")
        at_risk = sum(1 for d in active_deals if d.get("health") == "at_risk")
        stalled = sum(1 for d in active_deals if d.get("health") == "stalled")
        
        # Expected close calculations
        now = datetime.utcnow()
        month_end = now.replace(day=28) + timedelta(days=4)
        month_end = month_end.replace(day=1) - timedelta(days=1)
        
        expected_this_month = sum(
            d.get("amount", 0) * d.get("probability", 0.5)
            for d in active_deals
            if d.get("expected_close_date") and 
            datetime.fromisoformat(d["expected_close_date"].replace("Z", "+00:00")).date() <= month_end.date()
        )
        
        # Assume 2M quota for coverage calculation
        coverage_ratio = total_value / 2000000 if total_value > 0 else 0
        
        return PipelineAnalysis(
            total_value=total_value,
            weighted_value=weighted_value,
            deal_count=deal_count,
            avg_deal_size=avg_deal_size,
            by_stage=by_stage,
            by_rep=by_rep,
            healthy_deals=healthy,
            at_risk_deals=at_risk,
            stalled_deals=stalled,
            expected_close_this_month=expected_this_month,
            expected_close_this_quarter=expected_this_month * 3,  # Simplified
            coverage_ratio=coverage_ratio,
        )
    
    async def analyze_rep_performance(
        self,
        reps: List[Dict],
        deals: List[Dict],
        activities: List[Dict]
    ) -> List[SalesRep]:
        """Analyze individual rep performance."""
        rep_performance = []
        
        for rep_data in reps:
            rep_id = rep_data.get("id")
            
            # Get rep's deals
            rep_deals = [d for d in deals if d.get("rep_id") == rep_id]
            won_deals = [d for d in rep_deals if d.get("stage") == "closed_won"]
            lost_deals = [d for d in rep_deals if d.get("stage") == "closed_lost"]
            open_deals = [d for d in rep_deals if d.get("stage") not in ["closed_won", "closed_lost"]]
            
            # Calculate metrics
            closed_revenue = sum(d.get("amount", 0) for d in won_deals)
            pipeline_value = sum(d.get("amount", 0) for d in open_deals)
            deals_closed = len(won_deals)
            deals_lost = len(lost_deals)
            
            total_closed = deals_closed + deals_lost
            win_rate = (deals_closed / total_closed * 100) if total_closed > 0 else 0
            
            avg_deal_size = closed_revenue / deals_closed if deals_closed > 0 else 0
            
            # Calculate avg sales cycle
            cycle_days = []
            for deal in won_deals:
                if deal.get("created_at") and deal.get("closed_at"):
                    created = datetime.fromisoformat(deal["created_at"].replace("Z", "+00:00"))
                    closed = datetime.fromisoformat(deal["closed_at"].replace("Z", "+00:00"))
                    cycle_days.append((closed - created).days)
            avg_cycle = sum(cycle_days) / len(cycle_days) if cycle_days else 45
            
            # Get activity count
            rep_activities = [a for a in activities if a.get("rep_id") == rep_id]
            activities_count = len(rep_activities)
            
            # Calculate quota attainment
            quota = rep_data.get("quota", 250000)
            quota_attainment = (closed_revenue / quota * 100) if quota > 0 else 0
            
            # Determine performance tier
            if quota_attainment >= 120:
                tier = PerformanceTier.TOP_PERFORMER
            elif quota_attainment >= 90:
                tier = PerformanceTier.ABOVE_AVERAGE
            elif quota_attainment >= 70:
                tier = PerformanceTier.AVERAGE
            elif quota_attainment >= 50:
                tier = PerformanceTier.BELOW_AVERAGE
            else:
                tier = PerformanceTier.UNDERPERFORMING
            
            rep_performance.append(SalesRep(
                id=rep_id,
                name=rep_data.get("name", f"Rep {rep_id}"),
                team=rep_data.get("team", "Sales"),
                quota=quota,
                closed_revenue=closed_revenue,
                pipeline_value=pipeline_value,
                deals_closed=deals_closed,
                deals_lost=deals_lost,
                avg_deal_size=avg_deal_size,
                avg_sales_cycle_days=avg_cycle,
                win_rate=win_rate,
                activities_count=activities_count,
                performance_tier=tier,
                quota_attainment=quota_attainment,
            ))
        
        return rep_performance
    
    async def assess_deal_health(self, deals: List[Dict]) -> List[Deal]:
        """Assess health of each deal."""
        assessed_deals = []
        now = datetime.utcnow()
        
        for deal_data in deals:
            stage = SalesStage(deal_data.get("stage", "prospect"))
            
            if stage in [SalesStage.CLOSED_WON, SalesStage.CLOSED_LOST]:
                continue  # Skip closed deals
            
            risk_factors = []
            health = DealHealth.HEALTHY
            
            # Check days in stage
            days_in_stage = deal_data.get("days_in_stage", 0)
            if days_in_stage > self.STALL_THRESHOLD_DAYS:
                risk_factors.append(f"Stalled in {stage.value} for {days_in_stage} days")
                health = DealHealth.STALLED
            
            # Check last activity
            last_activity = deal_data.get("last_activity_date")
            if last_activity:
                last_activity_dt = datetime.fromisoformat(last_activity.replace("Z", "+00:00"))
                days_since_activity = (now - last_activity_dt).days
                if days_since_activity > self.INACTIVITY_THRESHOLD_DAYS:
                    risk_factors.append(f"No activity for {days_since_activity} days")
                    if health == DealHealth.HEALTHY:
                        health = DealHealth.AT_RISK
            
            # Check expected close date
            expected_close = deal_data.get("expected_close_date")
            if expected_close:
                expected_dt = datetime.fromisoformat(expected_close.replace("Z", "+00:00"))
                if expected_dt < now:
                    risk_factors.append("Past expected close date")
                    health = DealHealth.SLIPPING
                elif (expected_dt - now).days < 7 and stage == SalesStage.PROSPECT:
                    risk_factors.append("Close date soon but early stage")
                    health = DealHealth.AT_RISK
            
            # Check deal size anomalies
            amount = deal_data.get("amount", 0)
            if amount > 100000 and deal_data.get("probability", 0.5) < 0.3:
                risk_factors.append("Large deal with low probability")
                if health == DealHealth.HEALTHY:
                    health = DealHealth.AT_RISK
            
            assessed_deals.append(Deal(
                id=deal_data.get("id", ""),
                name=deal_data.get("name", ""),
                amount=amount,
                stage=stage,
                rep_id=deal_data.get("rep_id", ""),
                customer_id=deal_data.get("customer_id", ""),
                created_at=datetime.fromisoformat(deal_data.get("created_at", datetime.utcnow().isoformat()).replace("Z", "+00:00")),
                expected_close_date=datetime.fromisoformat(expected_close.replace("Z", "+00:00")) if expected_close else None,
                probability=deal_data.get("probability", self.STAGE_PROBABILITIES.get(stage, 0.5)),
                days_in_stage=days_in_stage,
                health=health,
                risk_factors=risk_factors,
            ))
        
        return assessed_deals
    
    async def generate_forecast(
        self,
        deals: List[Dict],
        reps: List[SalesRep],
        period: str
    ) -> Dict[str, Any]:
        """Generate sales forecast."""
        # Simple weighted forecast
        active_deals = [d for d in deals if d.get("stage") not in ["closed_won", "closed_lost"]]
        
        weighted_pipeline = sum(
            d.get("amount", 0) * d.get("probability", 0.5)
            for d in active_deals
        )
        
        # Already closed this period
        already_closed = sum(r.closed_revenue for r in reps)
        
        # Forecast = closed + weighted pipeline
        forecast_month = already_closed + (weighted_pipeline * 0.4)  # Assume 40% closes this month
        forecast_quarter = already_closed + weighted_pipeline
        
        # Confidence based on historical accuracy (placeholder)
        confidence = 0.7
        
        return {
            "current_month": forecast_month,
            "current_quarter": forecast_quarter,
            "confidence": confidence,
            "components": {
                "already_closed": already_closed,
                "weighted_pipeline": weighted_pipeline,
            }
        }
    
    async def generate_insights(
        self,
        pipeline: PipelineAnalysis,
        reps: List[SalesRep],
        deals: List[Deal],
        forecast: Dict[str, Any]
    ) -> List[SalesPerformanceInsight]:
        """Generate performance insights."""
        insights = []
        
        # Pipeline health
        if pipeline.coverage_ratio < 2.0:
            insights.append(SalesPerformanceInsight(
                id="insight_pipeline_coverage",
                category="pipeline",
                title="Low Pipeline Coverage",
                description=f"Pipeline coverage is {pipeline.coverage_ratio:.1f}x quota. Aim for 3x coverage.",
                severity="warning",
                recommendations=["Increase prospecting activities", "Review lead sources"],
            ))
        elif pipeline.coverage_ratio >= 4.0:
            insights.append(SalesPerformanceInsight(
                id="insight_pipeline_strong",
                category="pipeline",
                title="Strong Pipeline",
                description=f"Excellent pipeline coverage at {pipeline.coverage_ratio:.1f}x quota.",
                severity="positive",
            ))
        
        # At-risk deals
        if pipeline.at_risk_deals > pipeline.deal_count * 0.3:
            insights.append(SalesPerformanceInsight(
                id="insight_deals_at_risk",
                category="deal",
                title="High Number of At-Risk Deals",
                description=f"{pipeline.at_risk_deals} deals ({pipeline.at_risk_deals/pipeline.deal_count*100:.0f}%) are at risk.",
                severity="critical",
                recommendations=["Conduct deal reviews", "Increase customer engagement"],
            ))
        
        # Rep performance insights
        underperformers = [r for r in reps if r.performance_tier == PerformanceTier.UNDERPERFORMING]
        if underperformers:
            insights.append(SalesPerformanceInsight(
                id="insight_underperformers",
                category="rep",
                title="Reps Needing Support",
                description=f"{len(underperformers)} rep(s) are significantly below quota.",
                severity="warning",
                metrics={"reps": [r.name for r in underperformers]},
                recommendations=["Schedule coaching sessions", "Review territory assignments"],
            ))
        
        top_performers = [r for r in reps if r.performance_tier == PerformanceTier.TOP_PERFORMER]
        if top_performers:
            insights.append(SalesPerformanceInsight(
                id="insight_top_performers",
                category="rep",
                title="Top Performers",
                description=f"{len(top_performers)} rep(s) exceeding quota by 20%+.",
                severity="positive",
                metrics={"reps": [r.name for r in top_performers]},
            ))
        
        # Win rate insight
        avg_win_rate = sum(r.win_rate for r in reps) / len(reps) if reps else 0
        if avg_win_rate < 25:
            insights.append(SalesPerformanceInsight(
                id="insight_win_rate",
                category="trend",
                title="Low Team Win Rate",
                description=f"Team average win rate is {avg_win_rate:.1f}%. Industry benchmark is 30%.",
                severity="warning",
                recommendations=["Analyze lost deal reasons", "Improve qualification process"],
            ))
        
        return insights
    
    async def generate_coaching_recommendations(
        self,
        reps: List[SalesRep],
        deals: List[Dict]
    ) -> List[SalesCoachingRecommendation]:
        """Generate personalized coaching recommendations."""
        recommendations = []
        
        for rep in reps:
            if rep.performance_tier in [PerformanceTier.UNDERPERFORMING, PerformanceTier.BELOW_AVERAGE]:
                # Determine focus area
                if rep.win_rate < 20:
                    recommendations.append(SalesCoachingRecommendation(
                        rep_id=rep.id,
                        rep_name=rep.name,
                        priority="high",
                        focus_area="Qualification",
                        recommendation="Focus on improving deal qualification to increase win rate.",
                        expected_impact="10-15% improvement in win rate",
                        action_items=[
                            "Review MEDDIC/BANT qualification criteria",
                            "Shadow top performer on discovery calls",
                            "Weekly deal review sessions",
                        ],
                    ))
                elif rep.avg_deal_size < sum(r.avg_deal_size for r in reps) / len(reps) * 0.7:
                    recommendations.append(SalesCoachingRecommendation(
                        rep_id=rep.id,
                        rep_name=rep.name,
                        priority="medium",
                        focus_area="Deal Size",
                        recommendation="Focus on selling larger deals or expanding existing opportunities.",
                        expected_impact="20-30% increase in average deal size",
                        action_items=[
                            "Identify upsell opportunities",
                            "Multi-threading training",
                            "Executive engagement coaching",
                        ],
                    ))
                elif rep.activities_count < 50:
                    recommendations.append(SalesCoachingRecommendation(
                        rep_id=rep.id,
                        rep_name=rep.name,
                        priority="high",
                        focus_area="Activity Level",
                        recommendation="Increase prospecting and customer engagement activities.",
                        expected_impact="More pipeline generation",
                        action_items=[
                            "Set daily activity targets",
                            "Time blocking for prospecting",
                            "Review messaging and outreach strategy",
                        ],
                    ))
        
        return recommendations
    
    async def _get_deals(self, state: Dict[str, Any]) -> List[Dict]:
        """Get deals data (mock)."""
        # Return mock data for demonstration
        return [
            {
                "id": "deal_1",
                "name": "Enterprise Deal - Acme Corp",
                "amount": 75000,
                "stage": "proposal",
                "rep_id": "rep_1",
                "customer_id": "cust_1",
                "created_at": (datetime.utcnow() - timedelta(days=30)).isoformat(),
                "expected_close_date": (datetime.utcnow() + timedelta(days=15)).isoformat(),
                "probability": 0.5,
                "days_in_stage": 5,
            },
            {
                "id": "deal_2",
                "name": "SMB Deal - TechStart",
                "amount": 25000,
                "stage": "negotiation",
                "rep_id": "rep_2",
                "customer_id": "cust_2",
                "created_at": (datetime.utcnow() - timedelta(days=45)).isoformat(),
                "expected_close_date": (datetime.utcnow() + timedelta(days=5)).isoformat(),
                "probability": 0.75,
                "days_in_stage": 10,
            },
        ]
    
    async def _get_reps(self, state: Dict[str, Any]) -> List[Dict]:
        """Get sales reps data (mock)."""
        return [
            {"id": "rep_1", "name": "Sarah Johnson", "team": "Enterprise", "quota": 300000},
            {"id": "rep_2", "name": "Mike Chen", "team": "SMB", "quota": 200000},
            {"id": "rep_3", "name": "Emily Davis", "team": "Enterprise", "quota": 300000},
        ]
    
    def get_last_report(self) -> Optional[SalesPerformanceReport]:
        """Get last generated report."""
        return self._last_report
