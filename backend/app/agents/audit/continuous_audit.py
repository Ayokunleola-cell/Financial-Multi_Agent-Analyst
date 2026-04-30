"""
Continuous Audit Agent
Real-time controls monitoring, compliance checking, and segregation of duties testing.
"""
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import structlog

from app.agents.base import BaseAgent

logger = structlog.get_logger()


class ViolationType(str, Enum):
    """Types of audit violations."""
    SEGREGATION_OF_DUTIES = "segregation_of_duties"
    APPROVAL_LIMIT = "approval_limit"
    MISSING_APPROVAL = "missing_approval"
    DUPLICATE_PAYMENT = "duplicate_payment"
    UNUSUAL_PATTERN = "unusual_pattern"
    POLICY_VIOLATION = "policy_violation"
    ACCESS_VIOLATION = "access_violation"
    VENDOR_CHANGE = "vendor_change"


class Severity(str, Enum):
    """Violation severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class AuditViolation:
    """Represents an audit violation or finding."""
    id: str
    type: ViolationType
    severity: Severity
    title: str
    description: str
    entity_type: str  # invoice, payment, vendor, user, etc.
    entity_id: str
    detected_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)
    recommended_action: Optional[str] = None
    status: str = "open"  # open, investigating, resolved, false_positive
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type.value,
            "severity": self.severity.value,
            "title": self.title,
            "description": self.description,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "detected_at": self.detected_at.isoformat(),
            "metadata": self.metadata,
            "recommended_action": self.recommended_action,
            "status": self.status,
        }


@dataclass
class AuditAlert:
    """Alert for audit findings."""
    id: str
    violation_id: str
    severity: Severity
    title: str
    message: str
    recipient_ids: List[str]
    created_at: datetime = field(default_factory=datetime.utcnow)
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None


@dataclass
class SODRule:
    """Segregation of Duties rule."""
    id: str
    name: str
    description: str
    conflicting_roles: List[tuple]  # List of (role1, role2) that conflict
    conflicting_actions: List[tuple]  # List of (action1, action2) that conflict
    severity: Severity = Severity.HIGH
    enabled: bool = True


class ContinuousAuditAgent(BaseAgent):
    """
    Continuous Audit Agent for real-time controls monitoring.
    
    Capabilities:
    - Segregation of duties testing
    - Approval limit compliance
    - Transaction pattern analysis
    - Vendor master file monitoring
    - Policy compliance checking
    - Real-time alerting
    """
    
    agent_name = "ContinuousAuditAgent"
    
    # Default SOD rules
    DEFAULT_SOD_RULES = [
        SODRule(
            id="sod_1",
            name="Vendor Creation and Payment",
            description="User cannot both create vendors and approve payments",
            conflicting_roles=[("vendor_admin", "payment_approver")],
            conflicting_actions=[("create_vendor", "approve_payment")],
            severity=Severity.CRITICAL,
        ),
        SODRule(
            id="sod_2",
            name="Invoice and Payment",
            description="User cannot both create invoices and make payments",
            conflicting_roles=[("invoice_creator", "payment_processor")],
            conflicting_actions=[("create_invoice", "process_payment")],
            severity=Severity.HIGH,
        ),
        SODRule(
            id="sod_3",
            name="Expense Approval Self-Service",
            description="User cannot approve their own expenses",
            conflicting_roles=[],  # Checked dynamically
            conflicting_actions=[("submit_expense", "approve_own_expense")],
            severity=Severity.HIGH,
        ),
    ]
    
    # Default approval limits by role
    DEFAULT_APPROVAL_LIMITS = {
        "employee": 500.0,
        "manager": 5000.0,
        "senior_manager": 25000.0,
        "director": 100000.0,
        "vp": 500000.0,
        "cfo": float("inf"),
    }
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.sod_rules = self.DEFAULT_SOD_RULES.copy()
        self.approval_limits = self.DEFAULT_APPROVAL_LIMITS.copy()
        self._violations: List[AuditViolation] = []
        self._alerts: List[AuditAlert] = []
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute continuous audit checks."""
        self.logger.info("starting_continuous_audit")
        
        start_time = datetime.utcnow()
        violations = []
        
        try:
            # Run all audit checks in parallel
            tasks = [
                self.test_segregation_of_duties(state),
                self.test_approval_limits(state),
                self.detect_anomalies(state),
                self.monitor_vendor_changes(state),
                self.check_duplicate_payments(state),
                self.check_policy_compliance(state),
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Collect violations
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    self.logger.error(f"audit_check_failed", check_index=i, error=str(result))
                elif result:
                    violations.extend(result)
            
            # Store violations
            self._violations.extend(violations)
            
            # Generate alerts for high-severity violations
            alerts = await self._generate_alerts(violations)
            
            # Build results summary
            end_time = datetime.utcnow()
            duration = (end_time - start_time).total_seconds()
            
            state["audit_results"] = {
                "run_at": start_time.isoformat(),
                "duration_seconds": duration,
                "total_violations": len(violations),
                "by_severity": {
                    "critical": len([v for v in violations if v.severity == Severity.CRITICAL]),
                    "high": len([v for v in violations if v.severity == Severity.HIGH]),
                    "medium": len([v for v in violations if v.severity == Severity.MEDIUM]),
                    "low": len([v for v in violations if v.severity == Severity.LOW]),
                },
                "by_type": self._count_by_type(violations),
                "violations": [v.to_dict() for v in violations],
                "alerts_generated": len(alerts),
            }
            
            self.logger.info(
                "continuous_audit_completed",
                total_violations=len(violations),
                duration=duration
            )
            
        except Exception as e:
            self.logger.error("continuous_audit_failed", error=str(e))
            state["audit_results"] = {"error": str(e)}
        
        return state
    
    async def test_segregation_of_duties(
        self,
        state: Dict[str, Any]
    ) -> List[AuditViolation]:
        """Test for segregation of duties violations."""
        violations = []
        
        # Get user permissions data (from state or mock)
        users = state.get("users", [])
        if not users:
            users = await self._get_users_with_permissions()
        
        # Check each SOD rule
        for rule in self.sod_rules:
            if not rule.enabled:
                continue
            
            # Check conflicting roles
            for user in users:
                user_roles = set(user.get("roles", []))
                user_actions = set(user.get("recent_actions", []))
                
                # Check role conflicts
                for role1, role2 in rule.conflicting_roles:
                    if role1 in user_roles and role2 in user_roles:
                        violations.append(AuditViolation(
                            id=f"sod_{user['id']}_{rule.id}",
                            type=ViolationType.SEGREGATION_OF_DUTIES,
                            severity=rule.severity,
                            title=f"SOD Violation: {rule.name}",
                            description=f"User {user['name']} has conflicting roles: {role1} and {role2}",
                            entity_type="user",
                            entity_id=user["id"],
                            metadata={
                                "rule_id": rule.id,
                                "conflicting_roles": [role1, role2],
                                "user_email": user.get("email"),
                            },
                            recommended_action=f"Remove one of the conflicting roles ({role1} or {role2}) from user {user['name']}"
                        ))
                
                # Check action conflicts
                for action1, action2 in rule.conflicting_actions:
                    if action1 in user_actions and action2 in user_actions:
                        violations.append(AuditViolation(
                            id=f"sod_action_{user['id']}_{rule.id}",
                            type=ViolationType.SEGREGATION_OF_DUTIES,
                            severity=rule.severity,
                            title=f"SOD Action Violation: {rule.name}",
                            description=f"User {user['name']} performed conflicting actions: {action1} and {action2}",
                            entity_type="user",
                            entity_id=user["id"],
                            metadata={
                                "rule_id": rule.id,
                                "conflicting_actions": [action1, action2],
                            },
                            recommended_action="Review user's access and recent transactions"
                        ))
        
        return violations
    
    async def test_approval_limits(
        self,
        state: Dict[str, Any]
    ) -> List[AuditViolation]:
        """Test for approval limit violations."""
        violations = []
        
        # Get recent approvals (from state or mock)
        approvals = state.get("approvals", [])
        if not approvals:
            approvals = await self._get_recent_approvals()
        
        for approval in approvals:
            approver_role = approval.get("approver_role", "employee")
            amount = approval.get("amount", 0)
            limit = self.approval_limits.get(approver_role, 0)
            
            if amount > limit:
                violations.append(AuditViolation(
                    id=f"approval_limit_{approval['id']}",
                    type=ViolationType.APPROVAL_LIMIT,
                    severity=Severity.HIGH,
                    title="Approval Limit Exceeded",
                    description=f"Approval of ${amount:,.2f} exceeds {approver_role} limit of ${limit:,.2f}",
                    entity_type=approval.get("entity_type", "transaction"),
                    entity_id=approval.get("entity_id", approval["id"]),
                    metadata={
                        "approver_id": approval.get("approver_id"),
                        "approver_role": approver_role,
                        "amount": amount,
                        "limit": limit,
                        "excess": amount - limit,
                    },
                    recommended_action=f"This approval requires escalation to a higher authority"
                ))
        
        return violations
    
    async def detect_anomalies(
        self,
        state: Dict[str, Any]
    ) -> List[AuditViolation]:
        """Detect unusual transaction patterns."""
        violations = []
        
        # Get transactions (from state or mock)
        transactions = state.get("transactions", [])
        if not transactions:
            transactions = await self._get_recent_transactions()
        
        # Analyze patterns
        # 1. Unusual timing (outside business hours)
        for txn in transactions:
            txn_time = txn.get("created_at")
            if isinstance(txn_time, str):
                txn_time = datetime.fromisoformat(txn_time)
            
            if txn_time:
                hour = txn_time.hour
                weekday = txn_time.weekday()
                
                # Flag transactions outside business hours or on weekends
                if hour < 6 or hour > 22 or weekday >= 5:
                    violations.append(AuditViolation(
                        id=f"unusual_time_{txn['id']}",
                        type=ViolationType.UNUSUAL_PATTERN,
                        severity=Severity.MEDIUM,
                        title="Transaction at Unusual Time",
                        description=f"Transaction created at {txn_time.strftime('%Y-%m-%d %H:%M')} (outside business hours)",
                        entity_type="transaction",
                        entity_id=txn["id"],
                        metadata={
                            "transaction_time": txn_time.isoformat(),
                            "amount": txn.get("amount"),
                            "user_id": txn.get("user_id"),
                        },
                        recommended_action="Review transaction for legitimacy"
                    ))
        
        # 2. Round number patterns (potential fraud indicator)
        for txn in transactions:
            amount = txn.get("amount", 0)
            if amount > 1000 and amount % 1000 == 0:
                violations.append(AuditViolation(
                    id=f"round_amount_{txn['id']}",
                    type=ViolationType.UNUSUAL_PATTERN,
                    severity=Severity.LOW,
                    title="Round Amount Transaction",
                    description=f"Transaction of exactly ${amount:,.0f} (round number pattern)",
                    entity_type="transaction",
                    entity_id=txn["id"],
                    metadata={"amount": amount},
                    recommended_action="Verify transaction has supporting documentation"
                ))
        
        return violations
    
    async def monitor_vendor_changes(
        self,
        state: Dict[str, Any]
    ) -> List[AuditViolation]:
        """Monitor changes to vendor master file."""
        violations = []
        
        # Get vendor changes (from state or mock)
        vendor_changes = state.get("vendor_changes", [])
        if not vendor_changes:
            vendor_changes = await self._get_vendor_changes()
        
        high_risk_fields = ["bank_account", "routing_number", "payment_address"]
        
        for change in vendor_changes:
            changed_fields = change.get("changed_fields", [])
            
            # Check for high-risk field changes
            risky_changes = [f for f in changed_fields if f in high_risk_fields]
            
            if risky_changes:
                violations.append(AuditViolation(
                    id=f"vendor_change_{change['id']}",
                    type=ViolationType.VENDOR_CHANGE,
                    severity=Severity.HIGH,
                    title="High-Risk Vendor Change",
                    description=f"Vendor {change.get('vendor_name')} had sensitive fields changed: {', '.join(risky_changes)}",
                    entity_type="vendor",
                    entity_id=change.get("vendor_id"),
                    metadata={
                        "changed_fields": risky_changes,
                        "changed_by": change.get("changed_by"),
                        "change_date": change.get("changed_at"),
                    },
                    recommended_action="Verify vendor change through secondary confirmation"
                ))
        
        return violations
    
    async def check_duplicate_payments(
        self,
        state: Dict[str, Any]
    ) -> List[AuditViolation]:
        """Check for potential duplicate payments."""
        violations = []
        
        # Get payments (from state or mock)
        payments = state.get("payments", [])
        if not payments:
            payments = await self._get_recent_payments()
        
        # Group by vendor + amount
        payment_groups: Dict[str, List] = {}
        
        for payment in payments:
            key = f"{payment.get('vendor_id')}_{payment.get('amount')}"
            if key not in payment_groups:
                payment_groups[key] = []
            payment_groups[key].append(payment)
        
        # Flag duplicates
        for key, group in payment_groups.items():
            if len(group) > 1:
                # Check if within suspicious time window (7 days)
                dates = [
                    datetime.fromisoformat(p["date"]) if isinstance(p.get("date"), str)
                    else p.get("date") or datetime.utcnow()
                    for p in group
                ]
                
                for i in range(len(dates)):
                    for j in range(i + 1, len(dates)):
                        if abs((dates[i] - dates[j]).days) <= 7:
                            violations.append(AuditViolation(
                                id=f"duplicate_payment_{group[i]['id']}_{group[j]['id']}",
                                type=ViolationType.DUPLICATE_PAYMENT,
                                severity=Severity.HIGH,
                                title="Potential Duplicate Payment",
                                description=f"Two payments of ${group[i].get('amount'):,.2f} to same vendor within 7 days",
                                entity_type="payment",
                                entity_id=group[i]["id"],
                                metadata={
                                    "payment_1_id": group[i]["id"],
                                    "payment_2_id": group[j]["id"],
                                    "amount": group[i].get("amount"),
                                    "vendor_id": group[i].get("vendor_id"),
                                },
                                recommended_action="Review both payments and verify they are not duplicates"
                            ))
        
        return violations
    
    async def check_policy_compliance(
        self,
        state: Dict[str, Any]
    ) -> List[AuditViolation]:
        """Check for policy violations."""
        violations = []
        
        # Get expenses for policy checks
        expenses = state.get("expenses", [])
        if not expenses:
            expenses = await self._get_recent_expenses()
        
        # Example policies
        for expense in expenses:
            category = expense.get("category", "")
            amount = expense.get("amount", 0)
            
            # Policy: Entertainment expenses require pre-approval over $200
            if category == "entertainment" and amount > 200:
                if not expense.get("pre_approved"):
                    violations.append(AuditViolation(
                        id=f"policy_{expense['id']}",
                        type=ViolationType.POLICY_VIOLATION,
                        severity=Severity.MEDIUM,
                        title="Entertainment Policy Violation",
                        description=f"Entertainment expense of ${amount:,.2f} lacks required pre-approval",
                        entity_type="expense",
                        entity_id=expense["id"],
                        metadata={
                            "category": category,
                            "amount": amount,
                            "policy": "entertainment_preapproval",
                        },
                        recommended_action="Obtain retroactive approval or reject expense"
                    ))
            
            # Policy: Travel expenses require receipts over $25
            if category == "travel" and amount > 25:
                if not expense.get("has_receipt"):
                    violations.append(AuditViolation(
                        id=f"receipt_{expense['id']}",
                        type=ViolationType.POLICY_VIOLATION,
                        severity=Severity.LOW,
                        title="Missing Receipt",
                        description=f"Travel expense of ${amount:,.2f} is missing required receipt",
                        entity_type="expense",
                        entity_id=expense["id"],
                        metadata={
                            "category": category,
                            "amount": amount,
                            "policy": "receipt_required",
                        },
                        recommended_action="Request receipt from employee"
                    ))
        
        return violations
    
    async def _generate_alerts(
        self,
        violations: List[AuditViolation]
    ) -> List[AuditAlert]:
        """Generate alerts for high-severity violations."""
        alerts = []
        
        for violation in violations:
            if violation.severity in [Severity.HIGH, Severity.CRITICAL]:
                # Determine recipients based on severity
                if violation.severity == Severity.CRITICAL:
                    recipients = ["cfo", "internal_audit", "compliance"]
                else:
                    recipients = ["internal_audit"]
                
                alert = AuditAlert(
                    id=f"alert_{violation.id}",
                    violation_id=violation.id,
                    severity=violation.severity,
                    title=violation.title,
                    message=violation.description,
                    recipient_ids=recipients,
                )
                alerts.append(alert)
                self._alerts.append(alert)
                
                self.logger.info(
                    "audit_alert_generated",
                    alert_id=alert.id,
                    violation_type=violation.type.value,
                    severity=violation.severity.value
                )
        
        return alerts
    
    def _count_by_type(self, violations: List[AuditViolation]) -> Dict[str, int]:
        """Count violations by type."""
        counts = {}
        for v in violations:
            key = v.type.value
            counts[key] = counts.get(key, 0) + 1
        return counts
    
    # Mock data methods (replace with actual data access)
    async def _get_users_with_permissions(self) -> List[Dict]:
        """Get users with their permissions (mock)."""
        return []
    
    async def _get_recent_approvals(self) -> List[Dict]:
        """Get recent approvals (mock)."""
        return []
    
    async def _get_recent_transactions(self) -> List[Dict]:
        """Get recent transactions (mock)."""
        return []
    
    async def _get_vendor_changes(self) -> List[Dict]:
        """Get vendor changes (mock)."""
        return []
    
    async def _get_recent_payments(self) -> List[Dict]:
        """Get recent payments (mock)."""
        return []
    
    async def _get_recent_expenses(self) -> List[Dict]:
        """Get recent expenses (mock)."""
        return []
    
    def get_violations(
        self,
        severity: Optional[Severity] = None,
        violation_type: Optional[ViolationType] = None,
        status: Optional[str] = None,
        limit: int = 100
    ) -> List[AuditViolation]:
        """Get stored violations with optional filtering."""
        violations = self._violations
        
        if severity:
            violations = [v for v in violations if v.severity == severity]
        
        if violation_type:
            violations = [v for v in violations if v.type == violation_type]
        
        if status:
            violations = [v for v in violations if v.status == status]
        
        return violations[:limit]
    
    def get_alerts(self, acknowledged: Optional[bool] = None) -> List[AuditAlert]:
        """Get stored alerts."""
        alerts = self._alerts
        
        if acknowledged is not None:
            alerts = [a for a in alerts if a.acknowledged == acknowledged]
        
        return alerts
