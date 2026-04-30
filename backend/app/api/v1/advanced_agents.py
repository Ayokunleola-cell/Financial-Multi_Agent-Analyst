"""
Advanced Agents API
REST endpoints for audit, fraud detection, customer intelligence, and executive dashboard.
"""
from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import structlog

from app.agents.audit import (
    ContinuousAuditAgent,
    FraudDetectionAgent,
    Severity,
    ViolationType,
    FraudIndicator,
    RiskLevel,
)
from app.agents.intelligence import (
    CustomerIntelligenceAgent,
    ChurnRisk,
    SalesPerformanceAgent,
    MarketIntelligenceAgent,
)
from app.agents.management import (
    ExecutiveDashboardAgent,
)

logger = structlog.get_logger()
router = APIRouter(prefix="/advanced-agents", tags=["advanced-agents"])


# Request/Response Models
class AuditRunRequest(BaseModel):
    """Request to run continuous audit."""
    include_users: bool = Field(True, description="Include SOD testing")
    include_approvals: bool = Field(True, description="Include approval limit testing")
    include_transactions: bool = Field(True, description="Include anomaly detection")
    include_vendors: bool = Field(True, description="Include vendor monitoring")


class AuditViolationResponse(BaseModel):
    """Audit violation response."""
    id: str
    type: str
    severity: str
    title: str
    description: str
    entity_type: str
    entity_id: str
    detected_at: str
    recommended_action: Optional[str]
    status: str


class AuditResultsResponse(BaseModel):
    """Audit run results."""
    run_at: str
    duration_seconds: float
    total_violations: int
    by_severity: Dict[str, int]
    by_type: Dict[str, int]
    violations: List[AuditViolationResponse]
    alerts_generated: int


class FraudDetectionRequest(BaseModel):
    """Request to run fraud detection."""
    analysis_days: int = Field(30, ge=1, le=365)
    min_amount: float = Field(0, ge=0)
    include_benford: bool = Field(True)
    include_velocity: bool = Field(True)
    include_patterns: bool = Field(True)


class FraudAnomalyResponse(BaseModel):
    """Fraud anomaly response."""
    id: str
    indicator: str
    risk_score: float
    risk_level: str
    title: str
    description: str
    transaction_id: str
    amount: float
    detected_at: str
    investigation_required: bool


class FraudResultsResponse(BaseModel):
    """Fraud detection results."""
    run_at: str
    duration_seconds: float
    transactions_analyzed: int
    total_anomalies: int
    high_risk_count: int
    by_indicator: Dict[str, int]
    anomalies: List[FraudAnomalyResponse]
    investigations_created: int
    total_amount_flagged: float


class CustomerIntelligenceRequest(BaseModel):
    """Request for customer intelligence."""
    customer_id: str = Field(..., description="Customer identifier")
    customer_name: Optional[str] = Field(None, description="Customer display name")
    include_financials: bool = Field(True)
    include_communications: bool = Field(True)
    include_churn_prediction: bool = Field(True)


class ExecutiveDashboardRequest(BaseModel):
    """Request for executive dashboard."""
    period: str = Field("monthly", description="Dashboard period (daily, weekly, monthly)")
    include_insights: bool = Field(True)
    include_recommendations: bool = Field(True)


# Agent instances (singleton pattern)
_audit_agent: Optional[ContinuousAuditAgent] = None
_fraud_agent: Optional[FraudDetectionAgent] = None
_customer_agent: Optional[CustomerIntelligenceAgent] = None
_dashboard_agent: Optional[ExecutiveDashboardAgent] = None
_sales_agent: Optional[SalesPerformanceAgent] = None
_market_agent: Optional[MarketIntelligenceAgent] = None


def get_audit_agent() -> ContinuousAuditAgent:
    global _audit_agent
    if _audit_agent is None:
        _audit_agent = ContinuousAuditAgent(name="continuous_audit_agent")
    return _audit_agent


