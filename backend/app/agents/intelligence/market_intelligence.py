"""
Market Intelligence Agent
Competitive analysis, market trends, and strategic insights.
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
    """Market trend direction."""
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"
    VOLATILE = "volatile"


class CompetitorThreatLevel(str, Enum):
    """Competitor threat level."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    EMERGING = "emerging"


class MarketSegment(str, Enum):
    """Market segments."""
    ENTERPRISE = "enterprise"
    MID_MARKET = "mid_market"
    SMB = "smb"
    STARTUP = "startup"


class SentimentType(str, Enum):
    """Market sentiment types."""
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    MIXED = "mixed"


@dataclass
class Competitor:
    """Competitor profile."""
    id: str
    name: str
    description: str
    threat_level: CompetitorThreatLevel
    market_share: float  # Percentage
    strengths: List[str] = field(default_factory=list)
    weaknesses: List[str] = field(default_factory=list)
    recent_moves: List[str] = field(default_factory=list)
    pricing_position: str = "similar"  # premium, similar, discount
    target_segments: List[MarketSegment] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "threat_level": self.threat_level.value,
            "market_share": self.market_share,
            "strengths": self.strengths,
            "weaknesses": self.weaknesses,
            "recent_moves": self.recent_moves,
            "pricing_position": self.pricing_position,
            "target_segments": [s.value for s in self.target_segments],
        }


@dataclass
class MarketTrend:
    """Market trend."""
    id: str
    name: str
    description: str
    direction: TrendDirection
    impact: str  # high, medium, low
    relevance: float  # 0 to 1
    timeframe: str  # short_term, medium_term, long_term
    opportunities: List[str] = field(default_factory=list)
    threats: List[str] = field(default_factory=list)
    supporting_data: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "direction": self.direction.value,
            "impact": self.impact,
            "relevance": self.relevance,
            "timeframe": self.timeframe,
            "opportunities": self.opportunities,
            "threats": self.threats,
        }


@dataclass
class IndustryNews:
    """Industry news item."""
    id: str
    title: str
    summary: str
    source: str
    published_at: datetime
    sentiment: SentimentType
    relevance_score: float
    companies_mentioned: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)
    url: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "summary": self.summary,
            "source": self.source,
            "published_at": self.published_at.isoformat(),
            "sentiment": self.sentiment.value,
            "relevance_score": self.relevance_score,
            "companies_mentioned": self.companies_mentioned,
            "topics": self.topics,
            "url": self.url,
        }


@dataclass
class MarketOpportunity:
    """Market opportunity."""
    id: str
    title: str
    description: str
    segment: MarketSegment
    potential_value: float
    probability: float
    timeframe: str
    requirements: List[str] = field(default_factory=list)
    risks: List[str] = field(default_factory=list)
    priority: str = "medium"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "segment": self.segment.value,
            "potential_value": self.potential_value,
            "probability": self.probability,
            "timeframe": self.timeframe,
            "requirements": self.requirements,
            "risks": self.risks,
            "priority": self.priority,
        }


@dataclass
class StrategicRecommendation:
    """Strategic recommendation."""
    id: str
    title: str
    description: str
    category: str  # competitive, growth, defensive, innovation
    priority: str  # high, medium, low
    expected_impact: str
    investment_required: str
    timeline: str
    action_items: List[str] = field(default_factory=list)
    risks: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "priority": self.priority,
            "expected_impact": self.expected_impact,
            "investment_required": self.investment_required,
            "timeline": self.timeline,
            "action_items": self.action_items,
            "risks": self.risks,
        }


@dataclass
class MarketIntelligenceReport:
    """Complete market intelligence report."""
    generated_at: datetime
    industry: str
    
    # Market overview
    market_size: float
    market_growth_rate: float
    market_sentiment: SentimentType
    
    # Competitors
    competitors: List[Competitor]
    competitive_position: str  # leader, challenger, follower, niche
    market_share: float
    
    # Trends
    trends: List[MarketTrend]
    
    # News
    recent_news: List[IndustryNews]
    
    # Opportunities and recommendations
    opportunities: List[MarketOpportunity]
    recommendations: List[StrategicRecommendation]
    
    # Summary
    key_insights: List[str]
    executive_summary: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "generated_at": self.generated_at.isoformat(),
            "industry": self.industry,
            "market": {
                "size": self.market_size,
                "growth_rate": self.market_growth_rate,
                "sentiment": self.market_sentiment.value,
            },
            "competitive_landscape": {
                "our_position": self.competitive_position,
                "our_market_share": self.market_share,
                "competitors": [c.to_dict() for c in self.competitors],
            },
            "trends": [t.to_dict() for t in self.trends],
            "news": [n.to_dict() for n in self.recent_news],
            "opportunities": [o.to_dict() for o in self.opportunities],
            "recommendations": [r.to_dict() for r in self.recommendations],
            "key_insights": self.key_insights,
            "executive_summary": self.executive_summary,
        }


