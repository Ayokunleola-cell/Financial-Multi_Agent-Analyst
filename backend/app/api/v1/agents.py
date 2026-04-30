"""
Agent Execution API Endpoints
"""
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from datetime import datetime

from app.core.database import get_db
from app.api.deps import get_current_user, require_organization, rate_limiter
from app.models import User, Organization, AgentExecution, AgentStatus
from app.agents.registry import AgentRegistry
from app.agents.state import create_initial_state

router = APIRouter(prefix="/agents", tags=["Agents"])


# ===========================================
# Request/Response Models
# ===========================================

class AgentExecuteRequest(BaseModel):
    """Request to execute an agent."""
    agent_type: str = Field(..., description="Type of agent to execute")
    input_data: Dict[str, Any] = Field(..., description="Input data for the agent")
    priority: int = Field(default=5, ge=1, le=10, description="Execution priority (1-10)")
    async_execution: bool = Field(default=False, description="Run asynchronously")


class AgentExecutionResponse(BaseModel):
    """Response from agent execution."""
    execution_id: str
    agent_type: str
    status: str
    output_data: Optional[Dict[str, Any]] = None
    confidence_score: Optional[float] = None
    requires_review: bool = False
    error: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    execution_time_ms: Optional[int] = None


class AgentInfoResponse(BaseModel):
    """Information about an agent."""
    name: str
    version: str
    capabilities: List[str]
    description: Optional[str] = None


class AgentListResponse(BaseModel):
    """List of available agents."""
    agents: List[AgentInfoResponse]
    total: int


# ===========================================
# Endpoints
# ===========================================

@router.get("/", response_model=AgentListResponse)
async def list_agents(
    current_user: User = Depends(get_current_user)
):
    """List all available agents."""
    agent_names = AgentRegistry.list_agents()
    agents = []
    
    for name in agent_names:
        info = AgentRegistry.get_agent_info(name)
        if info and "error" not in info:
            agents.append(AgentInfoResponse(
                name=info["name"],
                version=info.get("version", "1.0.0"),
                capabilities=info.get("capabilities", []),
                description=info.get("docstring")
            ))
    
    return AgentListResponse(agents=agents, total=len(agents))





@router.post("/execute", response_model=AgentExecutionResponse)
async def execute_agent(
    request: AgentExecuteRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(rate_limiter)
):
    """Execute an agent with the provided input."""
    # Get agent
    agent = AgentRegistry.create_agent(request.agent_type)
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent '{request.agent_type}' not found"
        )
    
    # Create execution record
    execution = AgentExecution(
        execution_id=str(__import__("uuid").uuid4()),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        agent_type=request.agent_type,
        agent_version=agent.version,
        status=AgentStatus.PENDING,
        input_data=request.input_data,
        started_at=datetime.utcnow()
    )
    
    db.add(execution)
    await db.commit()
    await db.refresh(execution)
    
    if request.async_execution:
        # Run in background
        background_tasks.add_task(
            _run_agent_background,
            agent=agent,
            execution_id=execution.execution_id,
            input_data=request.input_data,
            organization_id=current_user.organization_id,
            user_id=current_user.id
        )
        
        return AgentExecutionResponse(
            execution_id=execution.execution_id,
            agent_type=request.agent_type,
            status=AgentStatus.PENDING.value,
            started_at=execution.started_at,
            requires_review=False
        )
    
    # Run synchronously
    try:
        result = await agent.run(
            input_data=request.input_data,
            organization_id=current_user.organization_id,
            user_id=current_user.id
        )
        
        # Update execution record
        execution.status = AgentStatus(result.get("status", "completed"))
        execution.output_data = result.get("output_data")
        execution.completed_at = datetime.utcnow()
        execution.execution_time_ms = result.get("execution_time_ms")
        execution.error_message = result.get("error")
        
        await db.commit()
        
        return AgentExecutionResponse(
            execution_id=execution.execution_id,
            agent_type=request.agent_type,
            status=result.get("status", "completed"),
            output_data=result.get("output_data"),
            confidence_score=result.get("confidence_score"),
            requires_review=result.get("requires_review", False),
            error=result.get("error"),
            started_at=execution.started_at,
            completed_at=execution.completed_at,
            execution_time_ms=result.get("execution_time_ms")
        )
        
    except Exception as e:
        execution.status = AgentStatus.FAILED
        execution.error_message = str(e)
        execution.completed_at = datetime.utcnow()
        await db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent execution failed: {str(e)}"
        )


