"""
Intelligence Agents Package
Stage 5: Advanced Agents

This package contains:
- Customer Intelligence Agent - 360° customer view with churn prediction
- Sales Performance Agent - Pipeline analysis and rep tracking
- Market Intelligence Agent - Competitive analysis and market trends
"""
from app.agents.intelligence.customer_intelligence import (
    CustomerIntelligenceAgent,
    CustomerIntelligence,
    CustomerFinancialData,
    CustomerCommunicationData,
    SentimentAnalysis,
    ChurnPrediction,
    CustomerRecommendation,
    HealthStatus,
    ChurnRisk,
    SentimentCategory,
)

from app.agents.intelligence.sales_performance import (
    SalesPerformanceAgent,
    SalesPerformanceReport,
    SalesRep,
    Deal,
    PipelineAnalysis,
    SalesCoachingRecommendation,
    SalesPerformanceInsight,
    SalesStage,
    PerformanceTier,
    DealHealth,
)

from app.agents.intelligence.market_intelligence import (
    MarketIntelligenceAgent,
    MarketIntelligenceReport,
    Competitor,
    MarketTrend,
    IndustryNews,
    MarketOpportunity,
    StrategicRecommendation,
    TrendDirection,
    CompetitorThreatLevel,
    MarketSegment,
    SentimentType,
)

__all__ = [
    # Customer Intelligence
    "CustomerIntelligenceAgent",
    "CustomerIntelligence",
    "CustomerFinancialData",
    "CustomerCommunicationData",
    "SentimentAnalysis",
    "ChurnPrediction",
    "CustomerRecommendation",
    "HealthStatus",
    "ChurnRisk",
    "SentimentCategory",
    # Sales Performance
    "SalesPerformanceAgent",
    "SalesPerformanceReport",
    "SalesRep",
    "Deal",
    "PipelineAnalysis",
    "SalesCoachingRecommendation",
    "SalesPerformanceInsight",
    "SalesStage",
    "PerformanceTier",
    "DealHealth",
    # Market Intelligence
    "MarketIntelligenceAgent",
    "MarketIntelligenceReport",
    "Competitor",
    "MarketTrend",
    "IndustryNews",
    "MarketOpportunity",
    "StrategicRecommendation",
    "TrendDirection",
    "CompetitorThreatLevel",
    "MarketSegment",
    "SentimentType",
]
