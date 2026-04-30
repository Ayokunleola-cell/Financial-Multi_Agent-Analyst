"""
Agent Orchestrator - Multi-agent coordination using LangGraph
"""
from typing import Dict, List, Any, Optional, Callable, Literal
from datetime import datetime
import structlog

from app.agents.base import BaseAgent, AgentStatus
from app.agents.state import AgentState, create_initial_state, merge_states
from app.agents.registry import AgentRegistry

logger = structlog.get_logger()


class AgentNode:
    """Represents an agent node in the workflow graph."""
    
    def __init__(
        self,
        agent: BaseAgent,
        condition: Optional[Callable[[AgentState], bool]] = None,
        on_success: Optional[str] = None,
        on_failure: Optional[str] = None,
        on_review: Optional[str] = None
    ):
        self.agent = agent
        self.condition = condition  # Pre-condition to run this agent
        self.on_success = on_success  # Next node on success
        self.on_failure = on_failure  # Next node on failure
        self.on_review = on_review  # Next node when review is needed


class Orchestrator:
    """
    Multi-agent orchestrator for complex workflows.
    Manages agent execution order, state passing, and conditional routing.
    """
    
    def __init__(self, name: str = "orchestrator"):
        self.name = name
        self.nodes: Dict[str, AgentNode] = {}
        self.entry_point: Optional[str] = None
        self.logger = structlog.get_logger().bind(orchestrator=name)
    
    def add_node(
        self,
        name: str,
        agent: BaseAgent,
        condition: Optional[Callable[[AgentState], bool]] = None,
        on_success: Optional[str] = None,
        on_failure: Optional[str] = None,
        on_review: Optional[str] = None
    ) -> "Orchestrator":
        """Add an agent node to the workflow."""
        self.nodes[name] = AgentNode(
            agent=agent,
            condition=condition,
            on_success=on_success,
            on_failure=on_failure,
            on_review=on_review
        )
        return self
    
    def set_entry_point(self, name: str) -> "Orchestrator":
        """Set the starting node."""
        if name not in self.nodes:
            raise ValueError(f"Node '{name}' not found in graph")
        self.entry_point = name
        return self
    
    def add_edge(self, from_node: str, to_node: str) -> "Orchestrator":
        """Add an edge between nodes (default success path)."""
        if from_node in self.nodes:
            self.nodes[from_node].on_success = to_node
        return self
    
    def add_conditional_edge(
        self,
        from_node: str,
        condition: Callable[[AgentState], str]
    ) -> "Orchestrator":
        """Add a conditional edge that determines next node based on state."""
        # Store condition for dynamic routing
        if from_node in self.nodes:
            self.nodes[from_node]._dynamic_router = condition
        return self
    
    async def run(
        self,
        input_data: Dict[str, Any],
        organization_id: Optional[int] = None,
        user_id: Optional[int] = None,
        max_steps: int = 50
    ) -> AgentState:
        """Execute the workflow."""
        if not self.entry_point:
            raise ValueError("No entry point set for orchestrator")
        
        # Initialize state
        state = create_initial_state(
            input_data=input_data,
            organization_id=organization_id,
            user_id=user_id
        )
        
        state["agent_name"] = self.name
        current_node_name = self.entry_point
        step_count = 0
        
        self.logger.info(
            "orchestration_started",
            execution_id=state["execution_id"],
            entry_point=self.entry_point
        )
        
        try:
            while current_node_name and step_count < max_steps:
                step_count += 1
                node = self.nodes.get(current_node_name)
                
                if not node:
                    self.logger.error("node_not_found", node_name=current_node_name)
                    break
                
                # Check pre-condition
                if node.condition and not node.condition(state):
                    self.logger.info(
                        "node_condition_not_met",
                        node_name=current_node_name
                    )
                    current_node_name = self._get_next_node(node, state, skipped=True)
                    continue
                
                # Execute agent
                self.logger.info(
                    "executing_node",
                    node_name=current_node_name,
                    step=step_count
                )
                
                agent_state = await node.agent.run(
                    input_data=state["input_data"],
                    organization_id=organization_id,
                    user_id=user_id
                )
                
                # Merge agent state into orchestrator state
                state = merge_states(state, agent_state)
                state["intermediate_results"][current_node_name] = agent_state.get("output_data", {})
                
                # Determine next node
                current_node_name = self._get_next_node(node, state)
                
                # Check if we should stop
                if not state.get("should_continue", True):
                    self.logger.info(
                        "orchestration_stopped",
                        reason=state.get("exit_reason", "should_continue=False")
                    )
                    break
                
        except Exception as e:
            self.logger.error(
                "orchestration_error",
                error=str(e),
                step=step_count,
                current_node=current_node_name
            )
            state["status"] = AgentStatus.FAILED.value
            state["error"] = str(e)
            state["error_type"] = type(e).__name__
        
        # Finalize
        state["completed_at"] = datetime.utcnow().isoformat()
        
        if state["status"] != AgentStatus.FAILED.value:
            if state.get("requires_review"):
                state["status"] = AgentStatus.WAITING_FOR_APPROVAL.value
            else:
                state["status"] = AgentStatus.COMPLETED.value
        
        self.logger.info(
            "orchestration_completed",
            execution_id=state["execution_id"],
            status=state["status"],
            steps=step_count
        )
        
        return state
    
    def _get_next_node(
        self,
        node: AgentNode,
        state: AgentState,
        skipped: bool = False
    ) -> Optional[str]:
        """Determine the next node based on execution result."""
        # Check for dynamic router
        if hasattr(node, "_dynamic_router") and node._dynamic_router:
            return node._dynamic_router(state)
        
        # Check status-based routing
        status = state.get("status", "")
        
        if status == AgentStatus.FAILED.value and node.on_failure:
            return node.on_failure
        
        if state.get("requires_review") and node.on_review:
            return node.on_review
        
        return node.on_success


