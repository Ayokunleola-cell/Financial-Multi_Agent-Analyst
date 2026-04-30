"""
Market Data API Routes
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import get_current_user
from app.agents import MarketDataAgent

router = APIRouter(prefix="/market-data", tags=["Market Data"])

# Initialize agent
market_data_agent = MarketDataAgent()


@router.get("/{ticker}")
async def get_market_data(
    ticker: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get comprehensive market data for a ticker.
    
    Returns real-time quote, historical data, and fundamentals.
    """
    state = {"ticker": ticker.upper(), "query": ""}
    result = await market_data_agent.execute(state)
    
    if result.get("error"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("error")
        )
    
    return result.get("market_data", {})


@router.get("/{ticker}/quote")
async def get_stock_quote(
    ticker: str,
    current_user: dict = Depends(get_current_user)
):
    """Get real-time stock quote."""
    quote = await market_data_agent.get_quote(ticker.upper())
    
    if "error" in quote:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=quote["error"]
        )
    
    return quote


@router.get("/{ticker}/historical")
async def get_historical_data(
    ticker: str,
    period: str = "1y",
    interval: str = "1d",
    current_user: dict = Depends(get_current_user)
):
    """
    Get historical price data.
    
    - **period**: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max
    - **interval**: 1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, 3mo
    """
    historical = await market_data_agent.get_historical(
        ticker.upper(), 
        period=period, 
        interval=interval
    )
    
    if "error" in historical:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=historical["error"]
        )
    
    return historical


@router.get("/{ticker}/fundamentals")
async def get_fundamentals(
    ticker: str,
    current_user: dict = Depends(get_current_user)
):
    """Get fundamental financial data."""
    fundamentals = await market_data_agent.get_fundamentals(ticker.upper())
    
    if "error" in fundamentals:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=fundamentals["error"]
        )
    
    return fundamentals


@router.get("/{ticker}/earnings")
async def get_earnings(
    ticker: str,
    current_user: dict = Depends(get_current_user)
):
    """Get earnings data."""
    earnings = await market_data_agent.get_earnings(ticker.upper())
    
    if "error" in earnings:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=earnings["error"]
        )
    
    return earnings
