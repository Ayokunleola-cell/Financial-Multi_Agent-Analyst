"""
Agent Version Control System
Git-like version control for agent configurations and workflows.
"""
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import hashlib
import json
import uuid
import copy
import structlog

logger = structlog.get_logger()


class VersionStatus(str, Enum):
    """Version status."""
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"
    DEPRECATED = "deprecated"


class ChangeType(str, Enum):
    """Type of change in a version."""
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    RENAME = "rename"
    REVERT = "revert"


@dataclass
class VersionChange:
    """Individual change in a version."""
    path: str  # JSON path to changed element
    change_type: ChangeType
    old_value: Optional[Any] = None
    new_value: Optional[Any] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "path": self.path,
            "change_type": self.change_type.value,
            "old_value": self.old_value,
            "new_value": self.new_value,
        }


@dataclass
class AgentVersion:
    """A version snapshot of an agent."""
    id: str
    agent_id: str
    version_number: str  # semver format: major.minor.patch
    status: VersionStatus
    
    # Content
    workflow: Dict[str, Any]
    config: Dict[str, Any]
    
    # Metadata
    message: str = ""
    changes: List[VersionChange] = field(default_factory=list)
    parent_version: Optional[str] = None
    
    # Author
    author_id: Optional[str] = None
    author_email: Optional[str] = None
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    published_at: Optional[datetime] = None
    
    # Integrity
    checksum: Optional[str] = None
    
    def __post_init__(self):
        if not self.checksum:
            self.checksum = self._calculate_checksum()
    
    def _calculate_checksum(self) -> str:
        """Calculate content checksum."""
        content = json.dumps({
            "workflow": self.workflow,
            "config": self.config,
        }, sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "agent_id": self.agent_id,
            "version_number": self.version_number,
            "status": self.status.value,
            "workflow": self.workflow,
            "config": self.config,
            "message": self.message,
            "changes": [c.to_dict() for c in self.changes],
            "parent_version": self.parent_version,
            "author_id": self.author_id,
            "author_email": self.author_email,
            "created_at": self.created_at.isoformat(),
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "checksum": self.checksum,
        }


@dataclass
class CustomAgent:
    """A custom agent built by users."""
    id: str
    name: str
    description: str
    
    # Ownership
    tenant_id: str
    created_by: str
    
    # Template
    template_id: Optional[str] = None
    
    # Current state
    current_version: Optional[str] = None
    published_version: Optional[str] = None
    
    # Status
    is_active: bool = True
    is_published: bool = False
    
    # Settings
    settings: Dict[str, Any] = field(default_factory=dict)
    
    # Metadata
    tags: List[str] = field(default_factory=list)
    icon: str = "bot"
    color: str = "#6366f1"
    
    # Stats
    execution_count: int = 0
    success_count: int = 0
    error_count: int = 0
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "tenant_id": self.tenant_id,
            "created_by": self.created_by,
            "template_id": self.template_id,
            "current_version": self.current_version,
            "published_version": self.published_version,
            "is_active": self.is_active,
            "is_published": self.is_published,
            "settings": self.settings,
            "tags": self.tags,
            "icon": self.icon,
            "color": self.color,
            "execution_count": self.execution_count,
            "success_count": self.success_count,
            "error_rate": (self.error_count / self.execution_count * 100) if self.execution_count > 0 else 0,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


def parse_version(version: str) -> tuple:
    """Parse semver version string."""
    parts = version.split(".")
    return tuple(int(p) for p in parts)


def increment_version(version: str, level: str = "patch") -> str:
    """Increment version number."""
    major, minor, patch = parse_version(version)
    
    if level == "major":
        return f"{major + 1}.0.0"
    elif level == "minor":
        return f"{major}.{minor + 1}.0"
    else:  # patch
        return f"{major}.{minor}.{patch + 1}"


def diff_objects(old: Dict, new: Dict, path: str = "") -> List[VersionChange]:
    """Calculate differences between two objects."""
    changes = []
    
    all_keys = set(old.keys()) | set(new.keys())
    
    for key in all_keys:
        current_path = f"{path}.{key}" if path else key
        
        if key not in old:
            changes.append(VersionChange(
                path=current_path,
                change_type=ChangeType.CREATE,
                new_value=new[key],
            ))
        elif key not in new:
            changes.append(VersionChange(
                path=current_path,
                change_type=ChangeType.DELETE,
                old_value=old[key],
            ))
        elif old[key] != new[key]:
            if isinstance(old[key], dict) and isinstance(new[key], dict):
                changes.extend(diff_objects(old[key], new[key], current_path))
            else:
                changes.append(VersionChange(
                    path=current_path,
                    change_type=ChangeType.UPDATE,
                    old_value=old[key],
                    new_value=new[key],
                ))
    
    return changes