def get_fraud_agent() -> FraudDetectionAgent:
    global _fraud_agent
    if _fraud_agent is None:
        _fraud_agent = FraudDetectionAgent(name="fraud_detection_agent")
    return _fraud_agent


def get_customer_agent() -> CustomerIntelligenceAgent:
    global _customer_agent
    if _customer_agent is None:
        _customer_agent = CustomerIntelligenceAgent(name="customer_intelligence_agent")
    return _customer_agent


def get_dashboard_agent() -> ExecutiveDashboardAgent:
    global _dashboard_agent
    if _dashboard_agent is None:
        _dashboard_agent = ExecutiveDashboardAgent(name="executive_dashboard_agent")
    return _dashboard_agent


def get_sales_agent() -> SalesPerformanceAgent:
    global _sales_agent
    if _sales_agent is None:
        _sales_agent = SalesPerformanceAgent(name="sales_performance_agent")
    return _sales_agent


def get_market_agent() -> MarketIntelligenceAgent:
    global _market_agent
    if _market_agent is None:
        _market_agent = MarketIntelligenceAgent(name="market_intelligence_agent")
    return _market_agent


# Audit Endpoints
@router.post("/audit/run", response_model=AuditResultsResponse)
async def run_continuous_audit(
    request: AuditRunRequest,
    agent: ContinuousAuditAgent = Depends(get_audit_agent)
):
    """
    Run continuous audit checks.
    
    Performs:
    - Segregation of duties testing
    - Approval limit compliance
    - Transaction anomaly detection
    - Vendor master file monitoring
    - Duplicate payment detection
    - Policy compliance checking
    """
    try:
        state = {}
        result = await agent.execute(state)
        
        audit_results = result.get("audit_results", {})
        
        if "error" in audit_results:
            raise HTTPException(status_code=500, detail=audit_results["error"])
        
        return AuditResultsResponse(
            run_at=audit_results.get("run_at", datetime.utcnow().isoformat()),
            duration_seconds=audit_results.get("duration_seconds", 0),
            total_violations=audit_results.get("total_violations", 0),
            by_severity=audit_results.get("by_severity", {}),
            by_type=audit_results.get("by_type", {}),
            violations=[
                AuditViolationResponse(**v) for v in audit_results.get("violations", [])
            ],
            alerts_generated=audit_results.get("alerts_generated", 0),
        )
        
    except Exception as e:
        logger.error("audit_run_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/audit/violations")
