"""
Supervisor Agent
Orchestrates the multi-agent workflow using LangGraph.
"""
from typing import Any, Dict, TypedDict, Annotated, Sequence
from datetime import datetime
import operator
from app.agents.base import BaseAgent
from app.agents.market_data import MarketDataAgent
from app.agents.financial_analysis import FinancialAnalysisAgent
from app.agents.news_sentiment import NewsSentimentAgent
from app.agents.report_generation import ReportGenerationAgent


class AgentState(TypedDict):
    """State shared across all agents."""
    query: str
    ticker: str
    user_id: int
    messages: Sequence[Dict[str, Any]]
    market_data: Dict[str, Any]
    analysis: Dict[str, Any]
    sentiment: Dict[str, Any]
    report: Dict[str, Any]
    error: str
    status: str
    execution_log: Sequence[Dict[str, Any]]


class SupervisorAgent(BaseAgent):
    """
    Supervisor agent that coordinates the multi-agent workflow.
    Uses LangGraph-style orchestration for managing specialized agents.
    """
    
    def __init__(self):
        super().__init__("SupervisorAgent")
        
        # Initialize specialized agents
        self.market_data_agent = MarketDataAgent()
        self.analysis_agent = FinancialAnalysisAgent()
        self.sentiment_agent = NewsSentimentAgent()
        self.report_agent = ReportGenerationAgent()
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the full multi-agent workflow."""
        start_time = datetime.utcnow()
        
        try:
            await self.log_action("workflow_started", {
                "query": state.get("query"),
                "ticker": state.get("ticker")
            })
            
            state["status"] = "processing"
            state["execution_log"] = []
            
            # Step 1: Parse the query and extract intent
            state = await self._parse_query(state)
            self._log_step(state, "query_parsed")
            
            # Step 2: Fetch market data
            state = await self._fetch_market_data(state)
            self._log_step(state, "market_data_fetched")
            
            if state.get("error"):
                return self._finalize_state(state, start_time)
            
            # Step 3: Perform analysis (parallel-ready)
            state = await self._perform_analysis(state)
            self._log_step(state, "analysis_completed")
            
            # Step 4: Sentiment analysis
            state = await self._analyze_sentiment(state)
            self._log_step(state, "sentiment_analyzed")
            
            # Step 5: Generate report
            state = await self._generate_report(state)
            self._log_step(state, "report_generated")
            
            # Step 6: Synthesize final response
            state = await self._synthesize_response(state)
            
            state["status"] = "completed"
            
            return self._finalize_state(state, start_time)
            
        except Exception as e:
            return await self.handle_error(e, state)
    
    async def _parse_query(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Parse the user query and extract intent."""
        query = state.get("query", "").lower()
        
        # Determine query type
        query_types = []
        
        if any(word in query for word in ["analyze", "analysis", "evaluate", "assess"]):
            query_types.append("analysis")
        
        if any(word in query for word in ["news", "sentiment", "headlines", "media"]):
            query_types.append("sentiment")
        
        if any(word in query for word in ["technical", "indicator", "chart", "trend"]):
            query_types.append("technical")
        
        if any(word in query for word in ["fundamental", "financial", "earnings", "revenue"]):
            query_types.append("fundamental")
        
        if any(word in query for word in ["risk", "volatility", "drawdown"]):
            query_types.append("risk")
        
        if any(word in query for word in ["report", "summary", "overview"]):
            query_types.append("report")
        
        # Default to comprehensive analysis
        if not query_types:
            query_types = ["analysis", "sentiment", "report"]
        
        state["query_types"] = query_types
        
        return state
    
    async def _fetch_market_data(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Delegate to Market Data Agent."""
        return await self.market_data_agent.execute(state)
    
    async def _perform_analysis(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Delegate to Financial Analysis Agent."""
        return await self.analysis_agent.execute(state)
    
    async def _analyze_sentiment(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Delegate to News Sentiment Agent."""
        query_types = state.get("query_types", [])
        
        # Only run sentiment if needed
        if "sentiment" in query_types or "analysis" in query_types or "report" in query_types:
            return await self.sentiment_agent.execute(state)
        
        return state
    
    async def _generate_report(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Delegate to Report Generation Agent."""
        return await self.report_agent.execute(state)
    
    async def _synthesize_response(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Synthesize a natural language summary response."""
        ticker = state.get("ticker", "Unknown")
        market_data = state.get("market_data", {})
        analysis = state.get("analysis", {})
        sentiment = state.get("sentiment", {})
        report = state.get("report", {})
        
        quote = market_data.get("quote", {})
        recommendation = analysis.get("recommendation", {})
        
        # Build summary
        summary_parts = []
        
        # Price info
        price = quote.get("price", 0)
        if price:
            prev_close = quote.get("previous_close", price)
            change = ((price - prev_close) / prev_close * 100) if prev_close else 0
            summary_parts.append(
                f"**{quote.get('name', ticker)} ({ticker})** is currently trading at **${price:,.2f}** "
                f"({'↑' if change >= 0 else '↓'} {abs(change):.2f}%)."
            )
        
        # Recommendation
        rec = recommendation.get("recommendation", "Hold")
        conf = recommendation.get("confidence", "Low")
        summary_parts.append(
            f"\n\n**Recommendation:** {rec} (Confidence: {conf})"
        )
        
        # Key factors
        key_factors = recommendation.get("key_factors", [])
        if key_factors:
            summary_parts.append("\n\n**Key Factors:**")
            for factor in key_factors[:4]:
                summary_parts.append(f"\n• {factor}")
        
        # Sentiment
        sentiment_label = sentiment.get("overall_label", "Neutral")
        sentiment_score = sentiment.get("overall_sentiment", 0)
        summary_parts.append(
            f"\n\n**Market Sentiment:** {sentiment_label} (Score: {sentiment_score:.2f})"
        )
        
        # Risk
        risk = analysis.get("risk", {})
        risk_level = risk.get("risk_level", "Unknown")
        summary_parts.append(
            f"\n\n**Risk Level:** {risk_level}"
        )
        
        state["summary"] = "".join(summary_parts)
        
        return state
    
    def _log_step(self, state: Dict[str, Any], step: str):
        """Log execution step."""
        if "execution_log" not in state:
            state["execution_log"] = []
        
        state["execution_log"].append({
            "step": step,
            "timestamp": datetime.utcnow().isoformat(),
            "has_error": bool(state.get("error"))
        })
    
    def _finalize_state(self, state: Dict[str, Any], start_time: datetime) -> Dict[str, Any]:
        """Finalize state with execution metrics."""
        end_time = datetime.utcnow()
        execution_time = (end_time - start_time).total_seconds()
        
        state["execution_time"] = execution_time
        state["completed_at"] = end_time.isoformat()
        
        return state


# Create singleton instance
supervisor = SupervisorAgent()


async def run_financial_query(
    query: str, 
    ticker: str = None, 
    user_id: int = 0
) -> Dict[str, Any]:
    """
    Main entry point for running financial queries.
    
    Args:
        query: Natural language query from user
        ticker: Optional ticker symbol
        user_id: ID of the requesting user
        
    Returns:
        Complete analysis results
    """
    initial_state = {
        "query": query,
        "ticker": ticker,
        "user_id": user_id,
        "messages": [],
        "market_data": {},
        "analysis": {},
        "sentiment": {},
        "report": {},
        "error": "",
        "status": "pending"
    }
    
    result = await supervisor.execute(initial_state)
    
    return result