class AgentVersionControl:
    """
    Version control system for agents.
    
    Provides:
    - Version history tracking
    - Diff and comparison
    - Rollback capabilities
    - Branch-like drafts
    """
    
    def __init__(self):
        self._agents: Dict[str, CustomAgent] = {}
        self._versions: Dict[str, AgentVersion] = {}
        self._agent_versions: Dict[str, List[str]] = {}  # agent_id -> version_ids
        self.logger = structlog.get_logger()
    
    def create_agent(
        self,
        name: str,
        description: str,
        tenant_id: str,
        created_by: str,
        template_id: Optional[str] = None,
        initial_workflow: Optional[Dict] = None,
        initial_config: Optional[Dict] = None,
    ) -> CustomAgent:
        """Create a new custom agent."""
        agent_id = f"agent-{uuid.uuid4().hex[:12]}"
        
        agent = CustomAgent(
            id=agent_id,
            name=name,
            description=description,
            tenant_id=tenant_id,
            created_by=created_by,
            template_id=template_id,
        )
        
        self._agents[agent_id] = agent
        self._agent_versions[agent_id] = []
        
        # Create initial version
        if initial_workflow:
            version = self.create_version(
                agent_id=agent_id,
                workflow=initial_workflow,
                config=initial_config or {},
                message="Initial version",
                author_id=created_by,
            )
            agent.current_version = version.id
        
        self.logger.info(
            "agent_created",
            agent_id=agent_id,
            name=name,
            tenant_id=tenant_id
        )
        
        return agent
    
    def get_agent(self, agent_id: str) -> Optional[CustomAgent]:
        """Get agent by ID."""
        return self._agents.get(agent_id)
    
    def list_agents(
        self,
        tenant_id: str,
        include_inactive: bool = False,
    ) -> List[CustomAgent]:
        """List agents for a tenant."""
        agents = [
            a for a in self._agents.values()
            if a.tenant_id == tenant_id
        ]
        
        if not include_inactive:
            agents = [a for a in agents if a.is_active]
        
        return sorted(agents, key=lambda a: a.updated_at, reverse=True)
    
    def create_version(
        self,
        agent_id: str,
        workflow: Dict[str, Any],
        config: Dict[str, Any],
        message: str = "",
        author_id: Optional[str] = None,
        author_email: Optional[str] = None,
        increment_level: str = "patch",
    ) -> AgentVersion:
        """Create a new version of an agent."""
        agent = self._agents.get(agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")
        
        # Calculate version number
        versions = self._agent_versions.get(agent_id, [])
        if versions:
            latest = self._versions[versions[-1]]
            version_number = increment_version(latest.version_number, increment_level)
            parent_version = latest.id
            
            # Calculate changes
            changes = diff_objects(
                {"workflow": latest.workflow, "config": latest.config},
                {"workflow": workflow, "config": config}
            )
        else:
            version_number = "1.0.0"
            parent_version = None
            changes = [VersionChange(
                path="",
                change_type=ChangeType.CREATE,
                new_value={"workflow": workflow, "config": config},
            )]
        
        version = AgentVersion(
            id=f"ver-{uuid.uuid4().hex[:12]}",
            agent_id=agent_id,
            version_number=version_number,
            status=VersionStatus.DRAFT,
            workflow=copy.deepcopy(workflow),
            config=copy.deepcopy(config),
            message=message,
            changes=changes,
            parent_version=parent_version,
            author_id=author_id,
            author_email=author_email,
        )
        
        self._versions[version.id] = version
        self._agent_versions[agent_id].append(version.id)
        
        # Update agent
        agent.current_version = version.id
        agent.updated_at = datetime.utcnow()
        
        self.logger.info(
            "version_created",
            agent_id=agent_id,
            version_id=version.id,
            version_number=version_number
        )
        
        return version
    
    def get_version(self, version_id: str) -> Optional[AgentVersion]:
        """Get version by ID."""
        return self._versions.get(version_id)
    
    def get_current_version(self, agent_id: str) -> Optional[AgentVersion]:
        """Get current version of an agent."""
        agent = self._agents.get(agent_id)
        if agent and agent.current_version:
            return self._versions.get(agent.current_version)
        return None
    
    def get_published_version(self, agent_id: str) -> Optional[AgentVersion]:
        """Get published version of an agent."""
        agent = self._agents.get(agent_id)
        if agent and agent.published_version:
            return self._versions.get(agent.published_version)
        return None
    
    def list_versions(
        self,
        agent_id: str,
        status: Optional[VersionStatus] = None,
        limit: int = 50,
    ) -> List[AgentVersion]:
        """List versions for an agent."""
        version_ids = self._agent_versions.get(agent_id, [])
        versions = [self._versions[vid] for vid in version_ids if vid in self._versions]
        
        if status:
            versions = [v for v in versions if v.status == status]
        
        # Sort by creation date descending
        versions = sorted(versions, key=lambda v: v.created_at, reverse=True)
        
        return versions[:limit]
    
    def publish_version(
        self,
        version_id: str,
        author_id: Optional[str] = None,
    ) -> AgentVersion:
        """Publish a version."""
        version = self._versions.get(version_id)
        if not version:
            raise ValueError(f"Version {version_id} not found")
        
        # Update version status
        version.status = VersionStatus.PUBLISHED
        version.published_at = datetime.utcnow()
        
        # Archive previously published version
        agent = self._agents.get(version.agent_id)
        if agent and agent.published_version:
            old_published = self._versions.get(agent.published_version)
            if old_published:
                old_published.status = VersionStatus.ARCHIVED
        
        # Update agent
        if agent:
            agent.published_version = version_id
            agent.is_published = True
            agent.updated_at = datetime.utcnow()
        
        self.logger.info(
            "version_published",
            version_id=version_id,
            agent_id=version.agent_id,
            version_number=version.version_number
        )
        
        return version
    
    def revert_to_version(
        self,
        agent_id: str,
        target_version_id: str,
        message: Optional[str] = None,
        author_id: Optional[str] = None,
    ) -> AgentVersion:
        """Revert agent to a previous version."""
        target = self._versions.get(target_version_id)
        if not target:
            raise ValueError(f"Version {target_version_id} not found")
        
        if target.agent_id != agent_id:
            raise ValueError("Version does not belong to this agent")
        
        # Create new version with old content
        new_version = self.create_version(
            agent_id=agent_id,
            workflow=target.workflow,
            config=target.config,
            message=message or f"Reverted to {target.version_number}",
            author_id=author_id,
        )
        
        # Mark as revert
        new_version.changes = [VersionChange(
            path="",
            change_type=ChangeType.REVERT,
            old_value=target_version_id,
            new_value=new_version.id,
        )]
        
        self.logger.info(
            "version_reverted",
            agent_id=agent_id,
            from_version=target.version_number,
            to_version=new_version.version_number
        )
        
        return new_version
    
    def compare_versions(
        self,
        version_id_a: str,
        version_id_b: str,
    ) -> Dict[str, Any]:
        """Compare two versions."""
        version_a = self._versions.get(version_id_a)
        version_b = self._versions.get(version_id_b)
        
        if not version_a or not version_b:
            raise ValueError("One or both versions not found")
        
        changes = diff_objects(
            {"workflow": version_a.workflow, "config": version_a.config},
            {"workflow": version_b.workflow, "config": version_b.config}
        )
        
        return {
            "version_a": {
                "id": version_a.id,
                "version_number": version_a.version_number,
                "created_at": version_a.created_at.isoformat(),
            },
            "version_b": {
                "id": version_b.id,
                "version_number": version_b.version_number,
                "created_at": version_b.created_at.isoformat(),
            },
            "changes": [c.to_dict() for c in changes],
            "change_count": len(changes),
        }
    
    def delete_agent(self, agent_id: str, hard_delete: bool = False) -> bool:
        """Delete an agent."""
        agent = self._agents.get(agent_id)
        if not agent:
            return False
        
        if hard_delete:
            # Remove all versions
            for version_id in self._agent_versions.get(agent_id, []):
                if version_id in self._versions:
                    del self._versions[version_id]
            
            if agent_id in self._agent_versions:
                del self._agent_versions[agent_id]
            
            del self._agents[agent_id]
        else:
            # Soft delete
            agent.is_active = False
            agent.updated_at = datetime.utcnow()
        
        self.logger.info(
            "agent_deleted",
            agent_id=agent_id,
            hard_delete=hard_delete
        )
        
        return True
    
    def update_agent_metadata(
        self,
        agent_id: str,
        **updates
    ) -> Optional[CustomAgent]:
        """Update agent metadata."""
        agent = self._agents.get(agent_id)
        if not agent:
            return None
        
        allowed_fields = ['name', 'description', 'tags', 'icon', 'color', 'settings']
        
        for field_name, value in updates.items():
            if field_name in allowed_fields:
                setattr(agent, field_name, value)
        
        agent.updated_at = datetime.utcnow()
        
        return agent
    
    def record_execution(
        self,
        agent_id: str,
        success: bool,
    ):
        """Record an agent execution."""
        agent = self._agents.get(agent_id)
        if agent:
            agent.execution_count += 1
            if success:
                agent.success_count += 1
            else:
                agent.error_count += 1


# Global version control instance
_version_control: Optional[AgentVersionControl] = None


def get_version_control() -> AgentVersionControl:
    """Get the global version control instance."""
    global _version_control
    if _version_control is None:
        _version_control = AgentVersionControl()
    return _version_control
