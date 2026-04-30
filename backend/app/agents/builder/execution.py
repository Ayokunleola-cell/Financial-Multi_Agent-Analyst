"""
Workflow Execution Engine
Runtime engine for executing agent workflows.
"""
from typing import Dict, Any, Optional, List, Callable, Awaitable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import asyncio
import uuid
import copy
import structlog

logger = structlog.get_logger()


class ExecutionStatus(str, Enum):
    """Workflow execution status."""
    PENDING = "pending"
    RUNNING = "running"
    WAITING = "waiting"  # Waiting for human input
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class NodeExecutionStatus(str, Enum):
    """Individual node execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class NodeExecutionResult:
    """Result of executing a single node."""
    node_id: str
    status: NodeExecutionStatus
    output: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "status": self.status.value,
            "output": self.output,
            "error": self.error,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_ms": self.duration_ms,
        }


@dataclass
class ExecutionContext:
    """Context for workflow execution."""
    execution_id: str
    agent_id: str
    version_id: str
    
    # Input data
    trigger_data: Dict[str, Any] = field(default_factory=dict)
    
    # Variables
    variables: Dict[str, Any] = field(default_factory=dict)
    
    # Node outputs (node_id -> output)
    node_outputs: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    
    # Metadata
    tenant_id: Optional[str] = None
    user_id: Optional[str] = None
    
    def get_variable(self, name: str, default: Any = None) -> Any:
        """Get a variable value."""
        return self.variables.get(name, default)
    
    def set_variable(self, name: str, value: Any):
        """Set a variable value."""
        self.variables[name] = value
    
    def get_node_output(self, node_id: str) -> Dict[str, Any]:
        """Get output from a specific node."""
        return self.node_outputs.get(node_id, {})


@dataclass
class WorkflowExecution:
    """A workflow execution instance."""
    id: str
    agent_id: str
    version_id: str
    status: ExecutionStatus
    
    # Workflow definition
    workflow: Dict[str, Any]
    
    # Context
    context: ExecutionContext
    
    # Results
    node_results: List[NodeExecutionResult] = field(default_factory=list)
    final_output: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    
    # Timing
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    
    # Human-in-loop
    waiting_for_node: Optional[str] = None
    waiting_since: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "agent_id": self.agent_id,
            "version_id": self.version_id,
            "status": self.status.value,
            "node_results": [r.to_dict() for r in self.node_results],
            "final_output": self.final_output,
            "error": self.error,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "waiting_for_node": self.waiting_for_node,
            "duration_seconds": (
                (self.completed_at or datetime.utcnow()) - self.started_at
            ).total_seconds(),
        }


# Node handler type
NodeHandler = Callable[[Dict[str, Any], ExecutionContext], Awaitable[Dict[str, Any]]]


class WorkflowEngine:
    """
    Workflow execution engine.
    
    Executes agent workflows by:
    1. Parsing workflow definition
    2. Determining execution order
    3. Executing nodes with handlers
    4. Managing state and context
    5. Handling conditions and loops
    """
    
    def __init__(self):
        self._handlers: Dict[str, NodeHandler] = {}
        self._executions: Dict[str, WorkflowExecution] = {}
        self.logger = structlog.get_logger()
        
        # Register built-in handlers
        self._register_builtin_handlers()
    
    def _register_builtin_handlers(self):
        """Register built-in node handlers."""
        
        async def trigger_handler(node: Dict, ctx: ExecutionContext) -> Dict:
            """Handle trigger nodes - just pass through trigger data."""
            return {"data": ctx.trigger_data}
        
        async def action_handler(node: Dict, ctx: ExecutionContext) -> Dict:
            """Handle action nodes."""
            config = node.get("config", {})
            action = config.get("action", "default")
            
            # Simulate action execution
            self.logger.info("action_executed", action=action, node_id=node["id"])
            
            return {"action": action, "success": True}
        
        async def condition_handler(node: Dict, ctx: ExecutionContext) -> Dict:
            """Handle condition nodes - evaluate and return branch."""
            config = node.get("config", {})
            condition = config.get("condition", "true")
            
            # Simple condition evaluation
            # In production, use a proper expression evaluator
            result = self._evaluate_condition(condition, ctx)
            
            return {"result": result, "branch": "true" if result else "false"}
        
        async def ai_handler(node: Dict, ctx: ExecutionContext) -> Dict:
            """Handle AI nodes."""
            config = node.get("config", {})
            model = config.get("model", "gpt-4")
            
            # Simulate AI processing
            self.logger.info("ai_processing", model=model, node_id=node["id"])
            await asyncio.sleep(0.5)  # Simulate API call
            
            return {
                "model": model,
                "result": "AI processing completed",
                "confidence": 0.95,
            }
        
        async def integration_handler(node: Dict, ctx: ExecutionContext) -> Dict:
            """Handle integration nodes."""
            config = node.get("config", {})
            integration = config.get("integration", "default")
            action = config.get("action", "default")
            
            self.logger.info(
                "integration_called",
                integration=integration,
                action=action,
                node_id=node["id"]
            )
            
            return {
                "integration": integration,
                "action": action,
                "success": True,
            }
        
        async def transform_handler(node: Dict, ctx: ExecutionContext) -> Dict:
            """Handle transform nodes."""
            config = node.get("config", {})
            
            # Get input from previous node
            inputs = node.get("inputs", [])
            if inputs:
                input_data = ctx.get_node_output(inputs[0])
            else:
                input_data = {}
            
            # Apply transformation (simplified)
            return {"transformed": True, "input": input_data}
        
        async def notification_handler(node: Dict, ctx: ExecutionContext) -> Dict:
            """Handle notification nodes."""
            config = node.get("config", {})
            channels = config.get("channels", [])
            
            self.logger.info(
                "notification_sent",
                channels=channels,
                node_id=node["id"]
            )
            
            return {"sent": True, "channels": channels}
        
        async def delay_handler(node: Dict, ctx: ExecutionContext) -> Dict:
            """Handle delay nodes."""
            config = node.get("config", {})
            duration = config.get("duration_seconds", 1)
            
            await asyncio.sleep(min(duration, 10))  # Cap at 10 seconds for safety
            
            return {"delayed": True, "duration": duration}
        
        async def human_review_handler(node: Dict, ctx: ExecutionContext) -> Dict:
            """Handle human review nodes - returns waiting status."""
            # This is a special case - execution pauses here
            return {"status": "waiting", "requires_input": True}
        
        async def loop_handler(node: Dict, ctx: ExecutionContext) -> Dict:
            """Handle loop nodes."""
            config = node.get("config", {})
            items = config.get("items", [])
            
            return {"items": items, "index": 0, "completed": len(items) == 0}
        
        # Register handlers
        self._handlers["trigger"] = trigger_handler
        self._handlers["action"] = action_handler
        self._handlers["condition"] = condition_handler
        self._handlers["ai"] = ai_handler
        self._handlers["integration"] = integration_handler
        self._handlers["transform"] = transform_handler
        self._handlers["notification"] = notification_handler
        self._handlers["delay"] = delay_handler
        self._handlers["human_review"] = human_review_handler
        self._handlers["loop"] = loop_handler
    
    def _evaluate_condition(self, condition: str, ctx: ExecutionContext) -> bool:
        """Evaluate a condition expression."""
        try:
            # Very simplified condition evaluation
            # In production, use a proper expression parser
            if not condition or condition.lower() == "true":
                return True
            if condition.lower() == "false":
                return False
            
            # Simple variable substitution
            for var_name, var_value in ctx.variables.items():
                condition = condition.replace(f"{{{{{var_name}}}}}", str(var_value))
            
            # Basic comparisons
            if ">" in condition:
                parts = condition.split(">")
                if len(parts) == 2:
                    try:
                        left = float(parts[0].strip())
                        right = float(parts[1].strip())
                        return left > right
                    except ValueError:
                        pass
            
            if "<" in condition:
                parts = condition.split("<")
                if len(parts) == 2:
                    try:
                        left = float(parts[0].strip())
                        right = float(parts[1].strip())
                        return left < right
                    except ValueError:
                        pass
            
            return True
        except Exception as e:
            self.logger.error("condition_evaluation_error", error=str(e))
            return True
    
    def register_handler(self, node_type: str, handler: NodeHandler):
        """Register a custom node handler."""
        self._handlers[node_type] = handler
    
    def _parse_workflow(self, workflow: Dict) -> tuple:
        """Parse workflow into nodes and edges."""
        nodes = {n["id"]: n for n in workflow.get("nodes", [])}
        edges = workflow.get("edges", [])
        
        # Build adjacency list
        adjacency: Dict[str, List[str]] = {node_id: [] for node_id in nodes}
        for edge in edges:
            source = edge.get("source")
            target = edge.get("target")
            if source in adjacency:
                adjacency[source].append(target)
        
        return nodes, edges, adjacency
    
    def _find_trigger_nodes(self, nodes: Dict) -> List[str]:
        """Find trigger nodes (entry points)."""
        return [
            node_id for node_id, node in nodes.items()
            if node.get("type") == "trigger" or node.get("data", {}).get("nodeType") == "trigger"
        ]
    
    def _get_node_type(self, node: Dict) -> str:
        """Get node type from node data."""
        return node.get("type") or node.get("data", {}).get("nodeType", "action")
    
    async def execute(
        self,
        agent_id: str,
        version_id: str,
        workflow: Dict,
        trigger_data: Dict[str, Any] = None,
        variables: Dict[str, Any] = None,
        tenant_id: Optional[str] = None,
        user_id: Optional[str] = None,
        timeout_seconds: int = 300,
    ) -> WorkflowExecution:
        """Execute a workflow."""
        execution_id = f"exec-{uuid.uuid4().hex[:12]}"
        
        # Create context
        context = ExecutionContext(
            execution_id=execution_id,
            agent_id=agent_id,
            version_id=version_id,
            trigger_data=trigger_data or {},
            variables=variables or {},
            tenant_id=tenant_id,
            user_id=user_id,
        )
        
        # Create execution
        execution = WorkflowExecution(
            id=execution_id,
            agent_id=agent_id,
            version_id=version_id,
            status=ExecutionStatus.RUNNING,
            workflow=workflow,
            context=context,
        )
        
        self._executions[execution_id] = execution
        
        self.logger.info(
            "workflow_execution_started",
            execution_id=execution_id,
            agent_id=agent_id
        )
        
        try:
            # Parse workflow
            nodes, edges, adjacency = self._parse_workflow(workflow)
            
            # Find entry points
            trigger_nodes = self._find_trigger_nodes(nodes)
            
            if not trigger_nodes:
                raise ValueError("No trigger nodes found in workflow")
            
            # Execute with timeout
            async with asyncio.timeout(timeout_seconds):
                # Start from trigger nodes
                for trigger_id in trigger_nodes:
                    await self._execute_node(trigger_id, nodes, adjacency, execution)
            
            # Mark as completed
            execution.status = ExecutionStatus.COMPLETED
            execution.completed_at = datetime.utcnow()
            
            self.logger.info(
                "workflow_execution_completed",
                execution_id=execution_id,
                duration_seconds=(execution.completed_at - execution.started_at).total_seconds()
            )
        
        except asyncio.TimeoutError:
            execution.status = ExecutionStatus.TIMEOUT
            execution.error = f"Execution timed out after {timeout_seconds} seconds"
            execution.completed_at = datetime.utcnow()
            
            self.logger.error(
                "workflow_execution_timeout",
                execution_id=execution_id
            )
        
        except Exception as e:
            execution.status = ExecutionStatus.FAILED
            execution.error = str(e)
            execution.completed_at = datetime.utcnow()
            
            self.logger.error(
                "workflow_execution_failed",
                execution_id=execution_id,
                error=str(e)
            )
        
        return execution
    
    async def _execute_node(
        self,
        node_id: str,
        nodes: Dict,
        adjacency: Dict[str, List[str]],
        execution: WorkflowExecution,
    ):
        """Execute a single node and continue to next nodes."""
        node = nodes.get(node_id)
        if not node:
            return
        
        # Get node type
        node_type = self._get_node_type(node)
        
        # Get handler
        handler = self._handlers.get(node_type)
        if not handler:
            self.logger.warning(f"No handler for node type: {node_type}")
            handler = self._handlers.get("action")  # Fallback
        
        # Create result
        result = NodeExecutionResult(
            node_id=node_id,
            status=NodeExecutionStatus.RUNNING,
            started_at=datetime.utcnow(),
        )
        
        try:
            # Execute handler
            output = await handler(node.get("data", node), execution.context)
            
            # Check for human-in-loop
            if output.get("requires_input"):
                execution.status = ExecutionStatus.WAITING
                execution.waiting_for_node = node_id
                execution.waiting_since = datetime.utcnow()
                result.status = NodeExecutionStatus.COMPLETED
                result.output = output
                result.completed_at = datetime.utcnow()
                result.duration_ms = int((result.completed_at - result.started_at).total_seconds() * 1000)
                execution.node_results.append(result)
                return  # Stop execution here
            
            # Store output
            result.status = NodeExecutionStatus.COMPLETED
            result.output = output
            result.completed_at = datetime.utcnow()
            result.duration_ms = int((result.completed_at - result.started_at).total_seconds() * 1000)
            
            # Save to context
            execution.context.node_outputs[node_id] = output
        
        except Exception as e:
            result.status = NodeExecutionStatus.FAILED
            result.error = str(e)
            result.completed_at = datetime.utcnow()
            result.duration_ms = int((result.completed_at - result.started_at).total_seconds() * 1000)
            
            self.logger.error(
                "node_execution_failed",
                node_id=node_id,
                error=str(e)
            )
        
        execution.node_results.append(result)
        
        # Continue to next nodes
        if result.status == NodeExecutionStatus.COMPLETED:
            next_nodes = adjacency.get(node_id, [])
            
            # For condition nodes, filter based on result
            if node_type == "condition":
                branch = result.output.get("branch", "true")
                # In a real implementation, we'd look at edge labels/conditions
                # For now, just continue to all next nodes
            
            # Execute next nodes
            for next_id in next_nodes:
                await self._execute_node(next_id, nodes, adjacency, execution)
    
    def get_execution(self, execution_id: str) -> Optional[WorkflowExecution]:
        """Get an execution by ID."""
        return self._executions.get(execution_id)
    
    def list_executions(
        self,
        agent_id: Optional[str] = None,
        status: Optional[ExecutionStatus] = None,
        limit: int = 50,
    ) -> List[WorkflowExecution]:
        """List executions with filters."""
        executions = list(self._executions.values())
        
        if agent_id:
            executions = [e for e in executions if e.agent_id == agent_id]
        
        if status:
            executions = [e for e in executions if e.status == status]
        
        # Sort by start time descending
        executions = sorted(executions, key=lambda e: e.started_at, reverse=True)
        
        return executions[:limit]
    
    async def resume_execution(
        self,
        execution_id: str,
        node_id: str,
        input_data: Dict[str, Any],
    ) -> WorkflowExecution:
        """Resume a waiting execution with human input."""
        execution = self._executions.get(execution_id)
        
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")
        
        if execution.status != ExecutionStatus.WAITING:
            raise ValueError(f"Execution {execution_id} is not waiting")
        
        if execution.waiting_for_node != node_id:
            raise ValueError(f"Execution is waiting for node {execution.waiting_for_node}, not {node_id}")
        
        # Store human input
        execution.context.variables["human_input"] = input_data
        execution.context.node_outputs[node_id] = {"human_input": input_data}
        
        # Resume execution
        execution.status = ExecutionStatus.RUNNING
        execution.waiting_for_node = None
        execution.waiting_since = None
        
        # Parse workflow and continue from next nodes
        nodes, edges, adjacency = self._parse_workflow(execution.workflow)
        
        # Continue from next nodes
        next_nodes = adjacency.get(node_id, [])
        for next_id in next_nodes:
            await self._execute_node(next_id, nodes, adjacency, execution)
        
        # Check if we're waiting again or completed
        if execution.status != ExecutionStatus.WAITING:
            execution.status = ExecutionStatus.COMPLETED
            execution.completed_at = datetime.utcnow()
        
        return execution
    
    def cancel_execution(self, execution_id: str) -> bool:
        """Cancel a running execution."""
        execution = self._executions.get(execution_id)
        
        if not execution:
            return False
        
        if execution.status in [ExecutionStatus.COMPLETED, ExecutionStatus.FAILED]:
            return False
        
        execution.status = ExecutionStatus.CANCELLED
        execution.completed_at = datetime.utcnow()
        
        self.logger.info("workflow_execution_cancelled", execution_id=execution_id)
        
        return True


# Global engine instance
_workflow_engine: Optional[WorkflowEngine] = None


def get_workflow_engine() -> WorkflowEngine:
    """Get the global workflow engine instance."""
    global _workflow_engine
    if _workflow_engine is None:
        _workflow_engine = WorkflowEngine()
    return _workflow_engine
