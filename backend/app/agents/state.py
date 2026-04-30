"""
Agent State Management
Typed state definitions for agent communication
"""
from typing import Any, Dict, List, Optional, TypedDict, Union
from datetime import datetime
from enum import Enum


class MessageRole(str, Enum):
    """Message roles in agent communication."""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class Message(TypedDict):
    """Standard message format for agent communication."""
    role: MessageRole
    content: str
    name: Optional[str]
    tool_calls: Optional[List[Dict]]
    tool_call_id: Optional[str]


class DocumentInfo(TypedDict, total=False):
    """Document information in state."""
    document_id: str
    filename: str
    file_type: str
    storage_path: str
    extracted_text: Optional[str]
    metadata: Dict[str, Any]


class ExtractionResult(TypedDict, total=False):
    """Result of data extraction."""
    field_name: str
    value: Any
    confidence: float
    extraction_method: str
    needs_review: bool


class FinancialData(TypedDict, total=False):
    """Financial data structure."""
    ticker: str
    price: float
    change: float
    change_percent: float
    volume: int
    market_cap: float
    pe_ratio: float
    dividend_yield: float
    historical_prices: List[Dict]
    technical_indicators: Dict[str, Any]


class SentimentData(TypedDict, total=False):
    """Sentiment analysis data."""
    score: float  # -1 to 1
    label: str  # positive, negative, neutral
    confidence: float
    sources: List[str]
    key_phrases: List[str]


class AnalysisResult(TypedDict, total=False):
    """Financial analysis result."""
    summary: str
    recommendation: str
    risk_level: str  # low, medium, high
    price_target: Optional[float]
    confidence: float
    factors: List[Dict[str, Any]]


# Main Agent State - Used across all agents
class AgentState(TypedDict, total=False):
    """
    Comprehensive agent state for multi-agent workflows.
    This is the standard state passed between agents.
    """
    # === Execution Tracking ===
    execution_id: str
    agent_name: str
    status: str
    current_step: str
    steps_completed: List[str]
    
    # === Context ===
    organization_id: Optional[int]
    user_id: Optional[int]
    session_id: Optional[str]
    
    # === Input/Output ===
    input_data: Dict[str, Any]
    output_data: Dict[str, Any]
    intermediate_results: Dict[str, Any]
    
    # === Messages (for LLM agents) ===
    messages: List[Message]
    
    # === Document Processing ===
    documents: List[DocumentInfo]
    extractions: List[ExtractionResult]
    
    # === Financial Data ===
    tickers: List[str]
    market_data: Dict[str, FinancialData]
    sentiment_data: Dict[str, SentimentData]
    analysis_results: Dict[str, AnalysisResult]
    
    # === Confidence & Review ===
    confidence_score: float
    requires_review: bool
    review_reason: Optional[str]
    review_items: List[Dict[str, Any]]
    
    # === Error Handling ===
    error: Optional[str]
    error_type: Optional[str]
    retry_count: int
    
    # === Metrics ===
    started_at: str
    completed_at: Optional[str]
    execution_time_ms: Optional[int]
    tokens_used: int
    cost_usd: float
    
    # === Workflow Control ===
    next_agent: Optional[str]
    should_continue: bool
    exit_reason: Optional[str]


def create_initial_state(
    input_data: Dict[str, Any],
    organization_id: Optional[int] = None,
    user_id: Optional[int] = None,
    **kwargs
) -> AgentState:
    """Create a new agent state with defaults."""
    import uuid
    
    return AgentState(
        execution_id=str(uuid.uuid4()),
        agent_name="",
        status="pending",
        current_step="initialization",
        steps_completed=[],
        organization_id=organization_id,
        user_id=user_id,
        session_id=kwargs.get("session_id"),
        input_data=input_data,
        output_data={},
        intermediate_results={},
        messages=[],
        documents=[],
        extractions=[],
        tickers=[],
        market_data={},
        sentiment_data={},
        analysis_results={},
        confidence_score=1.0,
        requires_review=False,
        review_reason=None,
        review_items=[],
        error=None,
        error_type=None,
        retry_count=0,
        started_at=datetime.utcnow().isoformat(),
        completed_at=None,
        execution_time_ms=None,
        tokens_used=0,
        cost_usd=0.0,
        next_agent=None,
        should_continue=True,
        exit_reason=None
    )


def merge_states(base_state: AgentState, update_state: AgentState) -> AgentState:
    """Merge two states, with update_state taking precedence."""
    merged = {**base_state, **update_state}
    
    # Special handling for lists - append instead of replace
    for key in ["steps_completed", "messages", "documents", "extractions", "review_items"]:
        if key in base_state and key in update_state:
            merged[key] = base_state.get(key, []) + update_state.get(key, [])
    
    # Special handling for dicts - deep merge
    for key in ["intermediate_results", "market_data", "sentiment_data", "analysis_results"]:
        if key in base_state and key in update_state:
            merged[key] = {**base_state.get(key, {}), **update_state.get(key, {})}
    
    return AgentState(**merged)
