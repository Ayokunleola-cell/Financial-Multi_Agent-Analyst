"""
Watchlist API Routes
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models import Watchlist
from app.schemas import WatchlistCreate, WatchlistUpdate, WatchlistResponse
from app.agents import MarketDataAgent

router = APIRouter(prefix="/watchlist", tags=["Watchlist"])

market_data_agent = MarketDataAgent()


@router.get("", response_model=List[WatchlistResponse])
async def get_watchlists(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all watchlists for the current user."""
    user_id = int(current_user["user_id"])
    
    result = await db.execute(
        select(Watchlist).where(Watchlist.user_id == user_id)
    )
    
    return result.scalars().all()


@router.post("", response_model=WatchlistResponse, status_code=status.HTTP_201_CREATED)
async def create_watchlist(
    watchlist_data: WatchlistCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new watchlist."""
    user_id = int(current_user["user_id"])
    
    watchlist = Watchlist(
        user_id=user_id,
        name=watchlist_data.name,
        tickers=watchlist_data.tickers
    )
    
    db.add(watchlist)
    await db.commit()
    await db.refresh(watchlist)
    
    return watchlist


@router.get("/{watchlist_id}", response_model=WatchlistResponse)
async def get_watchlist(
    watchlist_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific watchlist."""
    user_id = int(current_user["user_id"])
    
    result = await db.execute(
        select(Watchlist)
        .where(Watchlist.id == watchlist_id, Watchlist.user_id == user_id)
    )
    
    watchlist = result.scalar_one_or_none()
    
    if not watchlist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Watchlist not found"
        )
    
    return watchlist


@router.get("/{watchlist_id}/quotes")
async def get_watchlist_quotes(
    watchlist_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get real-time quotes for all tickers in a watchlist."""
    user_id = int(current_user["user_id"])
    
    result = await db.execute(
        select(Watchlist)
        .where(Watchlist.id == watchlist_id, Watchlist.user_id == user_id)
    )
    
    watchlist = result.scalar_one_or_none()
    
    if not watchlist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Watchlist not found"
        )
    
    quotes = []
    for ticker in watchlist.tickers:
        quote = await market_data_agent.get_quote(ticker)
        if "error" not in quote:
            quotes.append(quote)
    
    return {
        "watchlist_id": watchlist_id,
        "name": watchlist.name,
        "quotes": quotes
    }


@router.put("/{watchlist_id}", response_model=WatchlistResponse)
async def update_watchlist(
    watchlist_id: int,
    update_data: WatchlistUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a watchlist."""
    user_id = int(current_user["user_id"])
    
    result = await db.execute(
        select(Watchlist)
        .where(Watchlist.id == watchlist_id, Watchlist.user_id == user_id)
    )
    
    watchlist = result.scalar_one_or_none()
    
    if not watchlist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Watchlist not found"
        )
    
    if update_data.name is not None:
        watchlist.name = update_data.name
    if update_data.tickers is not None:
        watchlist.tickers = update_data.tickers
    
    await db.commit()
    await db.refresh(watchlist)
    
    return watchlist


@router.post("/{watchlist_id}/add/{ticker}")
async def add_ticker_to_watchlist(
    watchlist_id: int,
    ticker: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Add a ticker to a watchlist."""
    user_id = int(current_user["user_id"])
    
    result = await db.execute(
        select(Watchlist)
        .where(Watchlist.id == watchlist_id, Watchlist.user_id == user_id)
    )
    
    watchlist = result.scalar_one_or_none()
    
    if not watchlist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Watchlist not found"
        )
    
    ticker = ticker.upper()
    if ticker not in watchlist.tickers:
        watchlist.tickers = watchlist.tickers + [ticker]
        await db.commit()
    
    return {"message": f"{ticker} added to watchlist", "tickers": watchlist.tickers}


@router.delete("/{watchlist_id}/remove/{ticker}")
async def remove_ticker_from_watchlist(
    watchlist_id: int,
    ticker: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Remove a ticker from a watchlist."""
    user_id = int(current_user["user_id"])
    
    result = await db.execute(
        select(Watchlist)
        .where(Watchlist.id == watchlist_id, Watchlist.user_id == user_id)
    )
    
    watchlist = result.scalar_one_or_none()
    
    if not watchlist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Watchlist not found"
        )
    
    ticker = ticker.upper()
    if ticker in watchlist.tickers:
        watchlist.tickers = [t for t in watchlist.tickers if t != ticker]
        await db.commit()
    
    return {"message": f"{ticker} removed from watchlist", "tickers": watchlist.tickers}


@router.delete("/{watchlist_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_watchlist(
    watchlist_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a watchlist."""
    user_id = int(current_user["user_id"])
    
    result = await db.execute(
        select(Watchlist)
        .where(Watchlist.id == watchlist_id, Watchlist.user_id == user_id)
    )
    
    watchlist = result.scalar_one_or_none()
    
    if not watchlist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Watchlist not found"
        )
    
    await db.delete(watchlist)
    await db.commit()