class SupervisorOrchestrator(Orchestrator):
    """
    Supervisor pattern orchestrator.
    A supervisor agent determines which worker agent to call next.
    """
    
    def __init__(self, supervisor_agent: BaseAgent, worker_agents: List[BaseAgent]):
        super().__init__(name="supervisor_orchestrator")
        self.supervisor = supervisor_agent
        self.workers = {agent.name: agent for agent in worker_agents}
    
    async def run(
        self,
        input_data: Dict[str, Any],
        organization_id: Optional[int] = None,
        user_id: Optional[int] = None,
        max_iterations: int = 10
    ) -> AgentState:
        """Run supervisor pattern workflow."""
        state = create_initial_state(
            input_data=input_data,
            organization_id=organization_id,
            user_id=user_id
        )
        
        state["agent_name"] = self.name
        
        self.logger.info(
            "supervisor_orchestration_started",
            execution_id=state["execution_id"]
        )
        
        for iteration in range(max_iterations):
            # Ask supervisor which agent to run next
            supervisor_state = await self.supervisor.run(
                input_data={
                    "current_state": state,
                    "available_workers": list(self.workers.keys()),
                    "iteration": iteration
                },
                organization_id=organization_id,
                user_id=user_id
            )
            
            # Get supervisor decision
            next_worker = supervisor_state.get("output_data", {}).get("next_worker")
            
            if next_worker == "FINISH" or not next_worker:
                self.logger.info(
                    "supervisor_decided_finish",
                    iteration=iteration
                )
                break
            
            if next_worker not in self.workers:
                self.logger.warning(
                    "unknown_worker_requested",
                    worker=next_worker
                )
                continue
            
            # Run the selected worker
            worker = self.workers[next_worker]
            worker_state = await worker.run(
                input_data=state["input_data"],
                organization_id=organization_id,
                user_id=user_id
            )
            
            # Merge worker results
            state = merge_states(state, worker_state)
            state["intermediate_results"][f"iteration_{iteration}_{next_worker}"] = (
                worker_state.get("output_data", {})
            )
        
        state["completed_at"] = datetime.utcnow().isoformat()
        state["status"] = AgentStatus.COMPLETED.value
        
        return state


def create_linear_workflow(agents: List[BaseAgent]) -> Orchestrator:
    """Helper to create a simple linear workflow."""
    orchestrator = Orchestrator(name="linear_workflow")
    
    for i, agent in enumerate(agents):
        next_agent = agents[i + 1].name if i + 1 < len(agents) else None
        orchestrator.add_node(
            name=agent.name,
            agent=agent,
            on_success=next_agent
        )
    
    if agents:
        orchestrator.set_entry_point(agents[0].name)
    
    return orchestrator
