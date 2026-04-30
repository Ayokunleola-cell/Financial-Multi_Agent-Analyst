"""
Agent Module - Multi-Agent Platform Core
Stage 1: Core Framework
Stage 2: Financial Agents Added
"""

# Base classes
from app.agents.base import (
    BaseAgent,
    CompositeAgent,
    AgentCapability,
    AgentStatus,
    AgentPriority,
    AgentState,
    AgentMetrics,
    with_retry,
    with_timeout
)

# State management
from app.agents.state import (
    AgentState as TypedAgentState,
    create_initial_state,
    merge_states,
    Message,
    MessageRole,
    DocumentInfo,
    ExtractionResult,
    FinancialData,
    SentimentData,
    AnalysisResult
)

# Registry
from app.agents.registry import (
    AgentRegistry,
    register_agent
)

# Orchestrator
from app.agents.orchestrator import (
    Orchestrator,
    SupervisorOrchestrator,
    AgentNode,
    create_linear_workflow
)

# Import existing agents to register them
from app.agents.financial_analysis import FinancialAnalysisAgent
from app.agents.market_data import MarketDataAgent
from app.agents.news_sentiment import NewsSentimentAgent
from app.agents.report_generation import ReportGenerationAgent
from app.agents.supervisor import SupervisorAgent, run_financial_query

# Stage 2: Financial Agents
from app.agents.financial.invoice_processing import InvoiceProcessingAgent
from app.agents.financial.expense_management import ExpenseManagementAgent
from app.agents.financial.accounts_receivable import AccountsReceivableAgent
from app.agents.financial.bank_reconciliation import BankReconciliationAgent

# Register existing agents
AgentRegistry.register(FinancialAnalysisAgent)
AgentRegistry.register(MarketDataAgent)
AgentRegistry.register(NewsSentimentAgent)
AgentRegistry.register(ReportGenerationAgent)
AgentRegistry.register(SupervisorAgent)

# Note: Stage 2 agents use @register_agent decorator - already registered

__all__ = [
    # Base
    "BaseAgent",
    "CompositeAgent",
    "AgentCapability",
    "AgentStatus",
    "AgentPriority",
    "AgentState",
    "AgentMetrics",
    "with_retry",
    "with_timeout",
    
    # State
    "TypedAgentState",
    "create_initial_state",
    "merge_states",
    "Message",
    "MessageRole",
    "DocumentInfo",
    "ExtractionResult",
    "FinancialData",
    "SentimentData",
    "AnalysisResult",
    
    # Registry
    "AgentRegistry",
    "register_agent",
    
    # Orchestrator
    "Orchestrator",
    "SupervisorOrchestrator",
    "AgentNode",
    "create_linear_workflow",
    
    # Original Agents
    "FinancialAnalysisAgent",
    "MarketDataAgent",
    "NewsSentimentAgent",
    "ReportGenerationAgent",
    "SupervisorAgent",
    "run_financial_query",
    
    # Stage 2: Financial Agents
    "InvoiceProcessingAgent",
    "ExpenseManagementAgent",
    "AccountsReceivableAgent",
    "BankReconciliationAgent",
]

