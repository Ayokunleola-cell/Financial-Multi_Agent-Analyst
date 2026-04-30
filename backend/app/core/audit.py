"""
Immutable Audit Logging System
Enterprise-grade audit logging for compliance (SOC 2, GDPR, HIPAA).
"""
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import hashlib
import json
import uuid
import structlog
from contextvars import ContextVar

logger = structlog.get_logger()

# Context variables for request info
_request_ip: ContextVar[Optional[str]] = ContextVar('request_ip', default=None)
_request_user_agent: ContextVar[Optional[str]] = ContextVar('request_user_agent', default=None)
_request_id: ContextVar[Optional[str]] = ContextVar('request_id', default=None)


class AuditAction(str, Enum):
    """Audit action types."""
    
    # Authentication
    LOGIN = "auth.login"
    LOGOUT = "auth.logout"
    LOGIN_FAILED = "auth.login_failed"
    PASSWORD_CHANGE = "auth.password_change"
    MFA_ENABLED = "auth.mfa_enabled"
    MFA_DISABLED = "auth.mfa_disabled"
    SSO_LOGIN = "auth.sso_login"
    
    # User management
    USER_CREATE = "user.create"
    USER_UPDATE = "user.update"
    USER_DELETE = "user.delete"
    USER_INVITE = "user.invite"
    USER_SUSPEND = "user.suspend"
    USER_ACTIVATE = "user.activate"
    USER_ROLE_CHANGE = "user.role_change"
    
    # Data access
    DATA_VIEW = "data.view"
    DATA_EXPORT = "data.export"
    DATA_IMPORT = "data.import"
    DATA_DELETE = "data.delete"
    DATA_MODIFY = "data.modify"
    
    # Document operations
    DOC_UPLOAD = "doc.upload"
    DOC_VIEW = "doc.view"
    DOC_DOWNLOAD = "doc.download"
    DOC_DELETE = "doc.delete"
    DOC_APPROVE = "doc.approve"
    DOC_REJECT = "doc.reject"
    
    # Agent operations
    AGENT_EXECUTE = "agent.execute"
    AGENT_CREATE = "agent.create"
    AGENT_UPDATE = "agent.update"
    AGENT_DELETE = "agent.delete"
    AGENT_CONFIGURE = "agent.configure"
    
    # Integration operations
    INTEGRATION_CONNECT = "integration.connect"
    INTEGRATION_DISCONNECT = "integration.disconnect"
    INTEGRATION_SYNC = "integration.sync"
    INTEGRATION_ERROR = "integration.error"
    
    # Admin operations
    SETTINGS_CHANGE = "admin.settings_change"
    TENANT_CREATE = "admin.tenant_create"
    TENANT_UPDATE = "admin.tenant_update"
    TENANT_SUSPEND = "admin.tenant_suspend"
    ROLE_CREATE = "admin.role_create"
    ROLE_UPDATE = "admin.role_update"
    ROLE_DELETE = "admin.role_delete"
    
    # Security events
    PERMISSION_DENIED = "security.permission_denied"
    SUSPICIOUS_ACTIVITY = "security.suspicious_activity"
    API_KEY_CREATE = "security.api_key_create"
    API_KEY_REVOKE = "security.api_key_revoke"
    
    # Compliance
    DATA_RETENTION_DELETE = "compliance.retention_delete"
    GDPR_ACCESS_REQUEST = "compliance.gdpr_access"
    GDPR_DELETE_REQUEST = "compliance.gdpr_delete"
    AUDIT_EXPORT = "compliance.audit_export"


