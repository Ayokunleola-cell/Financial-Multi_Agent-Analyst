"""
Customer 360 Service
Provides unified customer view combining structured and unstructured data.
"""
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import structlog

from app.vector.search import SemanticSearchService, IndexType, get_search_service

logger = structlog.get_logger()


class CustomerHealthStatus(str, Enum):
    """Customer health indicators."""
    EXCELLENT = "excellent"
    GOOD = "good"
    AT_RISK = "at_risk"
    CRITICAL = "critical"


class SentimentTrend(str, Enum):
    """Sentiment trend direction."""
    IMPROVING = "improving"
    STABLE = "stable"
    DECLINING = "declining"


@dataclass
class CustomerFinancials:
    """Customer financial summary."""
    customer_id: str
    total_revenue: float = 0.0
    outstanding_balance: float = 0.0
    average_days_to_pay: float = 0.0
    lifetime_value: float = 0.0
    payment_history_score: float = 0.0
    invoices_count: int = 0
    overdue_invoices: int = 0
    last_payment_date: Optional[datetime] = None
    credit_limit: Optional[float] = None


@dataclass
class CustomerCommunication:
    """Customer communication summary."""
    customer_id: str
    total_emails: int = 0
    total_calls: int = 0
    total_meetings: int = 0
    last_contact_date: Optional[datetime] = None
    average_response_time_hours: float = 0.0
    sentiment_score: float = 0.0  # -1 to 1
    sentiment_trend: SentimentTrend = SentimentTrend.STABLE
    key_topics: List[str] = field(default_factory=list)
    recent_interactions: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class CustomerContracts:
    """Customer contract summary."""
    customer_id: str
    active_contracts: int = 0
    expiring_soon: int = 0  # Within 90 days
    total_contract_value: float = 0.0
    contract_types: List[str] = field(default_factory=list)
    renewal_dates: List[datetime] = field(default_factory=list)
    key_terms: List[str] = field(default_factory=list)


@dataclass
class ChurnPrediction:
    """Customer churn risk prediction."""
    customer_id: str
    risk_score: float = 0.0  # 0-100
    risk_level: str = "low"
    contributing_factors: List[Dict[str, Any]] = field(default_factory=list)
    recommended_actions: List[str] = field(default_factory=list)
    predicted_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Customer360View:
    """Complete customer 360 view."""
    customer_id: str
    customer_name: str
    health_status: CustomerHealthStatus
    health_score: float  # 0-100
    
    # Components
    financials: CustomerFinancials
    communications: CustomerCommunication
    contracts: CustomerContracts
    churn_prediction: ChurnPrediction
    
    # Insights
    insights: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    
    # Metadata
    generated_at: datetime = field(default_factory=datetime.utcnow)
    data_sources: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "customer_id": self.customer_id,
            "customer_name": self.customer_name,
            "health_status": self.health_status.value,
            "health_score": self.health_score,
            "financials": {
                "total_revenue": self.financials.total_revenue,
                "outstanding_balance": self.financials.outstanding_balance,
                "lifetime_value": self.financials.lifetime_value,
                "invoices_count": self.financials.invoices_count,
                "overdue_invoices": self.financials.overdue_invoices,
                "payment_history_score": self.financials.payment_history_score,
            },
            "communications": {
                "total_interactions": (
                    self.communications.total_emails +
                    self.communications.total_calls +
                    self.communications.total_meetings
                ),
                "sentiment_score": self.communications.sentiment_score,
                "sentiment_trend": self.communications.sentiment_trend.value,
                "key_topics": self.communications.key_topics,
                "last_contact": self.communications.last_contact_date.isoformat()
                if self.communications.last_contact_date else None,
            },
            "contracts": {
                "active_contracts": self.contracts.active_contracts,
                "expiring_soon": self.contracts.expiring_soon,
                "total_value": self.contracts.total_contract_value,
            },
            "churn_prediction": {
                "risk_score": self.churn_prediction.risk_score,
                "risk_level": self.churn_prediction.risk_level,
                "contributing_factors": self.churn_prediction.contributing_factors,
                "recommended_actions": self.churn_prediction.recommended_actions,
            },
            "insights": self.insights,
            "recommendations": self.recommendations,
            "generated_at": self.generated_at.isoformat(),
        }


