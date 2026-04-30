"""
Pydantic Schemas for API Request/Response Validation
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field


# ============================================
# Authentication Schemas
# ============================================

class UserBase(BaseModel):
    """Base user schema."""
    email: EmailStr
    full_name: Optional[str] = None
    company: Optional[str] = None


class UserCreate(UserBase):
    """Schema for user registration."""
    password: str = Field(..., min_length=8)


class UserLogin(BaseModel):
    """Schema for user login."""
    email: EmailStr
    password: str


class UserResponse(UserBase):
    """Schema for user response."""
    id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class Token(BaseModel):
    """JWT token response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ============================================
# Query Schemas
# ============================================

class QueryRequest(BaseModel):
    """Schema for financial query request."""
    query: str = Field(..., min_length=1, max_length=2000, description="Natural language query")
    ticker: Optional[str] = Field(None, max_length=10, description="Stock ticker symbol")
    date_range: Optional[str] = Field("1y", description="Date range: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max")
    include_sentiment: bool = Field(True, description="Include news sentiment analysis")
    include_technical: bool = Field(True, description="Include technical indicators")


class QueryResponse(BaseModel):
    """Schema for query response."""
    id: int
    query_text: str
    ticker: Optional[str]
    status: str
    result: Optional[Dict[str, Any]]
    execution_time: Optional[float]
    created_at: datetime
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


# ============================================
# Market Data Schemas
# ============================================

class StockQuote(BaseModel):
    """Real-time stock quote."""
    ticker: str
    name: str
    price: float
    change: float
    change_percent: float
    volume: int
    market_cap: Optional[float]
    pe_ratio: Optional[float]
    dividend_yield: Optional[float]
    fifty_two_week_high: Optional[float]
    fifty_two_week_low: Optional[float]
    timestamp: datetime


class HistoricalData(BaseModel):
    """Historical price data."""
    ticker: str
    period: str
    data: List[Dict[str, Any]]  # date, open, high, low, close, volume


class FundamentalData(BaseModel):
    """Fundamental financial data."""
    ticker: str
    market_cap: Optional[float]
    pe_ratio: Optional[float]
    pb_ratio: Optional[float]
    ps_ratio: Optional[float]
    debt_to_equity: Optional[float]
    roe: Optional[float]
    roa: Optional[float]
    profit_margin: Optional[float]
    revenue: Optional[float]
    earnings: Optional[float]
    dividend_yield: Optional[float]


# ============================================
# Analysis Schemas
# ============================================

class TechnicalIndicators(BaseModel):
    """Technical analysis indicators."""
    ticker: str
    sma_20: Optional[float]
    sma_50: Optional[float]
    sma_200: Optional[float]
    ema_12: Optional[float]
    ema_26: Optional[float]
    rsi: Optional[float]
    macd: Optional[Dict[str, float]]
    bollinger_bands: Optional[Dict[str, float]]
    atr: Optional[float]
    signal: str  # buy, sell, hold


class FinancialAnalysis(BaseModel):
    """Comprehensive financial analysis result."""
    ticker: str
    summary: str
    recommendation: str  # strong_buy, buy, hold, sell, strong_sell
    target_price: Optional[float]
    risk_score: float  # 1-10
    fundamentals: Optional[FundamentalData]
    technicals: Optional[TechnicalIndicators]
    valuation: Optional[Dict[str, Any]]


# ============================================
# Sentiment Schemas
# ============================================

class NewsItem(BaseModel):
    """Single news article."""
    title: str
    description: Optional[str]
    url: str
    source: str
    published_at: datetime
    sentiment_score: float  # -1 to 1
    sentiment_label: str  # positive, negative, neutral


class SentimentAnalysis(BaseModel):
    """Sentiment analysis result."""
    ticker: str
    overall_sentiment: float  # -1 to 1
    sentiment_label: str
    news_count: int
    articles: List[NewsItem]
    trending_topics: List[str]
    social_buzz: Optional[Dict[str, Any]]


# ============================================
# Report Schemas
# ============================================

class ReportRequest(BaseModel):
    """Request for generating a report."""
    ticker: str
    report_type: str = Field("comprehensive", description="comprehensive, quick, comparison")
    format: str = Field("html", description="html, pdf, json")
    include_charts: bool = True


class ReportResponse(BaseModel):
    """Report generation response."""
    id: int
    title: str
    report_type: str
    content: Dict[str, Any]
    file_path: Optional[str]
    format: str
    created_at: datetime


# ============================================
# Watchlist Schemas
# ============================================

class WatchlistCreate(BaseModel):
    """Create a watchlist."""
    name: str
    tickers: List[str] = []


class WatchlistUpdate(BaseModel):
    """Update a watchlist."""
    name: Optional[str]
    tickers: Optional[List[str]]


class WatchlistResponse(BaseModel):
    """Watchlist response."""
    id: int
    name: str
    tickers: List[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ============================================
# Agent State Schemas
# ============================================

class AgentState(BaseModel):
    """State for multi-agent workflow."""
    query: str
    ticker: Optional[str]
    user_id: int
    messages: List[Dict[str, Any]] = []
    market_data: Optional[Dict[str, Any]] = None
    analysis: Optional[Dict[str, Any]] = None
    sentiment: Optional[Dict[str, Any]] = None
    report: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    status: str = "pending"