class MarketIntelligenceAgent(BaseAgent):
    """
    Market Intelligence Agent for competitive and market analysis.
    
    Capabilities:
    - Competitor tracking and analysis
    - Market trend identification
    - Industry news monitoring
    - Opportunity identification
    - Strategic recommendations
    - Sentiment analysis
    """
    
    agent_name = "MarketIntelligenceAgent"
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._last_report: Optional[MarketIntelligenceReport] = None
        self._competitor_cache: Dict[str, Competitor] = {}
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate market intelligence report."""
        industry = state.get("industry", "Financial Technology")
        
        self.logger.info("analyzing_market_intelligence", industry=industry)
        
        try:
            # Gather intelligence in parallel
            tasks = [
                self.analyze_competitors(industry, state),
                self.identify_market_trends(industry, state),
                self.get_industry_news(industry, state),
                self.get_market_metrics(industry, state),
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            competitors = results[0] if not isinstance(results[0], Exception) else []
            trends = results[1] if not isinstance(results[1], Exception) else []
            news = results[2] if not isinstance(results[2], Exception) else []
            market_metrics = results[3] if not isinstance(results[3], Exception) else {}
            
            # Identify opportunities
            opportunities = await self.identify_opportunities(
                competitors=competitors,
                trends=trends,
                market_metrics=market_metrics
            )
            
            # Generate strategic recommendations
            recommendations = await self.generate_strategic_recommendations(
                competitors=competitors,
                trends=trends,
                opportunities=opportunities
            )
            
            # Generate insights
            key_insights = self._generate_key_insights(
                competitors, trends, news, market_metrics
            )
            
            # Generate executive summary
            executive_summary = self._generate_executive_summary(
                industry, competitors, trends, opportunities
            )
            
            # Determine competitive position
            our_share = state.get("our_market_share", 12.5)
            top_competitor_share = max([c.market_share for c in competitors], default=0)
            
            if our_share >= top_competitor_share:
                position = "leader"
            elif our_share >= top_competitor_share * 0.7:
                position = "challenger"
            elif our_share >= 5:
                position = "follower"
            else:
                position = "niche"
            
            # Determine market sentiment
            positive_news = sum(1 for n in news if n.sentiment == SentimentType.POSITIVE)
            negative_news = sum(1 for n in news if n.sentiment == SentimentType.NEGATIVE)
            
            if positive_news > negative_news * 2:
                market_sentiment = SentimentType.POSITIVE
            elif negative_news > positive_news * 2:
                market_sentiment = SentimentType.NEGATIVE
            elif abs(positive_news - negative_news) <= 2:
                market_sentiment = SentimentType.NEUTRAL
            else:
                market_sentiment = SentimentType.MIXED
            
            # Build report
            report = MarketIntelligenceReport(
                generated_at=datetime.utcnow(),
                industry=industry,
                market_size=market_metrics.get("size", 50000000000),
                market_growth_rate=market_metrics.get("growth_rate", 0.15),
                market_sentiment=market_sentiment,
                competitors=competitors,
                competitive_position=position,
                market_share=our_share,
                trends=trends,
                recent_news=news[:10],
                opportunities=opportunities,
                recommendations=recommendations,
                key_insights=key_insights,
                executive_summary=executive_summary,
            )
            
            self._last_report = report
            state["market_intelligence"] = report.to_dict()
            
            self.logger.info(
                "market_intelligence_generated",
                industry=industry,
                competitors=len(competitors),
                opportunities=len(opportunities)
            )
            
        except Exception as e:
            self.logger.error("market_intelligence_failed", error=str(e))
            state["error"] = str(e)
        
        return state
    
    async def analyze_competitors(
        self,
        industry: str,
        state: Dict[str, Any]
    ) -> List[Competitor]:
        """Analyze competitors."""
        competitors_data = state.get("competitors", [])
        
        if not competitors_data:
            # Mock competitors for demonstration
            competitors_data = [
                {
                    "id": "comp_1",
                    "name": "FinanceAI Pro",
                    "description": "Leading enterprise financial automation platform",
                    "market_share": 25.0,
                    "strengths": ["Brand recognition", "Enterprise features", "Global presence"],
                    "weaknesses": ["High pricing", "Slow innovation", "Complex implementation"],
                    "recent_moves": ["Acquired startup", "Launched AI features"],
                    "pricing_position": "premium",
                    "target_segments": ["enterprise", "mid_market"],
                },
                {
                    "id": "comp_2",
                    "name": "QuickFinance",
                    "description": "SMB-focused financial management tool",
                    "market_share": 18.0,
                    "strengths": ["Easy to use", "Low cost", "Quick setup"],
                    "weaknesses": ["Limited features", "Scale issues", "Basic reporting"],
                    "recent_moves": ["Price reduction", "New integrations"],
                    "pricing_position": "discount",
                    "target_segments": ["smb", "startup"],
                },
                {
                    "id": "comp_3",
                    "name": "AutoLedger",
                    "description": "AI-first accounting automation",
                    "market_share": 8.0,
                    "strengths": ["Advanced AI", "Innovation", "Developer-friendly"],
                    "weaknesses": ["New entrant", "Limited support", "Narrow focus"],
                    "recent_moves": ["Series C funding", "Partnership announcement"],
                    "pricing_position": "similar",
                    "target_segments": ["mid_market", "enterprise"],
                },
            ]
        
        competitors = []
        for data in competitors_data:
            # Determine threat level
            market_share = data.get("market_share", 0)
            if market_share > 20:
                threat = CompetitorThreatLevel.HIGH
            elif market_share > 10:
                threat = CompetitorThreatLevel.MEDIUM
            elif "funding" in str(data.get("recent_moves", [])).lower():
                threat = CompetitorThreatLevel.EMERGING
            else:
                threat = CompetitorThreatLevel.LOW
            
            segments = [MarketSegment(s) for s in data.get("target_segments", ["mid_market"])]
            
            competitor = Competitor(
                id=data["id"],
                name=data["name"],
                description=data.get("description", ""),
                threat_level=threat,
                market_share=market_share,
                strengths=data.get("strengths", []),
                weaknesses=data.get("weaknesses", []),
                recent_moves=data.get("recent_moves", []),
                pricing_position=data.get("pricing_position", "similar"),
                target_segments=segments,
            )
            competitors.append(competitor)
            self._competitor_cache[data["id"]] = competitor
        
        # Sort by threat level
        threat_order = {
            CompetitorThreatLevel.HIGH: 0,
            CompetitorThreatLevel.EMERGING: 1,
            CompetitorThreatLevel.MEDIUM: 2,
            CompetitorThreatLevel.LOW: 3,
        }
        competitors.sort(key=lambda c: threat_order.get(c.threat_level, 99))
        
        return competitors
    
    async def identify_market_trends(
        self,
        industry: str,
        state: Dict[str, Any]
    ) -> List[MarketTrend]:
        """Identify market trends."""
        trends_data = state.get("trends", [])
        
        if not trends_data:
            # Mock trends
            trends_data = [
                {
                    "id": "trend_1",
                    "name": "AI-First Financial Operations",
                    "description": "Shift from rule-based to AI-driven financial automation",
                    "direction": "bullish",
                    "impact": "high",
                    "relevance": 0.95,
                    "timeframe": "short_term",
                    "opportunities": ["First-mover advantage", "Premium pricing for AI features"],
                    "threats": ["Rapid commoditization", "Tech giants entering market"],
                },
                {
                    "id": "trend_2",
                    "name": "Real-Time Financial Visibility",
                    "description": "Demand for instant financial insights and dashboards",
                    "direction": "bullish",
                    "impact": "high",
                    "relevance": 0.85,
                    "timeframe": "short_term",
                    "opportunities": ["Dashboard upsell", "Analytics premium"],
                    "threats": ["Increasing customer expectations"],
                },
                {
                    "id": "trend_3",
                    "name": "Regulatory Compliance Automation",
                    "description": "Growing need for automated compliance and audit trails",
                    "direction": "bullish",
                    "impact": "medium",
                    "relevance": 0.80,
                    "timeframe": "medium_term",
                    "opportunities": ["Compliance module revenue", "Enterprise stickiness"],
                    "threats": ["Complex regulatory landscape"],
                },
                {
                    "id": "trend_4",
                    "name": "Consolidation Wave",
                    "description": "Market consolidation through M&A activity",
                    "direction": "neutral",
                    "impact": "high",
                    "relevance": 0.70,
                    "timeframe": "medium_term",
                    "opportunities": ["Acquisition target", "Acquire competitors"],
                    "threats": ["Larger players entering", "Price compression"],
                },
            ]
        
        trends = []
        for data in trends_data:
            trends.append(MarketTrend(
                id=data["id"],
                name=data["name"],
                description=data.get("description", ""),
                direction=TrendDirection(data.get("direction", "neutral")),
                impact=data.get("impact", "medium"),
                relevance=data.get("relevance", 0.5),
                timeframe=data.get("timeframe", "medium_term"),
                opportunities=data.get("opportunities", []),
                threats=data.get("threats", []),
            ))
        
        # Sort by relevance
        trends.sort(key=lambda t: t.relevance, reverse=True)
        
        return trends
    
    async def get_industry_news(
        self,
        industry: str,
        state: Dict[str, Any]
    ) -> List[IndustryNews]:
        """Get and analyze industry news."""
        news_data = state.get("news", [])
        
        if not news_data:
            # Mock news
            news_data = [
                {
                    "id": "news_1",
                    "title": "AI Financial Automation Market to Reach $50B by 2028",
                    "summary": "New research shows explosive growth in AI-powered financial automation.",
                    "source": "Financial Times",
                    "published_at": (datetime.utcnow() - timedelta(days=1)).isoformat(),
                    "sentiment": "positive",
                    "relevance_score": 0.95,
                    "companies_mentioned": ["Microsoft", "Salesforce"],
                    "topics": ["AI", "market growth", "fintech"],
                },
                {
                    "id": "news_2",
                    "title": "FinanceAI Pro Acquires Automation Startup for $500M",
                    "summary": "Leading player consolidates market position with strategic acquisition.",
                    "source": "TechCrunch",
                    "published_at": (datetime.utcnow() - timedelta(days=3)).isoformat(),
                    "sentiment": "neutral",
                    "relevance_score": 0.90,
                    "companies_mentioned": ["FinanceAI Pro"],
                    "topics": ["M&A", "competition"],
                },
                {
                    "id": "news_3",
                    "title": "New Regulations May Impact Financial Software Vendors",
                    "summary": "Upcoming compliance requirements could reshape the market.",
                    "source": "Bloomberg",
                    "published_at": (datetime.utcnow() - timedelta(days=5)).isoformat(),
                    "sentiment": "negative",
                    "relevance_score": 0.75,
                    "companies_mentioned": [],
                    "topics": ["regulation", "compliance"],
                },
            ]
        
        news_items = []
        for data in news_data:
            published = data.get("published_at")
            if isinstance(published, str):
                published = datetime.fromisoformat(published.replace("Z", "+00:00"))
            else:
                published = datetime.utcnow()
            
            news_items.append(IndustryNews(
                id=data["id"],
                title=data["title"],
                summary=data.get("summary", ""),
                source=data.get("source", "Unknown"),
                published_at=published,
                sentiment=SentimentType(data.get("sentiment", "neutral")),
                relevance_score=data.get("relevance_score", 0.5),
                companies_mentioned=data.get("companies_mentioned", []),
                topics=data.get("topics", []),
                url=data.get("url"),
            ))
        
        # Sort by recency and relevance
        news_items.sort(key=lambda n: (n.relevance_score, n.published_at), reverse=True)
        
        return news_items
    
    async def get_market_metrics(
        self,
        industry: str,
        state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get market metrics."""
        return state.get("market_metrics", {
            "size": 45000000000,  # $45B
            "growth_rate": 0.18,  # 18% YoY
            "segments": {
                "enterprise": {"size": 20000000000, "growth": 0.15},
                "mid_market": {"size": 15000000000, "growth": 0.22},
                "smb": {"size": 10000000000, "growth": 0.20},
            },
            "geographies": {
                "north_america": 0.45,
                "europe": 0.30,
                "asia_pacific": 0.20,
                "rest_of_world": 0.05,
            },
        })
    
    async def identify_opportunities(
        self,
        competitors: List[Competitor],
        trends: List[MarketTrend],
        market_metrics: Dict[str, Any]
    ) -> List[MarketOpportunity]:
        """Identify market opportunities."""
        opportunities = []
        
        # Gap analysis based on competitor weaknesses
        for competitor in competitors:
            if competitor.threat_level == CompetitorThreatLevel.HIGH:
                for weakness in competitor.weaknesses[:2]:
                    opportunities.append(MarketOpportunity(
                        id=f"opp_gap_{competitor.id}_{len(opportunities)}",
                        title=f"Address {competitor.name}'s weakness: {weakness}",
                        description=f"Capitalize on competitor's known weakness in {weakness.lower()}",
                        segment=competitor.target_segments[0] if competitor.target_segments else MarketSegment.MID_MARKET,
                        potential_value=competitor.market_share * 0.1 * market_metrics.get("size", 0) / 100,
                        probability=0.3,
                        timeframe="12 months",
                        requirements=["Product development", "Marketing campaign"],
                        risks=["Competitor response", "Execution challenges"],
                        priority="high" if competitor.market_share > 15 else "medium",
                    ))
        
        # Trend-based opportunities
        for trend in trends:
            if trend.relevance > 0.7 and trend.direction == TrendDirection.BULLISH:
                for opp in trend.opportunities[:1]:
                    opportunities.append(MarketOpportunity(
                        id=f"opp_trend_{trend.id}_{len(opportunities)}",
                        title=opp,
                        description=f"Capitalize on {trend.name} trend",
                        segment=MarketSegment.MID_MARKET,
                        potential_value=market_metrics.get("size", 0) * 0.01,
                        probability=0.5,
                        timeframe=trend.timeframe.replace("_", " "),
                        requirements=["R&D investment", "Go-to-market strategy"],
                        risks=trend.threats,
                        priority="high" if trend.impact == "high" else "medium",
                    ))
        
        # Segment-based opportunities
        segments = market_metrics.get("segments", {})
        for segment_name, segment_data in segments.items():
            if segment_data.get("growth", 0) > 0.2:
                opportunities.append(MarketOpportunity(
                    id=f"opp_segment_{segment_name}",
                    title=f"Expand in Fast-Growing {segment_name.replace('_', ' ').title()} Segment",
                    description=f"{segment_name.replace('_', ' ').title()} segment growing at {segment_data['growth']*100:.0f}% YoY",
                    segment=MarketSegment(segment_name) if segment_name in [s.value for s in MarketSegment] else MarketSegment.MID_MARKET,
                    potential_value=segment_data.get("size", 0) * 0.05,
                    probability=0.4,
                    timeframe="6-12 months",
                    requirements=["Segment-specific features", "Sales team training"],
                    risks=["Segment expertise gap", "Competition"],
                    priority="high",
                ))
        
        # Sort by potential value * probability
        opportunities.sort(key=lambda o: o.potential_value * o.probability, reverse=True)
        
        return opportunities[:10]
    
    async def generate_strategic_recommendations(
        self,
        competitors: List[Competitor],
        trends: List[MarketTrend],
        opportunities: List[MarketOpportunity]
    ) -> List[StrategicRecommendation]:
        """Generate strategic recommendations."""
        recommendations = []
        
        # Competitive recommendations
        high_threat = [c for c in competitors if c.threat_level == CompetitorThreatLevel.HIGH]
        if high_threat:
            recommendations.append(StrategicRecommendation(
                id="rec_competitive_1",
                title="Competitive Response Strategy",
                description=f"Develop targeted strategy to compete against {high_threat[0].name}",
                category="competitive",
                priority="high",
                expected_impact="Protect market share and win competitive deals",
                investment_required="Medium",
                timeline="3 months",
                action_items=[
                    "Create competitive battle cards",
                    "Train sales team on differentiation",
                    "Develop win-back campaign for lost deals",
                    "Monitor competitor pricing and positioning",
                ],
                risks=["Price war", "Feature parity race"],
            ))
        
        emerging_threat = [c for c in competitors if c.threat_level == CompetitorThreatLevel.EMERGING]
        if emerging_threat:
            recommendations.append(StrategicRecommendation(
                id="rec_defensive_1",
                title="Emerging Competitor Watch",
                description=f"Monitor and prepare for emerging threat from {emerging_threat[0].name}",
                category="defensive",
                priority="medium",
                expected_impact="Early warning and proactive defense",
                investment_required="Low",
                timeline="Ongoing",
                action_items=[
                    "Set up competitor monitoring alerts",
                    "Analyze their product roadmap",
                    "Identify overlap in target customers",
                ],
                risks=["Underestimating threat"],
            ))
        
        # Growth recommendations based on trends
        bullish_trends = [t for t in trends if t.direction == TrendDirection.BULLISH and t.relevance > 0.8]
        if bullish_trends:
            recommendations.append(StrategicRecommendation(
                id="rec_growth_1",
                title=f"Capitalize on {bullish_trends[0].name}",
                description=f"Invest in {bullish_trends[0].name.lower()} to capture market growth",
                category="growth",
                priority="high",
                expected_impact="Significant revenue growth opportunity",
                investment_required="High",
                timeline="6-12 months",
                action_items=[
                    "Prioritize product roadmap for this trend",
                    "Develop thought leadership content",
                    "Update sales messaging",
                    "Consider strategic partnerships",
                ],
                risks=bullish_trends[0].threats,
            ))
        
        # Innovation recommendation
        recommendations.append(StrategicRecommendation(
            id="rec_innovation_1",
            title="Innovation Investment",
            description="Maintain innovation velocity to stay ahead of competition",
            category="innovation",
            priority="medium",
            expected_impact="Sustainable competitive advantage",
            investment_required="Medium-High",
            timeline="Ongoing",
            action_items=[
                "Allocate 20% of R&D to exploratory projects",
                "Establish customer advisory board for feedback",
                "Monitor adjacent market developments",
                "Explore strategic technology partnerships",
            ],
            risks=["Distraction from core business", "Market timing"],
        ))
        
        # Sort by priority
        priority_order = {"high": 0, "medium": 1, "low": 2}
        recommendations.sort(key=lambda r: priority_order.get(r.priority, 99))
        
        return recommendations
    
    def _generate_key_insights(
        self,
        competitors: List[Competitor],
        trends: List[MarketTrend],
        news: List[IndustryNews],
        market_metrics: Dict[str, Any]
    ) -> List[str]:
        """Generate key insights."""
        insights = []
        
        # Market growth
        growth_rate = market_metrics.get("growth_rate", 0)
        if growth_rate > 0.15:
            insights.append(f"📈 Market growing at {growth_rate*100:.0f}% annually - strong tailwinds")
        elif growth_rate < 0.05:
            insights.append(f"⚠️ Slow market growth ({growth_rate*100:.0f}%) - focus on share gains")
        
        # Competitive landscape
        high_threat = len([c for c in competitors if c.threat_level == CompetitorThreatLevel.HIGH])
        if high_threat >= 2:
            insights.append(f"⚡ {high_threat} high-threat competitors - need differentiation strategy")
        
        emerging = len([c for c in competitors if c.threat_level == CompetitorThreatLevel.EMERGING])
        if emerging > 0:
            insights.append(f"🚀 {emerging} emerging competitor(s) to watch")
        
        # Trends
        bullish = len([t for t in trends if t.direction == TrendDirection.BULLISH])
        if bullish > len(trends) / 2:
            insights.append("✅ Majority of trends are bullish - favorable market conditions")
        
        # News sentiment
        positive = len([n for n in news if n.sentiment == SentimentType.POSITIVE])
        negative = len([n for n in news if n.sentiment == SentimentType.NEGATIVE])
        if positive > negative * 2:
            insights.append("📰 Positive industry news sentiment - market optimism")
        elif negative > positive:
            insights.append("📰 Negative news sentiment prevailing - monitor carefully")
        
        return insights
    
    def _generate_executive_summary(
        self,
        industry: str,
        competitors: List[Competitor],
        trends: List[MarketTrend],
        opportunities: List[MarketOpportunity]
    ) -> str:
        """Generate executive summary."""
        high_threat = len([c for c in competitors if c.threat_level == CompetitorThreatLevel.HIGH])
        top_trend = trends[0] if trends else None
        top_opportunity = opportunities[0] if opportunities else None
        
        summary_parts = [
            f"The {industry} market presents both opportunities and challenges.",
        ]
        
        if high_threat > 0:
            summary_parts.append(f"We face {high_threat} high-threat competitor(s) requiring active competitive strategies.")
        
        if top_trend:
            summary_parts.append(f"The key trend driving the market is {top_trend.name.lower()}, presenting significant opportunities for growth.")
        
        if top_opportunity:
            summary_parts.append(f"Our top opportunity is to {top_opportunity.title.lower()}, with potential value of ${top_opportunity.potential_value/1000000:.0f}M.")
        
        summary_parts.append("Recommended focus: maintain innovation velocity while executing targeted competitive strategies.")
        
        return " ".join(summary_parts)
    
    def get_last_report(self) -> Optional[MarketIntelligenceReport]:
        """Get last generated report."""
        return self._last_report
    
    def get_competitor(self, competitor_id: str) -> Optional[Competitor]:
        """Get competitor from cache."""
        return self._competitor_cache.get(competitor_id)