class Customer360Service:
    """
    Customer 360 view service.
    
    Combines data from:
    - Structured data (CRM, invoices, payments)
    - Unstructured data (emails, documents, contracts)
    - Analytics (churn prediction, sentiment)
    """
    
    def __init__(
        self,
        search_service: Optional[SemanticSearchService] = None
    ):
        self.search_service = search_service or get_search_service()
        self.logger = logger.bind(service="customer_360")
    
    async def get_customer_360(
        self,
        customer_id: str,
        customer_name: Optional[str] = None,
        include_financials: bool = True,
        include_communications: bool = True,
        include_contracts: bool = True,
        include_churn: bool = True,
    ) -> Customer360View:
        """
        Build complete customer 360 view.
        
        Args:
            customer_id: Customer identifier
            customer_name: Customer name (for display)
            include_*: Flags to include/exclude components
            
        Returns:
            Complete Customer360View
        """
        self.logger.info("building_customer_360", customer_id=customer_id)
        
        # Gather data in parallel
        tasks = {}
        
        if include_financials:
            tasks["financials"] = self._get_customer_financials(customer_id)
        
        if include_communications:
            tasks["communications"] = self._get_customer_communications(customer_id)
        
        if include_contracts:
            tasks["contracts"] = self._get_customer_contracts(customer_id)
        
        # Execute in parallel
        results = {}
        if tasks:
            task_results = await asyncio.gather(
                *tasks.values(),
                return_exceptions=True
            )
            
            for key, result in zip(tasks.keys(), task_results):
                if isinstance(result, Exception):
                    self.logger.error(f"{key}_failed", error=str(result))
                    results[key] = None
                else:
                    results[key] = result
        
        # Build components
        financials = results.get("financials") or CustomerFinancials(customer_id=customer_id)
        communications = results.get("communications") or CustomerCommunication(customer_id=customer_id)
        contracts = results.get("contracts") or CustomerContracts(customer_id=customer_id)
        
        # Calculate churn prediction
        if include_churn:
            churn_prediction = await self._predict_churn(
                customer_id, financials, communications, contracts
            )
        else:
            churn_prediction = ChurnPrediction(customer_id=customer_id)
        
        # Calculate health score and status
        health_score = self._calculate_health_score(
            financials, communications, contracts, churn_prediction
        )
        health_status = self._determine_health_status(health_score)
        
        # Generate insights
        insights = self._generate_insights(
            financials, communications, contracts, churn_prediction
        )
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            health_status, financials, communications, contracts, churn_prediction
        )
        
        return Customer360View(
            customer_id=customer_id,
            customer_name=customer_name or customer_id,
            health_status=health_status,
            health_score=health_score,
            financials=financials,
            communications=communications,
            contracts=contracts,
            churn_prediction=churn_prediction,
            insights=insights,
            recommendations=recommendations,
            data_sources=["invoices", "communications", "contracts", "analytics"],
        )
    
    async def _get_customer_financials(
        self,
        customer_id: str
    ) -> CustomerFinancials:
        """Get customer financial data."""
        financials = CustomerFinancials(customer_id=customer_id)
        
        # Search for invoices related to customer
        results = await self.search_service.search(
            query=f"customer:{customer_id}",
            indexes=[IndexType.INVOICES],
            top_k=100
        )
        
        total_amount = 0.0
        outstanding = 0.0
        overdue = 0
        
        for result in results:
            meta = result.metadata
            amount = float(meta.get("amount", 0))
            total_amount += amount
            
            if meta.get("status") in ["pending", "overdue"]:
                outstanding += amount
            
            if meta.get("status") == "overdue":
                overdue += 1
        
        financials.total_revenue = total_amount
        financials.outstanding_balance = outstanding
        financials.invoices_count = len(results)
        financials.overdue_invoices = overdue
        financials.lifetime_value = total_amount * 1.2  # Simple LTV estimation
        
        # Payment history score (mock)
        if len(results) > 0:
            on_time_rate = 1 - (overdue / len(results))
            financials.payment_history_score = on_time_rate * 100
        
        return financials
    
    async def _get_customer_communications(
        self,
        customer_id: str
    ) -> CustomerCommunication:
        """Get customer communication data via semantic search."""
        comm = CustomerCommunication(customer_id=customer_id)
        
        # Search communications
        results = await self.search_service.search(
            query=f"customer:{customer_id} OR contact:{customer_id}",
            indexes=[IndexType.COMMUNICATIONS],
            top_k=50
        )
        
        sentiments = []
        topics = {}
        
        for result in results:
            meta = result.metadata
            
            # Count by type
            comm_type = meta.get("type", "email")
            if comm_type == "email":
                comm.total_emails += 1
            elif comm_type == "call":
                comm.total_calls += 1
            elif comm_type == "meeting":
                comm.total_meetings += 1
            
            # Collect sentiment
            if "sentiment" in meta:
                sentiments.append(float(meta["sentiment"]))
            
            # Collect topics
            for topic in meta.get("topics", []):
                topics[topic] = topics.get(topic, 0) + 1
            
            # Update last contact
            if "date" in meta:
                try:
                    date = datetime.fromisoformat(meta["date"])
                    if comm.last_contact_date is None or date > comm.last_contact_date:
                        comm.last_contact_date = date
                except:
                    pass
            
            # Store recent interactions
            if len(comm.recent_interactions) < 5:
                comm.recent_interactions.append({
                    "id": result.id,
                    "title": result.title,
                    "snippet": result.snippet[:100],
                    "type": comm_type,
                    "date": meta.get("date"),
                })
        
        # Calculate sentiment
        if sentiments:
            comm.sentiment_score = sum(sentiments) / len(sentiments)
            
            # Determine trend (would need historical data)
            if comm.sentiment_score > 0.2:
                comm.sentiment_trend = SentimentTrend.IMPROVING
            elif comm.sentiment_score < -0.2:
                comm.sentiment_trend = SentimentTrend.DECLINING
        
        # Get top topics
        sorted_topics = sorted(topics.items(), key=lambda x: x[1], reverse=True)
        comm.key_topics = [t[0] for t in sorted_topics[:5]]
        
        return comm
    
    async def _get_customer_contracts(
        self,
        customer_id: str
    ) -> CustomerContracts:
        """Get customer contract data."""
        contracts = CustomerContracts(customer_id=customer_id)
        
        # Search contracts
        results = await self.search_service.search(
            query=f"party:{customer_id} OR customer:{customer_id}",
            indexes=[IndexType.CONTRACTS],
            top_k=20
        )
        
        now = datetime.utcnow()
        ninety_days = now + timedelta(days=90)
        
        for result in results:
            meta = result.metadata
            
            if meta.get("status") == "active":
                contracts.active_contracts += 1
                
                # Check for expiring soon
                if "expiration_date" in meta:
                    try:
                        exp_date = datetime.fromisoformat(meta["expiration_date"])
                        if exp_date <= ninety_days:
                            contracts.expiring_soon += 1
                        contracts.renewal_dates.append(exp_date)
                    except:
                        pass
                
                # Contract value
                if "value" in meta:
                    contracts.total_contract_value += float(meta["value"])
                
                # Contract type
                if "contract_type" in meta:
                    contracts.contract_types.append(meta["contract_type"])
        
        # Extract key terms from contracts
        if results:
            contracts.key_terms = self._extract_key_terms(results)
        
        return contracts
    
    async def _predict_churn(
        self,
        customer_id: str,
        financials: CustomerFinancials,
        communications: CustomerCommunication,
        contracts: CustomerContracts
    ) -> ChurnPrediction:
        """Predict customer churn risk."""
        prediction = ChurnPrediction(customer_id=customer_id)
        risk_factors = []
        score = 0.0
        
        # Financial factors
        if financials.overdue_invoices > 0:
            factor_score = min(financials.overdue_invoices * 10, 30)
            score += factor_score
            risk_factors.append({
                "factor": "overdue_invoices",
                "impact": factor_score,
                "detail": f"{financials.overdue_invoices} overdue invoices"
            })
        
        if financials.payment_history_score < 70:
            factor_score = (70 - financials.payment_history_score) * 0.5
            score += factor_score
            risk_factors.append({
                "factor": "poor_payment_history",
                "impact": factor_score,
                "detail": f"Payment score: {financials.payment_history_score:.0f}%"
            })
        
        # Communication factors
        if communications.sentiment_score < -0.3:
            factor_score = abs(communications.sentiment_score) * 30
            score += factor_score
            risk_factors.append({
                "factor": "negative_sentiment",
                "impact": factor_score,
                "detail": f"Sentiment score: {communications.sentiment_score:.2f}"
            })
        
        if communications.last_contact_date:
            days_since_contact = (datetime.utcnow() - communications.last_contact_date).days
            if days_since_contact > 60:
                factor_score = min((days_since_contact - 60) * 0.5, 20)
                score += factor_score
                risk_factors.append({
                    "factor": "no_recent_contact",
                    "impact": factor_score,
                    "detail": f"Last contact: {days_since_contact} days ago"
                })
        
        # Contract factors
        if contracts.expiring_soon > 0:
            score += 10
            risk_factors.append({
                "factor": "contracts_expiring",
                "impact": 10,
                "detail": f"{contracts.expiring_soon} contracts expiring within 90 days"
            })
        
        # Cap score at 100
        prediction.risk_score = min(score, 100)
        
        # Determine risk level
        if prediction.risk_score < 25:
            prediction.risk_level = "low"
        elif prediction.risk_score < 50:
            prediction.risk_level = "medium"
        elif prediction.risk_score < 75:
            prediction.risk_level = "high"
        else:
            prediction.risk_level = "critical"
        
        prediction.contributing_factors = risk_factors
        
        # Generate recommended actions
        prediction.recommended_actions = self._get_churn_actions(
            prediction.risk_level, risk_factors
        )
        
        return prediction
    
    def _calculate_health_score(
        self,
        financials: CustomerFinancials,
        communications: CustomerCommunication,
        contracts: CustomerContracts,
        churn: ChurnPrediction
    ) -> float:
        """Calculate overall customer health score (0-100)."""
        score = 100.0
        
        # Financial health (40% weight)
        financial_score = financials.payment_history_score
        if financials.overdue_invoices > 0:
            financial_score -= financials.overdue_invoices * 5
        score = score * 0.6 + (financial_score * 0.4)
        
        # Communication health (30% weight)
        comm_score = 50 + (communications.sentiment_score * 50)  # -1 to 1 -> 0 to 100
        if communications.sentiment_trend == SentimentTrend.DECLINING:
            comm_score -= 10
        elif communications.sentiment_trend == SentimentTrend.IMPROVING:
            comm_score += 10
        score = score * 0.7 + (comm_score * 0.3)
        
        # Churn risk impact (inverse)
        churn_impact = 100 - churn.risk_score
        score = score * 0.7 + (churn_impact * 0.3)
        
        return max(0, min(100, score))
    
    def _determine_health_status(self, score: float) -> CustomerHealthStatus:
        """Determine health status from score."""
        if score >= 80:
            return CustomerHealthStatus.EXCELLENT
        elif score >= 60:
            return CustomerHealthStatus.GOOD
        elif score >= 40:
            return CustomerHealthStatus.AT_RISK
        else:
            return CustomerHealthStatus.CRITICAL
    
    def _generate_insights(
        self,
        financials: CustomerFinancials,
        communications: CustomerCommunication,
        contracts: CustomerContracts,
        churn: ChurnPrediction
    ) -> List[str]:
        """Generate customer insights."""
        insights = []
        
        # Financial insights
        if financials.lifetime_value > 100000:
            insights.append(f"High-value customer with ${financials.lifetime_value:,.0f} lifetime value")
        
        if financials.overdue_invoices > 0:
            insights.append(f"⚠️ {financials.overdue_invoices} invoice(s) currently overdue")
        
        # Communication insights
        if communications.sentiment_trend == SentimentTrend.DECLINING:
            insights.append("📉 Customer sentiment has been declining over recent interactions")
        elif communications.sentiment_trend == SentimentTrend.IMPROVING:
            insights.append("📈 Customer sentiment is improving")
        
        if communications.key_topics:
            insights.append(f"🔑 Key topics: {', '.join(communications.key_topics[:3])}")
        
        # Contract insights
        if contracts.expiring_soon > 0:
            insights.append(f"📅 {contracts.expiring_soon} contract(s) expiring within 90 days")
        
        # Churn insights
        if churn.risk_level in ["high", "critical"]:
            insights.append(f"🚨 High churn risk ({churn.risk_score:.0f}%)")
        
        return insights
    
    def _generate_recommendations(
        self,
        health_status: CustomerHealthStatus,
        financials: CustomerFinancials,
        communications: CustomerCommunication,
        contracts: CustomerContracts,
        churn: ChurnPrediction
    ) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []
        
        if health_status == CustomerHealthStatus.CRITICAL:
            recommendations.append("🔴 Schedule urgent executive review call")
        
        if financials.overdue_invoices > 0:
            recommendations.append("💰 Initiate collections process for overdue invoices")
        
        if communications.sentiment_score < 0:
            recommendations.append("📞 Schedule proactive check-in call to address concerns")
        
        if contracts.expiring_soon > 0:
            recommendations.append("📋 Begin contract renewal discussions")
        
        if churn.risk_level == "high":
            for action in churn.recommended_actions[:2]:
                recommendations.append(action)
        
        # Positive recommendations
        if health_status == CustomerHealthStatus.EXCELLENT:
            recommendations.append("🌟 Consider for case study or testimonial")
            recommendations.append("📈 Explore upsell/cross-sell opportunities")
        
        return recommendations[:5]  # Limit to top 5
    
    def _get_churn_actions(
        self,
        risk_level: str,
        factors: List[Dict]
    ) -> List[str]:
        """Get recommended actions based on churn factors."""
        actions = []
        
        for factor in factors:
            factor_name = factor["factor"]
            
            if factor_name == "overdue_invoices":
                actions.append("Review and resolve outstanding invoices")
            elif factor_name == "negative_sentiment":
                actions.append("Schedule feedback session to address concerns")
            elif factor_name == "no_recent_contact":
                actions.append("Reach out for quarterly business review")
            elif factor_name == "contracts_expiring":
                actions.append("Initiate early renewal discussions")
        
        if risk_level == "critical":
            actions.insert(0, "Escalate to account management leadership")
        
        return actions
    
    def _extract_key_terms(self, results) -> List[str]:
        """Extract key terms from contract search results."""
        # Simple extraction based on metadata
        terms = set()
        
        for result in results:
            meta = result.metadata
            if "key_terms" in meta:
                terms.update(meta["key_terms"])
        
        return list(terms)[:10]


# Singleton instance
_customer_360_service: Optional[Customer360Service] = None


def get_customer_360_service() -> Customer360Service:
    """Get or create Customer 360 service instance."""
    global _customer_360_service
    
    if _customer_360_service is None:
        _customer_360_service = Customer360Service()
    
    return _customer_360_service