async def get_audit_violations(
    severity: Optional[str] = Query(None, description="Filter by severity"),
    violation_type: Optional[str] = Query(None, description="Filter by type"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(100, ge=1, le=500),
    agent: ContinuousAuditAgent = Depends(get_audit_agent)
):
    """Get stored audit violations with optional filtering."""
    try:
        sev = Severity(severity) if severity else None
        vtype = ViolationType(violation_type) if violation_type else None
        
        violations = agent.get_violations(
            severity=sev,
            violation_type=vtype,
            status=status,
            limit=limit
        )
        
        return {
            "total": len(violations),
            "violations": [v.to_dict() for v in violations],
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("get_violations_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/audit/alerts")
async def get_audit_alerts(
    acknowledged: Optional[bool] = Query(None),
    agent: ContinuousAuditAgent = Depends(get_audit_agent)
):
    """Get audit alerts."""
    try:
        alerts = agent.get_alerts(acknowledged=acknowledged)
        
        return {
            "total": len(alerts),
            "alerts": [
                {
                    "id": a.id,
                    "violation_id": a.violation_id,
                    "severity": a.severity.value,
                    "title": a.title,
                    "message": a.message,
                    "created_at": a.created_at.isoformat(),
                    "acknowledged": a.acknowledged,
                }
                for a in alerts
            ],
        }
        
    except Exception as e:
        logger.error("get_alerts_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


# Fraud Detection Endpoints
@router.post("/fraud/analyze", response_model=FraudResultsResponse)
async def run_fraud_detection(
    request: FraudDetectionRequest,
    agent: FraudDetectionAgent = Depends(get_fraud_agent)
):
    """
    Run fraud detection analysis.
    
    Uses:
    - Benford's Law analysis
    - Statistical outlier detection
    - Transaction splitting detection
    - Velocity monitoring
    - Pattern recognition
    """
    try:
        state = {
            "analysis_days": request.analysis_days,
        }
        
        result = await agent.execute(state)
        fraud_results = result.get("fraud_detection", {})
        
        if "error" in fraud_results:
            raise HTTPException(status_code=500, detail=fraud_results["error"])
        
        return FraudResultsResponse(
            run_at=fraud_results.get("run_at", datetime.utcnow().isoformat()),
            duration_seconds=fraud_results.get("duration_seconds", 0),
            transactions_analyzed=fraud_results.get("transactions_analyzed", 0),
            total_anomalies=fraud_results.get("total_anomalies", 0),
            high_risk_count=fraud_results.get("high_risk_count", 0),
            by_indicator=fraud_results.get("by_indicator", {}),
            anomalies=[
                FraudAnomalyResponse(**a) for a in fraud_results.get("anomalies", [])
            ],
            investigations_created=fraud_results.get("investigations_created", 0),
            total_amount_flagged=fraud_results.get("total_amount_flagged", 0),
        )
        
    except Exception as e:
        logger.error("fraud_detection_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/fraud/anomalies")
async def get_fraud_anomalies(
    min_score: float = Query(0.0, ge=0.0, le=1.0),
    indicator: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    agent: FraudDetectionAgent = Depends(get_fraud_agent)
):
    """Get stored fraud anomalies with filtering."""
    try:
        ind = FraudIndicator(indicator) if indicator else None
        
        anomalies = agent.get_anomalies(
            min_score=min_score,
            indicator=ind,
            limit=limit
        )
        
        return {
            "total": len(anomalies),
            "anomalies": [a.to_dict() for a in anomalies],
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("get_anomalies_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/fraud/investigations")
async def get_investigations(
    status: Optional[str] = Query(None),
    agent: FraudDetectionAgent = Depends(get_fraud_agent)
):
    """Get fraud investigation workflows."""
    try:
        investigations = agent.get_investigations(status=status)
        
        return {
            "total": len(investigations),
            "investigations": [
                {
                    "id": i.id,
                    "title": i.title,
                    "priority": i.priority,
                    "status": i.status,
                    "anomaly_ids": i.anomaly_ids,
                    "created_at": i.created_at.isoformat(),
                    "steps": i.steps,
                }
                for i in investigations
            ],
        }
        
    except Exception as e:
        logger.error("get_investigations_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


# Customer Intelligence Endpoints
@router.post("/customer-intelligence")
async def get_customer_intelligence(
    request: CustomerIntelligenceRequest,
    agent: CustomerIntelligenceAgent = Depends(get_customer_agent)
):
    """
    Get 360° customer intelligence.
    
    Includes:
    - Financial analysis (LTV, payment behavior)
    - Communication analysis
    - Sentiment analysis
    - Churn prediction
    - Personalized recommendations
    """
    try:
        state = {
            "customer_id": request.customer_id,
            "customer_name": request.customer_name,
        }
        
        result = await agent.execute(state)
        
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        
        return result.get("customer_intelligence", {})
        
    except Exception as e:
        logger.error("customer_intelligence_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/customer-intelligence/{customer_id}")
async def get_customer_intelligence_by_id(
    customer_id: str,
    agent: CustomerIntelligenceAgent = Depends(get_customer_agent)
):
    """Get customer intelligence by customer ID."""
    try:
        # Check cache first
        cached = agent.get_cached_intelligence(customer_id)
        if cached:
            return cached.to_dict()
        
        # Generate new intelligence
        state = {"customer_id": customer_id}
        result = await agent.execute(state)
        
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        
        return result.get("customer_intelligence", {})
        
    except Exception as e:
        logger.error("customer_intelligence_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/customer-intelligence/churn-risk/high")
async def get_high_churn_risk_customers(
    limit: int = Query(20, ge=1, le=100),
    agent: CustomerIntelligenceAgent = Depends(get_customer_agent)
):
    """Get customers with high churn risk."""
    # This would query cached intelligence or a dedicated service
    # For now, return placeholder
    return {
        "description": "Customers with high churn risk",
        "customers": [],
        "note": "Implement with actual customer data source"
    }


# Executive Dashboard Endpoints
@router.post("/executive-dashboard")
async def get_executive_dashboard(
    request: ExecutiveDashboardRequest,
    agent: ExecutiveDashboardAgent = Depends(get_dashboard_agent)
):
    """
    Generate executive dashboard.
    
    Includes:
    - Financial, sales, operations, customer, HR metrics
    - Cross-functional anomaly detection
    - Trend identification
    - AI-generated insights
    - Recommended actions
    - Suggested investigation questions
    """
    try:
        state = {
            "period": request.period,
        }
        
        result = await agent.execute(state)
        
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        
        return result.get("dashboard", {})
        
    except Exception as e:
        logger.error("dashboard_generation_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/executive-dashboard")
async def get_latest_dashboard(
    agent: ExecutiveDashboardAgent = Depends(get_dashboard_agent)
):
    """Get the latest generated executive dashboard."""
    dashboard = agent.get_last_dashboard()
    
    if dashboard:
        return dashboard.to_dict()
    else:
        # Generate a new one
        state = {"period": "monthly"}
        result = await agent.execute(state)
        return result.get("dashboard", {})


@router.get("/executive-dashboard/metrics/{category}")
async def get_metrics_by_category(
    category: str,
    agent: ExecutiveDashboardAgent = Depends(get_dashboard_agent)
):
    """Get metrics for a specific category."""
    valid_categories = ["financial", "sales", "operations", "customer", "hr"]
    
    if category not in valid_categories:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Must be one of: {valid_categories}"
        )
    
    dashboard = agent.get_last_dashboard()
    
    if not dashboard:
        state = {"period": "monthly"}
        await agent.execute(state)
        dashboard = agent.get_last_dashboard()
    
    if dashboard:
        metrics_map = {
            "financial": dashboard.financial_metrics,
            "sales": dashboard.sales_metrics,
            "operations": dashboard.operations_metrics,
            "customer": dashboard.customer_metrics,
            "hr": dashboard.hr_metrics,
        }
        
        metrics = metrics_map.get(category, [])
        return {
            "category": category,
            "metrics": [m.to_dict() for m in metrics],
        }
    
    return {"category": category, "metrics": []}


@router.get("/executive-dashboard/insights")
async def get_dashboard_insights(
    agent: ExecutiveDashboardAgent = Depends(get_dashboard_agent)
):
    """Get AI-generated insights from the dashboard."""
    dashboard = agent.get_last_dashboard()
    
    if dashboard:
        return {
            "insights": [
                {
                    "id": i.id,
                    "title": i.title,
                    "description": i.description,
                    "severity": i.severity.value,
                    "category": i.category,
                    "confidence": i.confidence,
                }
                for i in dashboard.insights
            ],
            "actions": [
                {
                    "title": a.title,
                    "description": a.description,
                    "priority": a.priority,
                    "expected_impact": a.expected_impact,
                }
                for a in dashboard.actions
            ],
            "questions": [
                {
                    "question": q.question,
                    "context": q.context,
                    "priority": q.priority,
                }
                for q in dashboard.questions
            ],
        }
    
    return {"insights": [], "actions": [], "questions": []}


# Sales Performance Endpoints
class SalesPerformanceRequest(BaseModel):
    """Request for sales performance analysis."""
    period: str = Field("monthly", description="Analysis period")
    include_coaching: bool = Field(True, description="Include coaching recommendations")
    include_forecast: bool = Field(True, description="Include sales forecast")


@router.post("/sales-performance")
async def analyze_sales_performance(
    request: SalesPerformanceRequest,
    agent: SalesPerformanceAgent = Depends(get_sales_agent)
):
    """
    Analyze sales team performance.
    
    Includes:
    - Pipeline analysis and forecasting
    - Rep performance tracking
    - Deal health monitoring
    - Win/loss analysis
    - Coaching recommendations
    """
    try:
        state = {
            "period": request.period,
        }
        
        result = await agent.execute(state)
        
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        
        return result.get("sales_performance", {})
        
    except Exception as e:
        logger.error("sales_performance_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sales-performance")
async def get_latest_sales_performance(
    agent: SalesPerformanceAgent = Depends(get_sales_agent)
):
    """Get the latest sales performance report."""
    report = agent.get_last_report()
    
    if report:
        return report.to_dict()
    else:
        # Generate a new one
        state = {"period": "monthly"}
        result = await agent.execute(state)
        return result.get("sales_performance", {})


@router.get("/sales-performance/pipeline")
async def get_sales_pipeline(
    agent: SalesPerformanceAgent = Depends(get_sales_agent)
):
    """Get pipeline analysis."""
    report = agent.get_last_report()
    
    if report:
        return {
            "total_value": report.pipeline.total_value,
            "weighted_value": report.pipeline.weighted_value,
            "deal_count": report.pipeline.deal_count,
            "avg_deal_size": report.pipeline.avg_deal_size,
            "by_stage": report.pipeline.by_stage,
            "healthy_deals": report.pipeline.healthy_deals,
            "at_risk_deals": report.pipeline.at_risk_deals,
            "stalled_deals": report.pipeline.stalled_deals,
            "coverage_ratio": report.pipeline.coverage_ratio,
            "expected_close_this_month": report.pipeline.expected_close_this_month,
        }
    
    return {"message": "No pipeline data available. Run sales performance analysis first."}


@router.get("/sales-performance/reps")
async def get_rep_performance(
    limit: int = Query(20, ge=1, le=100),
    agent: SalesPerformanceAgent = Depends(get_sales_agent)
):
    """Get representative performance rankings."""
    report = agent.get_last_report()
    
    if report:
        return {
            "team_quota": report.team_quota,
            "team_attainment": report.team_attainment,
            "team_closed_revenue": report.team_closed_revenue,
            "top_performers": report.top_performers,
            "needs_coaching": report.needs_coaching,
            "reps": [r.to_dict() for r in report.reps[:limit]],
        }
    
    return {"message": "No rep data available. Run sales performance analysis first."}


@router.get("/sales-performance/at-risk-deals")
async def get_at_risk_deals(
    agent: SalesPerformanceAgent = Depends(get_sales_agent)
):
    """Get deals at risk."""
    report = agent.get_last_report()
    
    if report:
        return {
            "total": len(report.at_risk_deals),
            "deals": [d.to_dict() for d in report.at_risk_deals],
        }
    
    return {"total": 0, "deals": []}


@router.get("/sales-performance/coaching")
async def get_coaching_recommendations(
    agent: SalesPerformanceAgent = Depends(get_sales_agent)
):
    """Get coaching recommendations for sales reps."""
    report = agent.get_last_report()
    
    if report:
        return {
            "recommendations": [
                {
                    "rep_id": r.rep_id,
                    "rep_name": r.rep_name,
                    "priority": r.priority,
                    "focus_area": r.focus_area,
                    "recommendation": r.recommendation,
                    "expected_impact": r.expected_impact,
                    "action_items": r.action_items,
                }
                for r in report.coaching_recommendations
            ],
        }
    
    return {"recommendations": []}


# Market Intelligence Endpoints
class MarketIntelligenceRequest(BaseModel):
    """Request for market intelligence."""
    industry: str = Field("Financial Technology", description="Industry to analyze")
    include_competitors: bool = Field(True)
    include_trends: bool = Field(True)
    include_news: bool = Field(True)


@router.post("/market-intelligence")
async def analyze_market_intelligence(
    request: MarketIntelligenceRequest,
    agent: MarketIntelligenceAgent = Depends(get_market_agent)
):
    """
    Generate market intelligence report.
    
    Includes:
    - Competitor tracking and analysis
    - Market trend identification
    - Industry news monitoring
    - Opportunity identification
    - Strategic recommendations
    """
    try:
        state = {
            "industry": request.industry,
        }
        
        result = await agent.execute(state)
        
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        
        return result.get("market_intelligence", {})
        
    except Exception as e:
        logger.error("market_intelligence_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/market-intelligence")
async def get_latest_market_intelligence(
    agent: MarketIntelligenceAgent = Depends(get_market_agent)
):
    """Get the latest market intelligence report."""
    report = agent.get_last_report()
    
    if report:
        return report.to_dict()
    else:
        # Generate a new one
        state = {"industry": "Financial Technology"}
        result = await agent.execute(state)
        return result.get("market_intelligence", {})


@router.get("/market-intelligence/competitors")
async def get_competitors(
    agent: MarketIntelligenceAgent = Depends(get_market_agent)
):
    """Get competitor analysis."""
    report = agent.get_last_report()
    
    if report:
        return {
            "our_position": report.competitive_position,
            "our_market_share": report.market_share,
            "competitors": [c.to_dict() for c in report.competitors],
        }
    
    return {"our_position": "unknown", "our_market_share": 0, "competitors": []}


@router.get("/market-intelligence/competitors/{competitor_id}")
async def get_competitor_details(
    competitor_id: str,
    agent: MarketIntelligenceAgent = Depends(get_market_agent)
):
    """Get detailed competitor information."""
    competitor = agent.get_competitor(competitor_id)
    
    if competitor:
        return competitor.to_dict()
    
    raise HTTPException(status_code=404, detail=f"Competitor {competitor_id} not found")


@router.get("/market-intelligence/trends")
async def get_market_trends(
    agent: MarketIntelligenceAgent = Depends(get_market_agent)
):
    """Get market trends."""
    report = agent.get_last_report()
    
    if report:
        return {
            "market_size": report.market_size,
            "growth_rate": report.market_growth_rate,
            "sentiment": report.market_sentiment.value,
            "trends": [t.to_dict() for t in report.trends],
        }
    
    return {"trends": []}


@router.get("/market-intelligence/opportunities")
async def get_market_opportunities(
    agent: MarketIntelligenceAgent = Depends(get_market_agent)
):
    """Get market opportunities."""
    report = agent.get_last_report()
    
    if report:
        return {
            "opportunities": [o.to_dict() for o in report.opportunities],
        }
    
    return {"opportunities": []}


@router.get("/market-intelligence/recommendations")
async def get_strategic_recommendations(
    agent: MarketIntelligenceAgent = Depends(get_market_agent)
):
    """Get strategic recommendations."""
    report = agent.get_last_report()
    
    if report:
        return {
            "key_insights": report.key_insights,
            "executive_summary": report.executive_summary,
            "recommendations": [r.to_dict() for r in report.recommendations],
        }
    
    return {"key_insights": [], "executive_summary": "", "recommendations": []}


@router.get("/market-intelligence/news")
async def get_industry_news(
    limit: int = Query(10, ge=1, le=50),
    agent: MarketIntelligenceAgent = Depends(get_market_agent)
):
    """Get recent industry news."""
    report = agent.get_last_report()
    
    if report:
        return {
            "news": [n.to_dict() for n in report.recent_news[:limit]],
        }
    
    return {"news": []}
