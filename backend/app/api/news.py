"""
News and Sentiment API Routes
"""
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import get_current_user
from app.agents import NewsSentimentAgent

router = APIRouter(prefix="/news", tags=["News & Sentiment"])

# Initialize agent
sentiment_agent = NewsSentimentAgent()


@router.get("/{ticker}")
async def get_news_sentiment(
    ticker: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get news articles and sentiment analysis for a ticker.
    
    Returns aggregated news with sentiment scores and trending topics.
    """
    state = {"ticker": ticker.upper(), "query": "", "market_data": {"quote": {"name": ticker}}}
    result = await sentiment_agent.execute(state)
    
    if result.get("error"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("error")
        )
    
    return result.get("sentiment", {})


@router.post("/analyze-text")
async def analyze_text_sentiment(
    text: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Analyze sentiment of custom text.
    
    Useful for analyzing earnings calls, press releases, etc.
    """
    if not text or len(text.strip()) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Text must be at least 10 characters"
        )
    
    result = sentiment_agent.analyze_text_sentiment(text)
    
    return {
        "text": text[:200] + "..." if len(text) > 200 else text,
        "sentiment": result
    }