@router.get("/executions/{execution_id}", response_model=AgentExecutionResponse)
async def get_execution_status(
    execution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get the status of an agent execution."""
    from sqlalchemy import select
    
    result = await db.execute(
        select(AgentExecution).where(
            AgentExecution.execution_id == execution_id,
            AgentExecution.user_id == current_user.id
        )
    )
    execution = result.scalar_one_or_none()
    
    if not execution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Execution not found"
        )
    
    return AgentExecutionResponse(
        execution_id=execution.execution_id,
        agent_type=execution.agent_type,
        status=execution.status.value if execution.status else "unknown",
        output_data=execution.output_data,
        error=execution.error_message,
        started_at=execution.started_at,
        completed_at=execution.completed_at,
        execution_time_ms=execution.execution_time_ms,
        requires_review=False
    )


@router.get("/executions", response_model=List[AgentExecutionResponse])
async def list_executions(
    agent_type: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List agent executions for the current user."""
    from sqlalchemy import select
    
    query = select(AgentExecution).where(
        AgentExecution.user_id == current_user.id
    )
    
    if agent_type:
        query = query.where(AgentExecution.agent_type == agent_type)
    
    if status:
        query = query.where(AgentExecution.status == status)
    
    query = query.order_by(AgentExecution.created_at.desc())
    query = query.limit(limit).offset(offset)
    
    result = await db.execute(query)
    executions = result.scalars().all()
    
    return [
        AgentExecutionResponse(
            execution_id=e.execution_id,
            agent_type=e.agent_type,
            status=e.status.value if e.status else "unknown",
            output_data=e.output_data,
            error=e.error_message,
            started_at=e.started_at,
            completed_at=e.completed_at,
            execution_time_ms=e.execution_time_ms,
            requires_review=False
        )
        for e in executions
    ]


@router.delete("/executions/{execution_id}")
async def cancel_execution(
    execution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Cancel a pending or running execution."""
    from sqlalchemy import select
    
    result = await db.execute(
        select(AgentExecution).where(
            AgentExecution.execution_id == execution_id,
            AgentExecution.user_id == current_user.id
        )
    )
    execution = result.scalar_one_or_none()
    
    if not execution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Execution not found"
        )
    
    if execution.status not in [AgentStatus.PENDING, AgentStatus.RUNNING]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only cancel pending or running executions"
        )
    
    execution.status = AgentStatus.CANCELLED
    execution.completed_at = datetime.utcnow()
    await db.commit()
    
    return {"message": "Execution cancelled", "execution_id": execution_id}


@router.get("/{agent_type}", response_model=AgentInfoResponse)
async def get_agent_info(
    agent_type: str,
    current_user: User = Depends(get_current_user)
):
    """Get information about a specific agent."""
    info = AgentRegistry.get_agent_info(agent_type)
    
    if not info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent '{agent_type}' not found"
        )
    
    if "error" in info:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error loading agent: {info['error']}"
        )
    
    return AgentInfoResponse(
        name=info["name"],
        version=info.get("version", "1.0.0"),
        capabilities=info.get("capabilities", []),
        description=info.get("docstring")
    )


# ===========================================
# Background Task Helper
# ===========================================

async def _run_agent_background(
    agent,
    execution_id: str,
    input_data: Dict[str, Any],
    organization_id: Optional[int],
    user_id: Optional[int]
):
    """Run agent in background and update database."""
    from app.core.database import AsyncSessionLocal
    
    async with AsyncSessionLocal() as db:
        from sqlalchemy import select
        
        # Get execution record
        result = await db.execute(
            select(AgentExecution).where(AgentExecution.execution_id == execution_id)
        )
        execution = result.scalar_one_or_none()
        
        if not execution:
            return
        
        try:
            # Run agent
            execution.status = AgentStatus.RUNNING
            await db.commit()
            
            result = await agent.run(
                input_data=input_data,
                organization_id=organization_id,
                user_id=user_id
            )
            
            # Update execution
            execution.status = AgentStatus(result.get("status", "completed"))
            execution.output_data = result.get("output_data")
            execution.completed_at = datetime.utcnow()
            execution.execution_time_ms = result.get("execution_time_ms")
            execution.error_message = result.get("error")
            
        except Exception as e:
            execution.status = AgentStatus.FAILED
            execution.error_message = str(e)
            execution.completed_at = datetime.utcnow()
        
        await db.commit()
