"""
Query API Routes - Main Financial Analysis Endpoint
"""
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.core.database import get_db
from app.core.security import get_current_user
from app.models import Query
from app.schemas import QueryRequest, QueryResponse
from app.agents import run_financial_query

router = APIRouter(prefix="/query", tags=["Financial Queries"])


@router.post("", response_model=dict)
async def execute_query(
    request: QueryRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Execute a financial analysis query.
    
    This endpoint triggers the multi-agent workflow to analyze stocks,
    gather sentiment, and generate comprehensive reports.
    """
    user_id = int(current_user["user_id"])
    
    # Create query record
    query_record = Query(
        user_id=user_id,
        query_text=request.query,
        ticker=request.ticker,
        query_type="analysis",
        status="processing"
    )
    
    db.add(query_record)
    await db.commit()
    await db.refresh(query_record)
    
    try:
        # Execute the multi-agent workflow
        result = await run_financial_query(
            query=request.query,
            ticker=request.ticker,
            user_id=user_id
        )
        
        # Update query record
        query_record.status = result.get("status", "completed")
        query_record.result = {
            "summary": result.get("summary"),
            "market_data": result.get("market_data"),
            "analysis": result.get("analysis"),
            "sentiment": result.get("sentiment"),
            "report": result.get("report"),
            "execution_log": result.get("execution_log")
        }
        query_record.execution_time = result.get("execution_time")
        query_record.completed_at = datetime.utcnow()
        
        if result.get("error"):
            query_record.status = "failed"
            query_record.error_message = result.get("error")
        
        await db.commit()
        
        return {
            "id": query_record.id,
            "status": query_record.status,
            "ticker": result.get("ticker"),
            "summary": result.get("summary"),
            "execution_time": result.get("execution_time"),
            "market_data": result.get("market_data"),
            "analysis": result.get("analysis"),
            "sentiment": result.get("sentiment"),
            "report": result.get("report"),
            "created_at": query_record.created_at.isoformat(),
            "completed_at": query_record.completed_at.isoformat() if query_record.completed_at else None
        }
        
    except Exception as e:
        query_record.status = "failed"
        query_record.error_message = str(e)
        await db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query execution failed: {str(e)}"
        )


@router.get("/history", response_model=List[QueryResponse])
async def get_query_history(
    limit: int = 20,
    offset: int = 0,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's query history."""
    user_id = int(current_user["user_id"])
    
    result = await db.execute(
        select(Query)
        .where(Query.user_id == user_id)
        .order_by(desc(Query.created_at))
        .limit(limit)
        .offset(offset)
    )
    
    queries = result.scalars().all()
    return queries


@router.get("/{query_id}", response_model=dict)
async def get_query(
    query_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific query result."""
    user_id = int(current_user["user_id"])
    
    result = await db.execute(
        select(Query)
        .where(Query.id == query_id, Query.user_id == user_id)
    )
    
    query = result.scalar_one_or_none()
    
    if not query:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Query not found"
        )
    
    return {
        "id": query.id,
        "query_text": query.query_text,
        "ticker": query.ticker,
        "status": query.status,
        "result": query.result,
        "error_message": query.error_message,
        "execution_time": query.execution_time,
        "created_at": query.created_at.isoformat(),
        "completed_at": query.completed_at.isoformat() if query.completed_at else None
    }
