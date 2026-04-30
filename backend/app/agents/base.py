"""
Enhanced Base Agent Class and Utilities
Stage 1: Enterprise-grade agent framework with execution tracking, error recovery, and human-in-the-loop
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, List, TypedDict, Callable
from datetime import datetime
from enum import Enum
import structlog
import uuid
import asyncio
from functools import wraps

from app.core.config import settings


class AgentCapability(str, Enum):
    """Define agent capabilities for routing and configuration."""
    DOCUMENT_PROCESSING = "document_processing"
    DATA_EXTRACTION = "data_extraction"
    FINANCIAL_ANALYSIS = "financial_analysis"
    SENTIMENT_ANALYSIS = "sentiment_analysis"
    MARKET_DATA = "market_data"
    REPORT_GENERATION = "report_generation"
    DECISION_MAKING = "decision_making"
    APPROVAL_ROUTING = "approval_routing"
    RECONCILIATION = "reconciliation"
    FRAUD_DETECTION = "fraud_detection"
    FORECASTING = "forecasting"
    WORKFLOW_AUTOMATION = "workflow_automation"

class AgentStatus(str, Enum):
    """Agent execution status."""
    PENDING = "pending"
    INITIALIZING = "initializing"
    RUNNING = "running"
    WAITING_FOR_INPUT = "waiting_for_input"
    WAITING_FOR_APPROVAL = "waiting_for_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"


class AgentPriority(int, Enum):
    """Agent task priority levels."""
    LOW = 1
    NORMAL = 5
    HIGH = 8
    CRITICAL = 10


class AgentState(TypedDict, total=False):
    """Standard agent state structure."""
    # Execution tracking
    execution_id: str
    agent_name: str
    status: str
    
    # Input/Output
    input_data: Dict[str, Any]
    output_data: Dict[str, Any]
    
    # Context
    organization_id: Optional[int]
    user_id: Optional[int]
    
    # Processing
    current_step: str
    steps_completed: List[str]
    
    # Confidence & Review
    confidence_score: float
    requires_review: bool
    review_reason: Optional[str]
    
    # Error handling
    error: Optional[str]
    error_type: Optional[str]
    retry_count: int
    
    # Metrics
    started_at: str
    completed_at: Optional[str]
    execution_time_ms: Optional[int]
    tokens_used: int
    
    # Intermediate results
    intermediate_results: Dict[str, Any]


class AgentMetrics:
    """Track agent execution metrics."""
    
    def __init__(self):
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.tokens_used: int = 0
        self.api_calls: int = 0
        self.errors: List[Dict] = []
        self.steps_executed: List[str] = []
    
    def start(self):
        self.start_time = datetime.utcnow()
    
    def end(self):
        self.end_time = datetime.utcnow()
    
    @property
    def execution_time_ms(self) -> Optional[int]:
        if self.start_time and self.end_time:
            return int((self.end_time - self.start_time).total_seconds() * 1000)
        return None
    
    def add_tokens(self, count: int):
        self.tokens_used += count
    
    def add_step(self, step_name: str):
        self.steps_executed.append(step_name)
    
    def add_error(self, error: Exception, step: str = None):
        self.errors.append({
            "error": str(error),
            "type": type(error).__name__,
            "step": step,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def to_dict(self) -> Dict:
        return {
            "execution_time_ms": self.execution_time_ms,
            "tokens_used": self.tokens_used,
            "api_calls": self.api_calls,
            "errors": self.errors,
            "steps_executed": self.steps_executed
        }


def with_retry(max_retries: int = 3, delay: float = 1.0, backoff: float = 2.0):
    """Decorator for automatic retry with exponential backoff."""
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries:
                        await asyncio.sleep(current_delay)
                        current_delay *= backoff
                    else:
                        raise
            
            raise last_exception
        return wrapper
    return decorator


def with_timeout(seconds: int):
    """Decorator for adding timeout to async functions."""
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await asyncio.wait_for(func(*args, **kwargs), timeout=seconds)
        return wrapper
    return decorator


class BaseAgent(ABC):
    """
    Enhanced abstract base class for all agents.
    Provides execution tracking, error handling, metrics, and human-in-the-loop support.
    """
    
    def __init__(
        self, 
        name: str, 
        capabilities: List[AgentCapability] = None,
        version: str = "1.0.0",
        timeout_seconds: int = None
    ):
        self.name = name
        self.version = version
        self.capabilities = capabilities or []
        self.timeout_seconds = timeout_seconds or settings.agent_timeout_seconds
        self.logger = structlog.get_logger().bind(agent=name, version=version)
        
        # Execution state
        self.execution_id: Optional[str] = None
        self.metrics: AgentMetrics = AgentMetrics()
        
        # Configuration
        self.auto_approve_threshold = settings.auto_approve_threshold
        self.max_retries = settings.agent_max_retries
        
    def _generate_execution_id(self) -> str:
        """Generate unique execution ID."""
        return str(uuid.uuid4())
    
    def _create_initial_state(
        self, 
        input_data: Dict[str, Any],
        organization_id: Optional[int] = None,
        user_id: Optional[int] = None
    ) -> AgentState:
        """Create initial agent state."""
        self.execution_id = self._generate_execution_id()
        self.metrics = AgentMetrics()
        
        return AgentState(
            execution_id=self.execution_id,
            agent_name=self.name,
            status=AgentStatus.INITIALIZING.value,
            input_data=input_data,
            output_data={},
            organization_id=organization_id,
            user_id=user_id,
            current_step="initialization",
            steps_completed=[],
            confidence_score=1.0,
            requires_review=False,
            review_reason=None,
            error=None,
            error_type=None,
            retry_count=0,
            started_at=datetime.utcnow().isoformat(),
            completed_at=None,
            execution_time_ms=None,
            tokens_used=0,
            intermediate_results={}
        )
    
    async def run(
        self, 
        input_data: Dict[str, Any],
        organization_id: Optional[int] = None,
        user_id: Optional[int] = None
    ) -> AgentState:
        """
        Main entry point for agent execution.
        Handles lifecycle, error recovery, and metrics tracking.
        """
        state = self._create_initial_state(input_data, organization_id, user_id)
        self.metrics.start()
        
        self.logger.info(
            "agent_execution_started",
            execution_id=self.execution_id,
            organization_id=organization_id,
            user_id=user_id
        )
        
        try:
            # Validate input
            state["current_step"] = "validation"
            if not await self.validate_input(state):
                state["status"] = AgentStatus.FAILED.value
                state["error"] = "Input validation failed"
                return await self._finalize_execution(state)
            state["steps_completed"].append("validation")
            
            # Execute main logic
            state["status"] = AgentStatus.RUNNING.value
            state["current_step"] = "execution"
            
            # Apply timeout
            state = await asyncio.wait_for(
                self.execute(state),
                timeout=self.timeout_seconds
            )
            state["steps_completed"].append("execution")
            
            # Check if review is needed
            if state.get("requires_review", False):
                state["status"] = AgentStatus.WAITING_FOR_APPROVAL.value
                await self.request_human_review(state)
            else:
                state["status"] = AgentStatus.COMPLETED.value
            
        except asyncio.TimeoutError:
            state = await self._handle_timeout(state)
        except Exception as e:
            state = await self.handle_error(e, state)
        
        return await self._finalize_execution(state)
    
    async def _finalize_execution(self, state: AgentState) -> AgentState:
        """Finalize execution and record metrics."""
        if self.metrics:
            self.metrics.end()
        
        state["completed_at"] = datetime.utcnow().isoformat()
        state["execution_time_ms"] = self.metrics.execution_time_ms if self.metrics else None
        state["tokens_used"] = self.metrics.tokens_used if self.metrics else 0
        
        # Log completion
        log_method = self.logger.info if state["status"] == AgentStatus.COMPLETED.value else self.logger.warning
        log_method(
            "agent_execution_completed",
            execution_id=self.execution_id,
            status=state["status"],
            execution_time_ms=state["execution_time_ms"],
            requires_review=state.get("requires_review", False)
        )
        
        # Persist execution record
        await self._persist_execution(state)
        
        return state
    
    @abstractmethod
    async def execute(self, state: AgentState) -> AgentState:
        """
        Execute the agent's main task.
        Must be implemented by subclasses.
        """
        pass
    
    async def validate_input(self, state: AgentState) -> bool:
        """
        Validate input data before execution.
        Override in subclasses for specific validation.
        """
        input_data = state.get("input_data", {})
        if not input_data:
            self.logger.warning("empty_input_data")
            return False
        return True
    
    async def handle_error(self, error: Exception, state: AgentState) -> AgentState:
        """Handle errors with retry logic."""
        if self.metrics:
            self.metrics.add_error(error, state.get("current_step"))
        
        self.logger.error(
            "agent_error",
            error=str(error),
            error_type=type(error).__name__,
            step=state.get("current_step"),
            retry_count=state.get("retry_count", 0)
        )
        
        state["error"] = str(error)
        state["error_type"] = type(error).__name__
        
        # Check if we should retry
        retry_count = state.get("retry_count", 0)
        if retry_count < self.max_retries and self._is_retryable_error(error):
            state["retry_count"] = retry_count + 1
            state["status"] = AgentStatus.RETRYING.value
            
            # Wait before retry with exponential backoff
            await asyncio.sleep(settings.agent_retry_delay * (2 ** retry_count))
            
            # Retry execution
            return await self.run(
                state["input_data"],
                state.get("organization_id"),
                state.get("user_id")
            )
        
        state["status"] = AgentStatus.FAILED.value
        return state
    
    async def _handle_timeout(self, state: AgentState) -> AgentState:
        """Handle execution timeout."""
        self.logger.error(
            "agent_timeout",
            timeout_seconds=self.timeout_seconds,
            step=state.get("current_step")
        )
        
        state["status"] = AgentStatus.FAILED.value
        state["error"] = f"Execution timeout after {self.timeout_seconds} seconds"
        state["error_type"] = "TimeoutError"
        
        return state
    
    def _is_retryable_error(self, error: Exception) -> bool:
        """Determine if an error is retryable."""
        retryable_types = (
            ConnectionError,
            TimeoutError,
            asyncio.TimeoutError,
        )
        return isinstance(error, retryable_types)
    
    async def log_action(self, action: str, details: Optional[Dict] = None):
        """Log agent action for audit trail."""
        self.metrics.add_step(action)
        self.logger.info(
            "agent_action",
            execution_id=self.execution_id,
            action=action,
            details=details,
            timestamp=datetime.utcnow().isoformat()
        )
    
    async def request_human_review(self, state: AgentState):
        """Add item to human review queue."""
        self.logger.info(
            "requesting_human_review",
            execution_id=self.execution_id,
            reason=state.get("review_reason"),
            confidence=state.get("confidence_score")
        )
        # TODO: Integrate with ReviewQueueItem model
    
    async def _persist_execution(self, state: AgentState):
        """Persist execution record to database."""
        # TODO: Save to AgentExecution model
        pass
    
    def update_confidence(self, state: AgentState, score: float, reason: str = None) -> AgentState:
        """Update confidence score and determine if review is needed."""
        state["confidence_score"] = min(score, state.get("confidence_score", 1.0))
        
        if score < self.auto_approve_threshold:
            state["requires_review"] = True
            state["review_reason"] = reason or f"Low confidence score: {score:.2f}"
        
        return state
    
    async def learn_from_feedback(self, feedback: Dict[str, Any]):
        """
        Process human feedback for continuous learning.
        Override in subclasses for specific learning logic.
        """
        self.logger.info(
            "processing_feedback",
            execution_id=self.execution_id,
            feedback_type=feedback.get("type")
        )
    
    def has_capability(self, capability: AgentCapability) -> bool:
        """Check if agent has a specific capability."""
        return capability in self.capabilities


class CompositeAgent(BaseAgent):
    """
    Agent that orchestrates multiple sub-agents.
    Useful for complex workflows requiring multiple specialized agents.
    """
    
    def __init__(
        self, 
        name: str, 
        sub_agents: List[BaseAgent],
        **kwargs
    ):
        super().__init__(name, **kwargs)
        self.sub_agents = sub_agents
        
        # Aggregate capabilities from sub-agents
        for agent in sub_agents:
            self.capabilities.extend(agent.capabilities)
        self.capabilities = list(set(self.capabilities))
    
    async def execute(self, state: AgentState) -> AgentState:
        """Execute sub-agents in sequence."""
        for agent in self.sub_agents:
            state["current_step"] = f"sub_agent:{agent.name}"
            
            self.logger.info(
                "executing_sub_agent",
                sub_agent=agent.name,
                parent_execution_id=self.execution_id
            )
            
            # Pass state to sub-agent
            sub_state = await agent.run(
                state["input_data"],
                state.get("organization_id"),
                state.get("user_id")
            )
            
            # Merge results
            state["intermediate_results"][agent.name] = sub_state.get("output_data", {})
            
            # Check sub-agent status
            if sub_state.get("status") == AgentStatus.FAILED.value:
                state["error"] = f"Sub-agent {agent.name} failed: {sub_state.get('error')}"
                state["status"] = AgentStatus.FAILED.value
                return state
            
            # Update confidence (take minimum)
            state = self.update_confidence(
                state, 
                sub_state.get("confidence_score", 1.0),
                f"From sub-agent: {agent.name}"
            )
            
            state["steps_completed"].append(f"sub_agent:{agent.name}")
        
        # Combine outputs
        state["output_data"] = self._combine_outputs(state["intermediate_results"])
        
        return state
    
    def _combine_outputs(self, intermediate_results: Dict[str, Any]) -> Dict[str, Any]:
        """Combine outputs from all sub-agents. Override for custom logic."""
        return intermediate_results
