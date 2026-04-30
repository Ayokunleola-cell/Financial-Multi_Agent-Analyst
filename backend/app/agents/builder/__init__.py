"""
Agent Builder Package
Visual agent customization platform with templates and version control.
"""
from app.agents.builder.templates import (
    TemplateCategory,
    TemplateDifficulty,
    NodeType,
    TriggerType,
    NodeConfig,
    EdgeConfig,
    WorkflowDefinition,
    AgentTemplate,
    TemplateLibrary,
    get_template_library,
    get_all_templates,
)

from app.agents.builder.version_control import (
    VersionStatus,
    ChangeType,
    VersionChange,
    AgentVersion,
    CustomAgent,
    AgentVersionControl,
    get_version_control,
    diff_objects,
    increment_version,
)

from app.agents.builder.execution import (
    ExecutionStatus,
    NodeExecutionStatus,
    NodeExecutionResult,
    ExecutionContext,
    WorkflowExecution,
    WorkflowEngine,
    get_workflow_engine,
)

__all__ = [
    # Template types
    "TemplateCategory",
    "TemplateDifficulty",
    "NodeType",
    "TriggerType",
    # Workflow components
    "NodeConfig",
    "EdgeConfig",
    "WorkflowDefinition",
    "AgentTemplate",
    # Template library
    "TemplateLibrary",
    "get_template_library",
    "get_all_templates",
    # Version control types
    "VersionStatus",
    "ChangeType",
    "VersionChange",
    "AgentVersion",
    "CustomAgent",
    # Version control
    "AgentVersionControl",
    "get_version_control",
    "diff_objects",
    "increment_version",
    # Execution engine
    "ExecutionStatus",
    "NodeExecutionStatus",
    "NodeExecutionResult",
    "ExecutionContext",
    "WorkflowExecution",
    "WorkflowEngine",
    "get_workflow_engine",
]