class AuditSeverity(str, Enum):
    """Audit event severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AuditCategory(str, Enum):
    """Audit event categories."""
    AUTHENTICATION = "authentication"
    USER_MANAGEMENT = "user_management"
    DATA_ACCESS = "data_access"
    DOCUMENT = "document"
    AGENT = "agent"
    INTEGRATION = "integration"
    ADMINISTRATION = "administration"
    SECURITY = "security"
    COMPLIANCE = "compliance"


# Action to category mapping
ACTION_CATEGORIES: Dict[str, AuditCategory] = {
    "auth": AuditCategory.AUTHENTICATION,
    "user": AuditCategory.USER_MANAGEMENT,
    "data": AuditCategory.DATA_ACCESS,
    "doc": AuditCategory.DOCUMENT,
    "agent": AuditCategory.AGENT,
    "integration": AuditCategory.INTEGRATION,
    "admin": AuditCategory.ADMINISTRATION,
    "security": AuditCategory.SECURITY,
    "compliance": AuditCategory.COMPLIANCE,
}


@dataclass
class AuditEntry:
    """Immutable audit log entry."""
    id: str
    timestamp: datetime
    action: AuditAction
    category: AuditCategory
    severity: AuditSeverity
    
    # Who
    actor_id: Optional[str] = None
    actor_email: Optional[str] = None
    actor_type: str = "user"  # user, system, api, service
    
    # What
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    entity_name: Optional[str] = None
    
    # Context
    tenant_id: Optional[str] = None
    request_id: Optional[str] = None
    
    # Changes
    old_value: Optional[str] = None  # JSON string
    new_value: Optional[str] = None  # JSON string
    
    # Details
    message: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)
    
    # Client info
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    geo_location: Optional[str] = None
    
    # Integrity
    checksum: Optional[str] = None
    previous_checksum: Optional[str] = None  # Chain integrity
    
    def __post_init__(self):
        # Calculate checksum if not provided
        if not self.checksum:
            self.checksum = self._calculate_checksum()
    
    def _calculate_checksum(self) -> str:
        """Calculate tamper-detection checksum."""
        data = {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "action": self.action.value if isinstance(self.action, Enum) else self.action,
            "actor_id": self.actor_id,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "tenant_id": self.tenant_id,
            "old_value": self.old_value,
            "new_value": self.new_value,
            "previous_checksum": self.previous_checksum,
        }
        
        content = json.dumps(data, sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()
    
    def verify_integrity(self) -> bool:
        """Verify entry has not been tampered with."""
        expected = self._calculate_checksum()
        return self.checksum == expected
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "action": self.action.value if isinstance(self.action, Enum) else self.action,
            "category": self.category.value if isinstance(self.category, Enum) else self.category,
            "severity": self.severity.value if isinstance(self.severity, Enum) else self.severity,
            "actor": {
                "id": self.actor_id,
                "email": self.actor_email,
                "type": self.actor_type,
            },
            "entity": {
                "type": self.entity_type,
                "id": self.entity_id,
                "name": self.entity_name,
            },
            "tenant_id": self.tenant_id,
            "request_id": self.request_id,
            "changes": {
                "old": json.loads(self.old_value) if self.old_value else None,
                "new": json.loads(self.new_value) if self.new_value else None,
            },
            "message": self.message,
            "details": self.details,
            "client": {
                "ip_address": self.ip_address,
                "user_agent": self.user_agent,
                "geo_location": self.geo_location,
            },
            "checksum": self.checksum,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditEntry":
        """Create entry from dictionary."""
        return cls(
            id=data["id"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            action=AuditAction(data["action"]),
            category=AuditCategory(data["category"]),
            severity=AuditSeverity(data["severity"]),
            actor_id=data.get("actor", {}).get("id"),
            actor_email=data.get("actor", {}).get("email"),
            actor_type=data.get("actor", {}).get("type", "user"),
            entity_type=data.get("entity", {}).get("type"),
            entity_id=data.get("entity", {}).get("id"),
            entity_name=data.get("entity", {}).get("name"),
            tenant_id=data.get("tenant_id"),
            request_id=data.get("request_id"),
            old_value=json.dumps(data.get("changes", {}).get("old")) if data.get("changes", {}).get("old") else None,
            new_value=json.dumps(data.get("changes", {}).get("new")) if data.get("changes", {}).get("new") else None,
            message=data.get("message"),
            details=data.get("details", {}),
            ip_address=data.get("client", {}).get("ip_address"),
            user_agent=data.get("client", {}).get("user_agent"),
            geo_location=data.get("client", {}).get("geo_location"),
            checksum=data.get("checksum"),
        )


class AuditLogger:
    """
    Immutable Audit Logger.
    
    Provides:
    - Structured audit logging
    - Tamper detection
    - Chain integrity
    - Query capabilities
    - Export for compliance
    """
    
    def __init__(self, retention_days: int = 365):
        self._entries: List[AuditEntry] = []
        self._entries_by_tenant: Dict[str, List[AuditEntry]] = {}
        self._last_checksum: Optional[str] = None
        self.retention_days = retention_days
        self.logger = structlog.get_logger()
    
    async def log(
        self,
        action: AuditAction,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        entity_name: Optional[str] = None,
        old_value: Any = None,
        new_value: Any = None,
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        severity: AuditSeverity = AuditSeverity.INFO,
        actor_id: Optional[str] = None,
        actor_email: Optional[str] = None,
        actor_type: str = "user",
        tenant_id: Optional[str] = None,
    ) -> AuditEntry:
        """Create an immutable audit log entry."""
        from app.core.tenancy import get_current_tenant, get_current_user
        
        # Get category from action
        action_prefix = action.value.split(".")[0]
        category = ACTION_CATEGORIES.get(action_prefix, AuditCategory.SECURITY)
        
        # Get context from context vars if not provided
        if not actor_id:
            actor_id = get_current_user()
        if not tenant_id:
            tenant_id = get_current_tenant()
        
        # Create entry
        entry = AuditEntry(
            id=str(uuid.uuid4()),
            timestamp=datetime.utcnow(),
            action=action,
            category=category,
            severity=severity,
            actor_id=actor_id,
            actor_email=actor_email,
            actor_type=actor_type,
            entity_type=entity_type,
            entity_id=entity_id,
            entity_name=entity_name,
            tenant_id=tenant_id,
            request_id=_request_id.get(),
            old_value=json.dumps(old_value) if old_value is not None else None,
            new_value=json.dumps(new_value) if new_value is not None else None,
            message=message,
            details=details or {},
            ip_address=_request_ip.get(),
            user_agent=_request_user_agent.get(),
            previous_checksum=self._last_checksum,
        )
        
        # Store entry
        self._entries.append(entry)
        
        if tenant_id:
            if tenant_id not in self._entries_by_tenant:
                self._entries_by_tenant[tenant_id] = []
            self._entries_by_tenant[tenant_id].append(entry)
        
        # Update chain
        self._last_checksum = entry.checksum
        
        # Log to structured logger
        self.logger.info(
            "audit_logged",
            audit_id=entry.id,
            action=action.value,
            entity=f"{entity_type}:{entity_id}",
            actor=actor_id,
            tenant=tenant_id
        )
        
        return entry
    
    async def log_auth_event(
        self,
        action: AuditAction,
        user_id: Optional[str] = None,
        user_email: Optional[str] = None,
        success: bool = True,
        details: Optional[Dict[str, Any]] = None,
        tenant_id: Optional[str] = None,
    ) -> AuditEntry:
        """Log authentication event."""
        severity = AuditSeverity.INFO if success else AuditSeverity.WARNING
        
        return await self.log(
            action=action,
            entity_type="user",
            entity_id=user_id,
            actor_id=user_id,
            actor_email=user_email,
            severity=severity,
            details={
                "success": success,
                **(details or {})
            },
            tenant_id=tenant_id,
        )
    
    async def log_data_access(
        self,
        action: AuditAction,
        entity_type: str,
        entity_id: str,
        entity_name: Optional[str] = None,
        query: Optional[str] = None,
        record_count: Optional[int] = None,
        actor_id: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> AuditEntry:
        """Log data access event."""
        return await self.log(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            entity_name=entity_name,
            actor_id=actor_id,
            details={
                "query": query,
                "record_count": record_count,
            },
            tenant_id=tenant_id,
        )
    
    async def log_change(
        self,
        action: AuditAction,
        entity_type: str,
        entity_id: str,
        old_value: Any,
        new_value: Any,
        entity_name: Optional[str] = None,
        actor_id: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> AuditEntry:
        """Log data modification with before/after values."""
        return await self.log(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            entity_name=entity_name,
            old_value=old_value,
            new_value=new_value,
            actor_id=actor_id,
            tenant_id=tenant_id,
        )
    
    async def log_security_event(
        self,
        action: AuditAction,
        message: str,
        severity: AuditSeverity = AuditSeverity.WARNING,
        details: Optional[Dict[str, Any]] = None,
        actor_id: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> AuditEntry:
        """Log security event."""
        return await self.log(
            action=action,
            message=message,
            severity=severity,
            details=details,
            actor_id=actor_id,
            tenant_id=tenant_id,
        )
    
    def query(
        self,
        tenant_id: Optional[str] = None,
        action: Optional[Union[AuditAction, List[AuditAction]]] = None,
        category: Optional[AuditCategory] = None,
        actor_id: Optional[str] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        severity: Optional[AuditSeverity] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AuditEntry]:
        """Query audit logs."""
        if tenant_id:
            entries = self._entries_by_tenant.get(tenant_id, [])
        else:
            entries = self._entries
        
        # Apply filters
        if action:
            if isinstance(action, list):
                entries = [e for e in entries if e.action in action]
            else:
                entries = [e for e in entries if e.action == action]
        
        if category:
            entries = [e for e in entries if e.category == category]
        
        if actor_id:
            entries = [e for e in entries if e.actor_id == actor_id]
        
        if entity_type:
            entries = [e for e in entries if e.entity_type == entity_type]
        
        if entity_id:
            entries = [e for e in entries if e.entity_id == entity_id]
        
        if severity:
            entries = [e for e in entries if e.severity == severity]
        
        if start_date:
            entries = [e for e in entries if e.timestamp >= start_date]
        
        if end_date:
            entries = [e for e in entries if e.timestamp <= end_date]
        
        # Sort by timestamp descending
        entries = sorted(entries, key=lambda e: e.timestamp, reverse=True)
        
        # Apply pagination
        return entries[offset:offset + limit]
    
    def count(
        self,
        tenant_id: Optional[str] = None,
        **filters
    ) -> int:
        """Count matching entries."""
        return len(self.query(tenant_id=tenant_id, **filters, limit=999999))
    
    def verify_chain_integrity(
        self,
        tenant_id: Optional[str] = None,
        start_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Verify the integrity of the audit chain."""
        if tenant_id:
            entries = sorted(
                self._entries_by_tenant.get(tenant_id, []),
                key=lambda e: e.timestamp
            )
        else:
            entries = sorted(self._entries, key=lambda e: e.timestamp)
        
        if start_id:
            start_idx = next(
                (i for i, e in enumerate(entries) if e.id == start_id),
                0
            )
            entries = entries[start_idx:]
        
        issues = []
        last_checksum = entries[0].previous_checksum if entries else None
        
        for entry in entries:
            # Verify entry integrity
            if not entry.verify_integrity():
                issues.append({
                    "id": entry.id,
                    "type": "checksum_mismatch",
                    "message": "Entry checksum does not match content"
                })
            
            # Verify chain integrity
            if entry.previous_checksum != last_checksum:
                issues.append({
                    "id": entry.id,
                    "type": "chain_break",
                    "message": "Previous checksum does not match chain"
                })
            
            last_checksum = entry.checksum
        
        return {
            "verified": len(issues) == 0,
            "entries_checked": len(entries),
            "issues": issues,
            "last_checksum": last_checksum,
        }
    
    async def export_for_compliance(
        self,
        tenant_id: str,
        start_date: datetime,
        end_date: datetime,
        format: str = "json",
    ) -> Dict[str, Any]:
        """Export audit logs for compliance reporting."""
        entries = self.query(
            tenant_id=tenant_id,
            start_date=start_date,
            end_date=end_date,
            limit=999999,
        )
        
        # Log the export
        await self.log(
            action=AuditAction.AUDIT_EXPORT,
            entity_type="audit_log",
            entity_id=tenant_id,
            details={
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "entry_count": len(entries),
                "format": format,
            },
            tenant_id=tenant_id,
        )
        
        # Verify integrity
        integrity = self.verify_chain_integrity(tenant_id=tenant_id)
        
        export_data = {
            "tenant_id": tenant_id,
            "export_date": datetime.utcnow().isoformat(),
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
            },
            "entry_count": len(entries),
            "integrity_verified": integrity["verified"],
            "entries": [e.to_dict() for e in entries],
        }
        
        if format == "json":
            return export_data
        
        # Could add CSV, PDF export here
        return export_data
    
    async def apply_retention_policy(self) -> int:
        """Apply data retention policy - delete old entries."""
        cutoff = datetime.utcnow() - timedelta(days=self.retention_days)
        
        original_count = len(self._entries)
        
        # Remove old entries
        self._entries = [e for e in self._entries if e.timestamp >= cutoff]
        
        for tenant_id in self._entries_by_tenant:
            self._entries_by_tenant[tenant_id] = [
                e for e in self._entries_by_tenant[tenant_id]
                if e.timestamp >= cutoff
            ]
        
        deleted_count = original_count - len(self._entries)
        
        if deleted_count > 0:
            await self.log(
                action=AuditAction.DATA_RETENTION_DELETE,
                entity_type="audit_log",
                message=f"Deleted {deleted_count} audit entries older than {self.retention_days} days",
                details={
                    "deleted_count": deleted_count,
                    "retention_days": self.retention_days,
                    "cutoff_date": cutoff.isoformat(),
                },
                actor_type="system",
            )
        
        return deleted_count


# Request context helpers
def set_request_context(
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    request_id: Optional[str] = None,
):
    """Set request context for audit logging."""
    if ip_address:
        _request_ip.set(ip_address)
    if user_agent:
        _request_user_agent.set(user_agent)
    if request_id:
        _request_id.set(request_id)


def clear_request_context():
    """Clear request context."""
    _request_ip.set(None)
    _request_user_agent.set(None)
    _request_id.set(None)


# Global audit logger instance
_audit_logger: Optional[AuditLogger] = None


def get_audit_logger() -> AuditLogger:
    """Get the global audit logger instance."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger


# Convenience function for logging
async def audit_log(
    action: AuditAction,
    **kwargs
) -> AuditEntry:
    """Convenience function for audit logging."""
    logger = get_audit_logger()
    return await logger.log(action, **kwargs)
