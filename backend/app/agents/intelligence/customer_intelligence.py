"""
Customer Intelligence Agent
360° customer view with churn prediction and sentiment analysis.
"""
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import structlog

from app.agents.base import BaseAgent

logger = structlog.get_logger()


class HealthStatus(str, Enum):
    """Customer health status."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    AT_RISK = "at_risk"
    CRITICAL = "critical"


class SentimentCategory(str, Enum):
    """Sentiment categories."""
    VERY_POSITIVE = "very_positive"
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    VERY_NEGATIVE = "very_negative"


class ChurnRisk(str, Enum):
    """Churn risk levels."""
    VERY_LOW = "very_low"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    VERY_HIGH = "very_high"


@dataclass
class CustomerFinancialData:
    """Financial data for a customer."""
    customer_id: str
    lifetime_value: float = 0.0
    total_revenue: float = 0.0
    outstanding_balance: float = 0.0
    average_payment_days: float = 0.0
    invoices_count: int = 0
    paid_on_time_rate: float = 0.0
    last_purchase_date: Optional[datetime] = None
    purchase_frequency_days: float = 0.0
    average_order_value: float = 0.0
    credit_limit: float = 0.0
    credit_utilization: float = 0.0


@dataclass
class CustomerCommunicationData:
    """Communication history for a customer."""
    customer_id: str
    total_emails: int = 0
    total_calls: int = 0
    total_meetings: int = 0
    support_tickets_open: int = 0
    support_tickets_closed: int = 0
    average_response_time_hours: float = 0.0
    last_contact_date: Optional[datetime] = None
    nps_score: Optional[float] = None
    satisfaction_score: Optional[float] = None
    recent_communications: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class SentimentAnalysis:
    """Sentiment analysis results."""
    overall_score: float = 0.0  # -1 to 1
    category: SentimentCategory = SentimentCategory.NEUTRAL
    trend: str = "stable"  # improving, stable, declining
    positive_keywords: List[str] = field(default_factory=list)
    negative_keywords: List[str] = field(default_factory=list)
    topic_sentiments: Dict[str, float] = field(default_factory=dict)
    confidence: float = 0.0


@dataclass
class ChurnPrediction:
    """Churn prediction result."""
    probability: float = 0.0  # 0 to 1
    risk_level: ChurnRisk = ChurnRisk.LOW
    risk_factors: List[Dict[str, Any]] = field(default_factory=list)
    protective_factors: List[Dict[str, Any]] = field(default_factory=list)
    days_to_churn_estimate: Optional[int] = None
    confidence: float = 0.0
    model_version: str = "v1"


@dataclass
class CustomerRecommendation:
    """Recommendation for customer engagement."""
    id: str
    priority: str  # high, medium, low
    category: str  # retention, upsell, support, engagement
    title: str
    description: str
    expected_impact: str
    action_items: List[str] = field(default_factory=list)


@dataclass
class CustomerIntelligence:
    """Complete customer intelligence profile."""
    customer_id: str
    customer_name: str
    health_score: float  # 0 to 100
    health_status: HealthStatus
    
    # Components
    financials: CustomerFinancialData
    communications: CustomerCommunicationData
    sentiment: SentimentAnalysis
    churn_prediction: ChurnPrediction
    
    # Insights
    recommendations: List[CustomerRecommendation] = field(default_factory=list)
    key_insights: List[str] = field(default_factory=list)
    engagement_score: float = 0.0
    
    # Metadata
    generated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "customer_id": self.customer_id,
            "customer_name": self.customer_name,
            "health_score": self.health_score,
            "health_status": self.health_status.value,
            "financials": {
                "lifetime_value": self.financials.lifetime_value,
                "total_revenue": self.financials.total_revenue,
                "outstanding_balance": self.financials.outstanding_balance,
                "paid_on_time_rate": self.financials.paid_on_time_rate,
                "average_order_value": self.financials.average_order_value,
            },
            "communications": {
                "total_interactions": (
                    self.communications.total_emails + 
                    self.communications.total_calls +
                    self.communications.total_meetings
                ),
                "support_tickets_open": self.communications.support_tickets_open,
                "nps_score": self.communications.nps_score,
            },
            "sentiment": {
                "score": self.sentiment.overall_score,
                "category": self.sentiment.category.value,
                "trend": self.sentiment.trend,
            },
            "churn_prediction": {
                "probability": self.churn_prediction.probability,
                "risk_level": self.churn_prediction.risk_level.value,
                "risk_factors": self.churn_prediction.risk_factors,
                "days_to_churn": self.churn_prediction.days_to_churn_estimate,
            },
            "recommendations": [
                {
                    "priority": r.priority,
                    "category": r.category,
                    "title": r.title,
                    "description": r.description,
                }
                for r in self.recommendations
            ],
            "key_insights": self.key_insights,
            "engagement_score": self.engagement_score,
            "generated_at": self.generated_at.isoformat(),
        }


class CustomerIntelligenceAgent(BaseAgent):
    """
    Customer Intelligence Agent for 360° customer view.
    
    Capabilities:
    - Financial analysis (LTV, payment behavior)
    - Communication analysis
    - Sentiment analysis
    - Churn prediction
    - Engagement scoring
    - Personalized recommendations
    """
    
    agent_name = "CustomerIntelligenceAgent"
    
    # Weights for health score calculation
    HEALTH_WEIGHTS = {
        "financial": 0.35,
        "communication": 0.20,
        "sentiment": 0.25,
        "churn": 0.20,
    }
    
    # Churn risk thresholds
    CHURN_THRESHOLDS = {
        ChurnRisk.VERY_LOW: 0.1,
        ChurnRisk.LOW: 0.25,
        ChurnRisk.MODERATE: 0.5,
        ChurnRisk.HIGH: 0.75,
        ChurnRisk.VERY_HIGH: 1.0,
    }
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._customer_cache: Dict[str, CustomerIntelligence] = {}
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Build customer intelligence profile."""
        customer_id = state.get("customer_id")
        customer_name = state.get("customer_name", customer_id)
        
        if not customer_id:
            state["error"] = "customer_id is required"
            return state
        
        self.logger.info("building_customer_intelligence", customer_id=customer_id)
        
        try:
            # Gather data in parallel
            tasks = [
                self.get_customer_financials(customer_id, state),
                self.get_customer_communications(customer_id, state),
                self.get_support_history(customer_id, state),
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            financials = results[0] if not isinstance(results[0], Exception) else CustomerFinancialData(customer_id=customer_id)
            communications = results[1] if not isinstance(results[1], Exception) else CustomerCommunicationData(customer_id=customer_id)
            support = results[2] if not isinstance(results[2], Exception) else {}
            
            # Analyze sentiment
            sentiment = await self.analyze_sentiment_trend(communications, support)
            
            # Predict churn
            churn_prediction = await self.predict_churn(
                financials=financials,
                communications=communications,
                sentiment=sentiment
            )
            
            # Calculate health score
            health_score = self.calculate_health_score(
                financials, communications, sentiment, churn_prediction
            )
            health_status = self._score_to_status(health_score)
            
            # Calculate engagement score
            engagement_score = self._calculate_engagement(communications, sentiment)
            
            # Generate insights
            key_insights = self._generate_insights(
                financials, communications, sentiment, churn_prediction
            )
            
            # Generate recommendations
            recommendations = await self.generate_recommendations(
                churn_risk=churn_prediction,
                customer_data={
                    "financials": financials,
                    "communications": communications,
                    "sentiment": sentiment,
                }
            )
            
            # Build intelligence profile
            intelligence = CustomerIntelligence(
                customer_id=customer_id,
                customer_name=customer_name,
                health_score=health_score,
                health_status=health_status,
                financials=financials,
                communications=communications,
                sentiment=sentiment,
                churn_prediction=churn_prediction,
                recommendations=recommendations,
                key_insights=key_insights,
                engagement_score=engagement_score,
            )
            
            # Cache result
            self._customer_cache[customer_id] = intelligence
            
            state["customer_intelligence"] = intelligence.to_dict()
            
            self.logger.info(
                "customer_intelligence_built",
                customer_id=customer_id,
                health_score=health_score,
                churn_risk=churn_prediction.risk_level.value
            )
            
        except Exception as e:
            self.logger.error("customer_intelligence_failed", error=str(e))
            state["error"] = str(e)
        
        return state
    
    async def get_customer_financials(
        self,
        customer_id: str,
        state: Dict[str, Any]
    ) -> CustomerFinancialData:
        """Get customer financial data."""
        # Use state data if provided
        if "financials" in state:
            data = state["financials"]
            return CustomerFinancialData(
                customer_id=customer_id,
                lifetime_value=data.get("lifetime_value", 0),
                total_revenue=data.get("total_revenue", 0),
                outstanding_balance=data.get("outstanding_balance", 0),
                average_payment_days=data.get("average_payment_days", 30),
                invoices_count=data.get("invoices_count", 0),
                paid_on_time_rate=data.get("paid_on_time_rate", 0.8),
                average_order_value=data.get("average_order_value", 0),
            )
        
        # Mock data - replace with actual data access
        return CustomerFinancialData(
            customer_id=customer_id,
            lifetime_value=50000,
            total_revenue=45000,
            outstanding_balance=2000,
            average_payment_days=28,
            invoices_count=24,
            paid_on_time_rate=0.85,
            average_order_value=1875,
        )
    
    async def get_customer_communications(
        self,
        customer_id: str,
        state: Dict[str, Any]
    ) -> CustomerCommunicationData:
        """Get customer communication history."""
        if "communications" in state:
            data = state["communications"]
            return CustomerCommunicationData(
                customer_id=customer_id,
                total_emails=data.get("total_emails", 0),
                total_calls=data.get("total_calls", 0),
                total_meetings=data.get("total_meetings", 0),
                nps_score=data.get("nps_score"),
                recent_communications=data.get("recent", []),
            )
        
        # Mock data
        return CustomerCommunicationData(
            customer_id=customer_id,
            total_emails=45,
            total_calls=12,
            total_meetings=3,
            nps_score=7.5,
        )
    
    async def get_support_history(
        self,
        customer_id: str,
        state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get customer support history."""
        if "support" in state:
            return state["support"]
        
        # Mock data
        return {
            "tickets_open": 1,
            "tickets_closed": 8,
            "avg_resolution_time_hours": 24,
            "satisfaction_score": 4.2,
        }
    
    async def analyze_sentiment_trend(
        self,
        communications: CustomerCommunicationData,
        support: Dict[str, Any]
    ) -> SentimentAnalysis:
        """Analyze sentiment from communications."""
        # Simplified sentiment analysis
        # In production, use actual NLP/LLM for sentiment analysis
        
        sentiment = SentimentAnalysis()
        
        # Base sentiment on NPS if available
        if communications.nps_score is not None:
            # NPS: 0-6 detractors, 7-8 passive, 9-10 promoters
            if communications.nps_score >= 9:
                sentiment.overall_score = 0.8
                sentiment.category = SentimentCategory.VERY_POSITIVE
            elif communications.nps_score >= 7:
                sentiment.overall_score = 0.3
                sentiment.category = SentimentCategory.POSITIVE
            elif communications.nps_score >= 5:
                sentiment.overall_score = 0.0
                sentiment.category = SentimentCategory.NEUTRAL
            elif communications.nps_score >= 3:
                sentiment.overall_score = -0.4
                sentiment.category = SentimentCategory.NEGATIVE
            else:
                sentiment.overall_score = -0.8
                sentiment.category = SentimentCategory.VERY_NEGATIVE
        
        # Adjust based on support tickets
        open_tickets = support.get("tickets_open", 0)
        if open_tickets > 2:
            sentiment.overall_score -= 0.2
        
        satisfaction = support.get("satisfaction_score", 0)
        if satisfaction:
            if satisfaction >= 4.5:
                sentiment.overall_score += 0.1
            elif satisfaction < 3:
                sentiment.overall_score -= 0.2
        
        # Clamp score
        sentiment.overall_score = max(-1, min(1, sentiment.overall_score))
        
        # Determine trend (would need historical data)
        sentiment.trend = "stable"
        sentiment.confidence = 0.7
        
        return sentiment
    
    async def predict_churn(
        self,
        financials: CustomerFinancialData,
        communications: CustomerCommunicationData,
        sentiment: SentimentAnalysis
    ) -> ChurnPrediction:
        """Predict customer churn probability."""
        prediction = ChurnPrediction()
        risk_factors = []
        protective_factors = []
        probability = 0.0
        
        # Financial factors
        if financials.paid_on_time_rate < 0.6:
            risk_factors.append({
                "factor": "poor_payment_history",
                "description": f"Only {financials.paid_on_time_rate*100:.0f}% of invoices paid on time",
                "impact": 0.15,
            })
            probability += 0.15
        elif financials.paid_on_time_rate > 0.9:
            protective_factors.append({
                "factor": "excellent_payment_history",
                "description": "Consistently pays on time",
                "impact": -0.1,
            })
            probability -= 0.1
        
        if financials.outstanding_balance > financials.average_order_value * 3:
            risk_factors.append({
                "factor": "high_outstanding_balance",
                "description": f"Outstanding balance of ${financials.outstanding_balance:,.2f}",
                "impact": 0.1,
            })
            probability += 0.1
        
        # Communication factors
        total_interactions = (
            communications.total_emails + 
            communications.total_calls + 
            communications.total_meetings
        )
        
        if total_interactions < 5:
            risk_factors.append({
                "factor": "low_engagement",
                "description": "Very few interactions with company",
                "impact": 0.2,
            })
            probability += 0.2
        elif total_interactions > 20:
            protective_factors.append({
                "factor": "high_engagement",
                "description": "Actively engaged with company",
                "impact": -0.1,
            })
            probability -= 0.1
        
        if communications.support_tickets_open > 2:
            risk_factors.append({
                "factor": "unresolved_issues",
                "description": f"{communications.support_tickets_open} open support tickets",
                "impact": 0.15,
            })
            probability += 0.15
        
        # Sentiment factors
        if sentiment.overall_score < -0.3:
            risk_factors.append({
                "factor": "negative_sentiment",
                "description": f"Negative sentiment detected ({sentiment.category.value})",
                "impact": 0.25,
            })
            probability += 0.25
        elif sentiment.overall_score > 0.5:
            protective_factors.append({
                "factor": "positive_sentiment",
                "description": "Customer expresses positive sentiment",
                "impact": -0.15,
            })
            probability -= 0.15
        
        if sentiment.trend == "declining":
            risk_factors.append({
                "factor": "declining_sentiment",
                "description": "Sentiment has been declining recently",
                "impact": 0.1,
            })
            probability += 0.1
        
        # Clamp probability
        probability = max(0, min(1, probability))
        
        # Determine risk level
        for level, threshold in self.CHURN_THRESHOLDS.items():
            if probability <= threshold:
                prediction.risk_level = level
                break
        
        prediction.probability = probability
        prediction.risk_factors = risk_factors
        prediction.protective_factors = protective_factors
        prediction.confidence = 0.75
        
        # Estimate days to churn
        if probability > 0.5:
            prediction.days_to_churn_estimate = int((1 - probability) * 180)
        
        return prediction
    
    def calculate_health_score(
        self,
        financials: CustomerFinancialData,
        communications: CustomerCommunicationData,
        sentiment: SentimentAnalysis,
        churn: ChurnPrediction
    ) -> float:
        """Calculate overall customer health score (0-100)."""
        
        # Financial score (0-100)
        financial_score = 50
        financial_score += min(financials.paid_on_time_rate * 30, 30)
        if financials.lifetime_value > 100000:
            financial_score += 10
        elif financials.lifetime_value > 50000:
            financial_score += 5
        if financials.outstanding_balance == 0:
            financial_score += 10
        financial_score = min(100, financial_score)
        
        # Communication score (0-100)
        comm_score = 50
        total_interactions = (
            communications.total_emails + 
            communications.total_calls + 
            communications.total_meetings
        )
        if total_interactions > 20:
            comm_score += 25
        elif total_interactions > 10:
            comm_score += 15
        if communications.nps_score and communications.nps_score >= 8:
            comm_score += 25
        elif communications.nps_score and communications.nps_score >= 6:
            comm_score += 10
        comm_score = min(100, comm_score)
        
        # Sentiment score (0-100)
        sentiment_score = 50 + (sentiment.overall_score * 50)  # -1 to 1 -> 0 to 100
        
        # Churn score (inverse - higher is better)
        churn_score = (1 - churn.probability) * 100
        
        # Weighted average
        health_score = (
            financial_score * self.HEALTH_WEIGHTS["financial"] +
            comm_score * self.HEALTH_WEIGHTS["communication"] +
            sentiment_score * self.HEALTH_WEIGHTS["sentiment"] +
            churn_score * self.HEALTH_WEIGHTS["churn"]
        )
        
        return round(health_score, 1)
    
    def _score_to_status(self, score: float) -> HealthStatus:
        """Convert health score to status."""
        if score >= 85:
            return HealthStatus.EXCELLENT
        elif score >= 70:
            return HealthStatus.GOOD
        elif score >= 55:
            return HealthStatus.FAIR
        elif score >= 40:
            return HealthStatus.AT_RISK
        else:
            return HealthStatus.CRITICAL
    
    def _calculate_engagement(
        self,
        communications: CustomerCommunicationData,
        sentiment: SentimentAnalysis
    ) -> float:
        """Calculate engagement score (0-100)."""
        score = 0
        
        # Interaction volume
        total = (
            communications.total_emails +
            communications.total_calls +
            communications.total_meetings
        )
        score += min(total * 2, 40)
        
        # Recency
        if communications.last_contact_date:
            days_since = (datetime.utcnow() - communications.last_contact_date).days
            if days_since < 7:
                score += 30
            elif days_since < 30:
                score += 20
            elif days_since < 90:
                score += 10
        
        # Quality (sentiment)
        score += max(0, sentiment.overall_score * 30)
        
        return min(100, score)
    
    def _generate_insights(
        self,
        financials: CustomerFinancialData,
        communications: CustomerCommunicationData,
        sentiment: SentimentAnalysis,
        churn: ChurnPrediction
    ) -> List[str]:
        """Generate key insights about the customer."""
        insights = []
        
        # Financial insights
        if financials.lifetime_value > 100000:
            insights.append(f"💎 High-value customer with ${financials.lifetime_value:,.0f} lifetime value")
        
        if financials.paid_on_time_rate > 0.95:
            insights.append("✅ Excellent payment history - consistently pays on time")
        elif financials.paid_on_time_rate < 0.7:
            insights.append("⚠️ Payment history needs attention - frequent late payments")
        
        if financials.outstanding_balance > 0:
            insights.append(f"💰 Outstanding balance of ${financials.outstanding_balance:,.2f}")
        
        # Engagement insights
        total_interactions = (
            communications.total_emails +
            communications.total_calls +
            communications.total_meetings
        )
        if total_interactions > 30:
            insights.append("📈 Highly engaged customer with frequent interactions")
        elif total_interactions < 5:
            insights.append("📉 Low engagement - consider proactive outreach")
        
        # Sentiment insights
        if sentiment.trend == "declining":
            insights.append("📉 Sentiment is declining - action recommended")
        elif sentiment.trend == "improving":
            insights.append("📈 Sentiment is improving")
        
        if sentiment.overall_score < -0.3:
            insights.append("😟 Customer sentiment is negative")
        elif sentiment.overall_score > 0.5:
            insights.append("😊 Customer sentiment is very positive")
        
        # Churn insights
        if churn.risk_level in [ChurnRisk.HIGH, ChurnRisk.VERY_HIGH]:
            insights.append(f"🚨 High churn risk ({churn.probability*100:.0f}%) - immediate intervention needed")
        
        return insights
    
    async def generate_recommendations(
        self,
        churn_risk: ChurnPrediction,
        customer_data: Dict[str, Any]
    ) -> List[CustomerRecommendation]:
        """Generate personalized recommendations."""
        recommendations = []
        
        financials = customer_data.get("financials")
        communications = customer_data.get("communications")
        sentiment = customer_data.get("sentiment")
        
        # High churn risk recommendations
        if churn_risk.risk_level in [ChurnRisk.HIGH, ChurnRisk.VERY_HIGH]:
            recommendations.append(CustomerRecommendation(
                id="rec_churn_1",
                priority="high",
                category="retention",
                title="Schedule Urgent Check-in",
                description="Customer is at high risk of churning. Schedule an executive-level call to understand concerns.",
                expected_impact="Can reduce churn probability by 20-30%",
                action_items=[
                    "Review all open support tickets",
                    "Prepare talking points addressing their concerns",
                    "Schedule call within 48 hours",
                ],
            ))
        
        # Payment issues
        if financials and financials.outstanding_balance > 5000:
            recommendations.append(CustomerRecommendation(
                id="rec_payment_1",
                priority="medium",
                category="support",
                title="Address Outstanding Balance",
                description=f"Customer has ${financials.outstanding_balance:,.2f} outstanding. Offer payment plan or discuss issues.",
                expected_impact="Improve cash flow and relationship",
                action_items=[
                    "Review invoices for disputes",
                    "Offer flexible payment options",
                    "Document resolution",
                ],
            ))
        
        # Low engagement
        if communications:
            total = communications.total_emails + communications.total_calls + communications.total_meetings
            if total < 5:
                recommendations.append(CustomerRecommendation(
                    id="rec_engage_1",
                    priority="medium",
                    category="engagement",
                    title="Increase Engagement",
                    description="Customer has low interaction levels. Initiate proactive outreach.",
                    expected_impact="Improve relationship and reduce churn risk",
                    action_items=[
                        "Add to quarterly business review list",
                        "Share relevant industry insights",
                        "Invite to upcoming webinar or event",
                    ],
                ))
        
        # Positive sentiment - upsell opportunity
        if sentiment and sentiment.overall_score > 0.5:
            recommendations.append(CustomerRecommendation(
                id="rec_upsell_1",
                priority="medium",
                category="upsell",
                title="Upsell Opportunity",
                description="Customer has positive sentiment. Good candidate for expansion.",
                expected_impact="Increase revenue 15-25%",
                action_items=[
                    "Review products/services not yet adopted",
                    "Prepare tailored expansion proposal",
                    "Schedule discovery call",
                ],
            ))
        
        # Support issues
        if communications and communications.support_tickets_open > 2:
            recommendations.append(CustomerRecommendation(
                id="rec_support_1",
                priority="high",
                category="support",
                title="Resolve Open Support Issues",
                description=f"Customer has {communications.support_tickets_open} unresolved support tickets.",
                expected_impact="Improve satisfaction and reduce churn risk",
                action_items=[
                    "Escalate longest-open tickets",
                    "Assign senior support representative",
                    "Follow up with customer personally",
                ],
            ))
        
        # Sort by priority
        priority_order = {"high": 0, "medium": 1, "low": 2}
        recommendations.sort(key=lambda r: priority_order.get(r.priority, 99))
        
        return recommendations
    
    def get_cached_intelligence(
        self,
        customer_id: str
    ) -> Optional[CustomerIntelligence]:
        """Get cached customer intelligence."""
        return self._customer_cache.get(customer_id)
