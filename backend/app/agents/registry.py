"""
Agent Registry - Central registry for agent discovery and management
"""
from typing import Dict, List, Optional, Type
from app.agents.base import BaseAgent, AgentCapability
import structlog

logger = structlog.get_logger()


class AgentRegistry:
    """
    Central registry for all agents.
    Enables dynamic agent discovery and routing.
    """
    
    _instance: Optional["AgentRegistry"] = None
    _agents: Dict[str, Type[BaseAgent]] = {}
    _instances: Dict[str, BaseAgent] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    @classmethod
    def register(cls, agent_class: Type[BaseAgent]) -> Type[BaseAgent]:
        """
        Decorator to register an agent class.
        
        Usage:
            @AgentRegistry.register
            class MyAgent(BaseAgent):
                ...
        """
        agent_name = agent_class.__name__
        cls._agents[agent_name] = agent_class
        logger.info("agent_registered", agent_name=agent_name)
        return agent_class
    
    @classmethod
    def register_by_name(cls, name: str, agent_class: Type[BaseAgent]):
        """Register an agent with a custom name."""
        cls._agents[name] = agent_class
        logger.info("agent_registered", agent_name=name)
    
    @classmethod
    def get_agent_class(cls, name: str) -> Optional[Type[BaseAgent]]:
        """Get an agent class by name."""
        return cls._agents.get(name)
    
    @classmethod
    def get_agent(cls, name: str, **kwargs) -> Optional[BaseAgent]:
        """
        Get or create an agent instance by name.
        Uses singleton pattern for reusability.
        """
        if name not in cls._instances:
            agent_class = cls._agents.get(name)
            if agent_class:
                cls._instances[name] = agent_class(**kwargs)
            else:
                logger.warning("agent_not_found", agent_name=name)
                return None
        return cls._instances[name]
    
    @classmethod
    def create_agent(cls, name: str, **kwargs) -> Optional[BaseAgent]:
        """Create a new agent instance (not cached)."""
        agent_class = cls._agents.get(name)
        if agent_class:
            return agent_class(**kwargs)
        return None
    
    @classmethod
    def list_agents(cls) -> List[str]:
        """List all registered agent names."""
        return list(cls._agents.keys())
    
    @classmethod
    def get_agents_by_capability(cls, capability: AgentCapability) -> List[str]:
        """Get all agents that have a specific capability."""
        matching_agents = []
        for name, agent_class in cls._agents.items():
            # Create temporary instance to check capabilities
            try:
                temp_agent = agent_class(name=name)
                if temp_agent.has_capability(capability):
                    matching_agents.append(name)
            except Exception:
                pass
        return matching_agents
    
    @classmethod
    def get_agent_info(cls, name: str) -> Optional[Dict]:
        """Get agent metadata."""
        agent_class = cls._agents.get(name)
        if not agent_class:
            return None
        
        try:
            temp_agent = agent_class(name=name)
            return {
                "name": name,
                "class": agent_class.__name__,
                "version": getattr(temp_agent, "version", "1.0.0"),
                "capabilities": [c.value for c in getattr(temp_agent, "capabilities", [])],
                "docstring": agent_class.__doc__
            }
        except Exception as e:
            return {"name": name, "error": str(e)}
    
    @classmethod
    def clear(cls):
        """Clear all registered agents (for testing)."""
        cls._agents.clear()
        cls._instances.clear()


# Convenience function
def register_agent(agent_class: Type[BaseAgent]) -> Type[BaseAgent]:
    """Decorator to register an agent."""
    return AgentRegistry.register(agent_class)
