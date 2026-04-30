"""
Fraud Detection Agent
Anomaly detection in transactions using statistical and ML-based approaches.
"""
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import math
import structlog
from collections import Counter

from app.agents.base import BaseAgent

logger = structlog.get_logger()


class FraudIndicator(str, Enum):
    """Types of fraud indicators."""
    BENFORD_VIOLATION = "benford_violation"
    STATISTICAL_OUTLIER = "statistical_outlier"
    ROUND_AMOUNT = "round_amount"
    SPLIT_TRANSACTION = "split_transaction"
    VELOCITY_SPIKE = "velocity_spike"
    UNUSUAL_VENDOR = "unusual_vendor"
    UNUSUAL_TIMING = "unusual_timing"
    ML_ANOMALY = "ml_anomaly"
    PATTERN_MATCH = "pattern_match"


class RiskLevel(str, Enum):
    """Risk level classifications."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class FraudAnomaly:
    """Represents a detected fraud anomaly."""
    id: str
    indicator: FraudIndicator
    risk_score: float  # 0.0 to 1.0
    risk_level: RiskLevel
    title: str
    description: str
    transaction_id: str
    amount: float
    detected_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)
    investigation_required: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "indicator": self.indicator.value,
            "risk_score": self.risk_score,
            "risk_level": self.risk_level.value,
            "title": self.title,
            "description": self.description,
            "transaction_id": self.transaction_id,
            "amount": self.amount,
            "detected_at": self.detected_at.isoformat(),
            "metadata": self.metadata,
            "investigation_required": self.investigation_required,
        }


@dataclass 
class InvestigationWorkflow:
    """Workflow for investigating anomalies."""
    id: str
    anomaly_ids: List[str]
    title: str
    priority: str
    status: str = "pending"  # pending, in_progress, completed, escalated
    assigned_to: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    steps: List[Dict[str, Any]] = field(default_factory=list)
    findings: List[str] = field(default_factory=list)
    resolution: Optional[str] = None


class FraudDetectionAgent(BaseAgent):
    """
    Fraud Detection Agent using multiple detection techniques.
    
    Capabilities:
    - Benford's Law analysis
    - Statistical outlier detection
    - Transaction splitting detection
    - Velocity monitoring
    - Round amount flagging
    - ML-based anomaly detection
    - Investigation workflow creation
    """
    
    agent_name = "FraudDetectionAgent"
    
    # Benford's Law expected first digit distribution
    BENFORD_EXPECTED = {
        1: 0.301, 2: 0.176, 3: 0.125, 4: 0.097, 5: 0.079,
        6: 0.067, 7: 0.058, 8: 0.051, 9: 0.046
    }
    
    # Thresholds
    APPROVAL_THRESHOLD = 5000.0  # Common approval threshold
    VELOCITY_THRESHOLD = 3.0  # Standard deviations above mean
    STATISTICAL_THRESHOLD = 2.5  # Z-score threshold
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._anomalies: List[FraudAnomaly] = []
        self._investigations: List[InvestigationWorkflow] = []
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute fraud detection analysis."""
        self.logger.info("starting_fraud_detection")
        
        start_time = datetime.utcnow()
        all_anomalies = []
        
        try:
            # Get transactions to analyze
            days = state.get("analysis_days", 30)
            transactions = state.get("transactions", [])
            if not transactions:
                transactions = await self._get_recent_transactions(days)
            
            if not transactions:
                state["fraud_detection"] = {
                    "message": "No transactions to analyze",
                    "anomalies": [],
                }
                return state
            
            # Run detection methods in parallel
            tasks = [
                self.detect_statistical_anomalies(transactions),
                self.detect_benford_anomalies(transactions),
                self.detect_pattern_anomalies(transactions),
                self.detect_velocity_anomalies(transactions),
                self.detect_split_transactions(transactions),
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Collect anomalies
            for result in results:
                if isinstance(result, Exception):
                    self.logger.error("detection_method_failed", error=str(result))
                elif result:
                    all_anomalies.extend(result)
            
            # Combine and score anomalies
            scored_anomalies = self._combine_and_score(all_anomalies, transactions)
            
            # Store anomalies
            self._anomalies.extend(scored_anomalies)
            
            # Create investigation workflows for high-risk items
            investigations = await self._create_investigations(scored_anomalies)
            
            # Build results
            end_time = datetime.utcnow()
            duration = (end_time - start_time).total_seconds()
            
            state["fraud_detection"] = {
                "run_at": start_time.isoformat(),
                "duration_seconds": duration,
                "transactions_analyzed": len(transactions),
                "total_anomalies": len(scored_anomalies),
                "high_risk_count": len([a for a in scored_anomalies if a.risk_score >= 0.8]),
                "by_indicator": self._count_by_indicator(scored_anomalies),
                "anomalies": [a.to_dict() for a in scored_anomalies],
                "investigations_created": len(investigations),
                "total_amount_flagged": sum(a.amount for a in scored_anomalies),
            }
            
            self.logger.info(
                "fraud_detection_completed",
                total_anomalies=len(scored_anomalies),
                high_risk=len([a for a in scored_anomalies if a.risk_score >= 0.8])
            )
            
        except Exception as e:
            self.logger.error("fraud_detection_failed", error=str(e))
            state["fraud_detection"] = {"error": str(e)}
        
        return state
    
    async def detect_statistical_anomalies(
        self,
        transactions: List[Dict]
    ) -> List[FraudAnomaly]:
        """Detect statistical outliers using z-score analysis."""
        anomalies = []
        
        if not transactions:
            return anomalies
        
        amounts = [t.get("amount", 0) for t in transactions if t.get("amount")]
        
        if len(amounts) < 10:
            return anomalies
        
        # Calculate statistics
        mean = sum(amounts) / len(amounts)
        variance = sum((x - mean) ** 2 for x in amounts) / len(amounts)
        std_dev = math.sqrt(variance) if variance > 0 else 1
        
        for txn in transactions:
            amount = txn.get("amount", 0)
            if amount and std_dev > 0:
                z_score = abs((amount - mean) / std_dev)
                
                if z_score > self.STATISTICAL_THRESHOLD:
                    risk_score = min(z_score / 5.0, 1.0)  # Normalize to 0-1
                    
                    anomalies.append(FraudAnomaly(
                        id=f"stat_{txn['id']}",
                        indicator=FraudIndicator.STATISTICAL_OUTLIER,
                        risk_score=risk_score,
                        risk_level=self._score_to_level(risk_score),
                        title="Statistical Outlier",
                        description=f"Transaction amount ${amount:,.2f} is {z_score:.1f} standard deviations from mean (${mean:,.2f})",
                        transaction_id=txn["id"],
                        amount=amount,
                        metadata={
                            "z_score": z_score,
                            "mean": mean,
                            "std_dev": std_dev,
                        },
                    ))
        
        return anomalies
    
    async def detect_benford_anomalies(
        self,
        transactions: List[Dict]
    ) -> List[FraudAnomaly]:
        """Detect violations of Benford's Law."""
        anomalies = []
        
        if len(transactions) < 100:
            # Need enough data for Benford analysis
            return anomalies
        
        # Get first digits
        first_digits = []
        for txn in transactions:
            amount = txn.get("amount", 0)
            if amount >= 1:
                first_digit = int(str(abs(amount))[0])
                if 1 <= first_digit <= 9:
                    first_digits.append(first_digit)
        
        if len(first_digits) < 50:
            return anomalies
        
        # Calculate observed distribution
        digit_counts = Counter(first_digits)
        total = len(first_digits)
        observed = {d: digit_counts.get(d, 0) / total for d in range(1, 10)}
        
        # Chi-square test
        chi_square = 0
        for digit in range(1, 10):
            expected = self.BENFORD_EXPECTED[digit]
            obs = observed.get(digit, 0)
            if expected > 0:
                chi_square += ((obs - expected) ** 2) / expected
        
        # If significant deviation, flag individual transactions with over-represented digits
        if chi_square > 0.1:  # Threshold for overall deviation
            # Find over-represented digits
            suspicious_digits = []
            for digit in range(1, 10):
                expected = self.BENFORD_EXPECTED[digit]
                obs = observed.get(digit, 0)
                if obs > expected * 1.5:  # 50% more than expected
                    suspicious_digits.append(digit)
            
            if suspicious_digits:
                # Flag a subset of transactions with suspicious first digits
                for txn in transactions[:50]:  # Limit to prevent too many flags
                    amount = txn.get("amount", 0)
                    if amount >= 1:
                        first_digit = int(str(abs(amount))[0])
                        if first_digit in suspicious_digits:
                            anomalies.append(FraudAnomaly(
                                id=f"benford_{txn['id']}",
                                indicator=FraudIndicator.BENFORD_VIOLATION,
                                risk_score=0.5,
                                risk_level=RiskLevel.MEDIUM,
                                title="Benford's Law Anomaly",
                                description=f"Transaction amount ${amount:,.2f} contributes to unusual first-digit distribution",
                                transaction_id=txn["id"],
                                amount=amount,
                                metadata={
                                    "first_digit": first_digit,
                                    "expected_frequency": self.BENFORD_EXPECTED[first_digit],
                                    "observed_frequency": observed.get(first_digit, 0),
                                    "chi_square": chi_square,
                                },
                            ))
        
        return anomalies
    
    async def detect_pattern_anomalies(
        self,
        transactions: List[Dict]
    ) -> List[FraudAnomaly]:
        """Detect suspicious patterns like round amounts, unusual timing."""
        anomalies = []
        
        for txn in transactions:
            amount = txn.get("amount", 0)
            
            # Round amount detection
            if amount >= 1000 and amount % 100 == 0:
                # More suspicious if just under threshold
                if abs(amount - self.APPROVAL_THRESHOLD) < 100:
                    anomalies.append(FraudAnomaly(
                        id=f"threshold_{txn['id']}",
                        indicator=FraudIndicator.SPLIT_TRANSACTION,
                        risk_score=0.7,
                        risk_level=RiskLevel.HIGH,
                        title="Just Below Approval Threshold",
                        description=f"Transaction of ${amount:,.2f} is just below ${self.APPROVAL_THRESHOLD:,.2f} approval threshold",
                        transaction_id=txn["id"],
                        amount=amount,
                        metadata={
                            "threshold": self.APPROVAL_THRESHOLD,
                            "difference": self.APPROVAL_THRESHOLD - amount,
                        },
                        investigation_required=True,
                    ))
                elif amount % 1000 == 0 and amount >= 5000:
                    anomalies.append(FraudAnomaly(
                        id=f"round_{txn['id']}",
                        indicator=FraudIndicator.ROUND_AMOUNT,
                        risk_score=0.3,
                        risk_level=RiskLevel.LOW,
                        title="Round Amount",
                        description=f"Transaction of exactly ${amount:,.0f} (round number)",
                        transaction_id=txn["id"],
                        amount=amount,
                        metadata={},
                    ))
            
            # Unusual timing
            created_at = txn.get("created_at")
            if created_at:
                if isinstance(created_at, str):
                    created_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                
                hour = created_at.hour
                weekday = created_at.weekday()
                
                # Late night or weekend
                if hour < 5 or hour > 23 or weekday >= 5:
                    anomalies.append(FraudAnomaly(
                        id=f"timing_{txn['id']}",
                        indicator=FraudIndicator.UNUSUAL_TIMING,
                        risk_score=0.4,
                        risk_level=RiskLevel.MEDIUM,
                        title="Unusual Transaction Time",
                        description=f"Transaction at {created_at.strftime('%H:%M')} on {created_at.strftime('%A')}",
                        transaction_id=txn["id"],
                        amount=amount,
                        metadata={
                            "hour": hour,
                            "weekday": weekday,
                            "timestamp": created_at.isoformat(),
                        },
                    ))
        
        return anomalies
    
    async def detect_velocity_anomalies(
        self,
        transactions: List[Dict]
    ) -> List[FraudAnomaly]:
        """Detect unusual velocity (frequency) of transactions."""
        anomalies = []
        
        # Group by user
        by_user: Dict[str, List[Dict]] = {}
        for txn in transactions:
            user_id = txn.get("user_id")
            if user_id:
                if user_id not in by_user:
                    by_user[user_id] = []
                by_user[user_id].append(txn)
        
        # Calculate normal velocity
        velocities = [len(txns) for txns in by_user.values()]
        if len(velocities) < 5:
            return anomalies
        
        mean_velocity = sum(velocities) / len(velocities)
        variance = sum((v - mean_velocity) ** 2 for v in velocities) / len(velocities)
        std_dev = math.sqrt(variance) if variance > 0 else 1
        
        # Flag users with unusual velocity
        for user_id, user_txns in by_user.items():
            velocity = len(user_txns)
            if std_dev > 0:
                z_score = (velocity - mean_velocity) / std_dev
                
                if z_score > self.VELOCITY_THRESHOLD:
                    total_amount = sum(t.get("amount", 0) for t in user_txns)
                    
                    # Flag the highest amount transaction
                    highest_txn = max(user_txns, key=lambda t: t.get("amount", 0))
                    
                    anomalies.append(FraudAnomaly(
                        id=f"velocity_{user_id}_{highest_txn['id']}",
                        indicator=FraudIndicator.VELOCITY_SPIKE,
                        risk_score=min(z_score / 5.0, 1.0),
                        risk_level=self._score_to_level(min(z_score / 5.0, 1.0)),
                        title="Unusual Transaction Velocity",
                        description=f"User made {velocity} transactions (mean: {mean_velocity:.1f}), total ${total_amount:,.2f}",
                        transaction_id=highest_txn["id"],
                        amount=highest_txn.get("amount", 0),
                        metadata={
                            "user_id": user_id,
                            "transaction_count": velocity,
                            "mean_velocity": mean_velocity,
                            "z_score": z_score,
                            "total_amount": total_amount,
                        },
                        investigation_required=z_score > 4.0,
                    ))
        
        return anomalies
    
    async def detect_split_transactions(
        self,
        transactions: List[Dict]
    ) -> List[FraudAnomaly]:
        """Detect potential split transactions to avoid approval thresholds."""
        anomalies = []
        
        # Group by user and vendor within short time windows
        grouped: Dict[str, List[Dict]] = {}
        
        for txn in transactions:
            user_id = txn.get("user_id", "unknown")
            vendor_id = txn.get("vendor_id", "unknown")
            date = txn.get("created_at", txn.get("date"))
            
            if date:
                if isinstance(date, str):
                    date = datetime.fromisoformat(date.replace("Z", "+00:00"))
                date_key = date.strftime("%Y-%m-%d")
            else:
                date_key = "unknown"
            
            key = f"{user_id}_{vendor_id}_{date_key}"
            if key not in grouped:
                grouped[key] = []
            grouped[key].append(txn)
        
        # Check for splits
        for key, group in grouped.items():
            if len(group) >= 2:
                amounts = [t.get("amount", 0) for t in group]
                total = sum(amounts)
                
                # Check if total exceeds threshold but individual don't
                if total > self.APPROVAL_THRESHOLD:
                    if all(a < self.APPROVAL_THRESHOLD for a in amounts):
                        # Potential split!
                        anomalies.append(FraudAnomaly(
                            id=f"split_{group[0]['id']}",
                            indicator=FraudIndicator.SPLIT_TRANSACTION,
                            risk_score=0.85,
                            risk_level=RiskLevel.HIGH,
                            title="Potential Transaction Splitting",
                            description=f"{len(group)} transactions totaling ${total:,.2f} appear split to avoid ${self.APPROVAL_THRESHOLD:,.2f} threshold",
                            transaction_id=group[0]["id"],
                            amount=total,
                            metadata={
                                "transaction_count": len(group),
                                "amounts": amounts,
                                "threshold": self.APPROVAL_THRESHOLD,
                                "transaction_ids": [t["id"] for t in group],
                            },
                            investigation_required=True,
                        ))
        
        return anomalies
    
    def _combine_and_score(
        self,
        anomalies: List[FraudAnomaly],
        transactions: List[Dict]
    ) -> List[FraudAnomaly]:
        """Combine anomalies and adjust scores based on multiple indicators."""
        # Group by transaction
        by_transaction: Dict[str, List[FraudAnomaly]] = {}
        
        for anomaly in anomalies:
            txn_id = anomaly.transaction_id
            if txn_id not in by_transaction:
                by_transaction[txn_id] = []
            by_transaction[txn_id].append(anomaly)
        
        # Boost scores for transactions with multiple indicators
        adjusted_anomalies = []
        
        for txn_id, txn_anomalies in by_transaction.items():
            if len(txn_anomalies) > 1:
                # Multiple indicators - boost all scores
                boost = min(len(txn_anomalies) * 0.1, 0.3)
                for anomaly in txn_anomalies:
                    anomaly.risk_score = min(anomaly.risk_score + boost, 1.0)
                    anomaly.risk_level = self._score_to_level(anomaly.risk_score)
                    anomaly.metadata["multiple_indicators"] = len(txn_anomalies)
                    
                    if anomaly.risk_score >= 0.8:
                        anomaly.investigation_required = True
            
            adjusted_anomalies.extend(txn_anomalies)
        
        # Sort by risk score
        adjusted_anomalies.sort(key=lambda a: a.risk_score, reverse=True)
        
        return adjusted_anomalies
    
    async def _create_investigations(
        self,
        anomalies: List[FraudAnomaly]
    ) -> List[InvestigationWorkflow]:
        """Create investigation workflows for high-risk anomalies."""
        investigations = []
        
        # Group high-risk anomalies that should be investigated together
        high_risk = [a for a in anomalies if a.investigation_required or a.risk_score >= 0.8]
        
        if not high_risk:
            return investigations
        
        # Create investigation for each critical finding
        for anomaly in high_risk[:10]:  # Limit to prevent too many
            workflow = InvestigationWorkflow(
                id=f"inv_{anomaly.id}",
                anomaly_ids=[anomaly.id],
                title=f"Investigate: {anomaly.title}",
                priority="high" if anomaly.risk_score >= 0.9 else "medium",
                steps=[
                    {"step": 1, "action": "Review transaction details", "status": "pending"},
                    {"step": 2, "action": "Verify supporting documentation", "status": "pending"},
                    {"step": 3, "action": "Interview transaction initiator", "status": "pending"},
                    {"step": 4, "action": "Document findings", "status": "pending"},
                    {"step": 5, "action": "Recommend action", "status": "pending"},
                ],
            )
            investigations.append(workflow)
            self._investigations.append(workflow)
        
        return investigations
    
    def _score_to_level(self, score: float) -> RiskLevel:
        """Convert numeric score to risk level."""
        if score >= 0.8:
            return RiskLevel.CRITICAL
        elif score >= 0.6:
            return RiskLevel.HIGH
        elif score >= 0.4:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    def _count_by_indicator(self, anomalies: List[FraudAnomaly]) -> Dict[str, int]:
        """Count anomalies by indicator type."""
        counts = {}
        for a in anomalies:
            key = a.indicator.value
            counts[key] = counts.get(key, 0) + 1
        return counts
    
    async def _get_recent_transactions(self, days: int = 30) -> List[Dict]:
        """Get recent transactions (mock)."""
        return []
    
    def get_anomalies(
        self,
        min_score: float = 0.0,
        indicator: Optional[FraudIndicator] = None,
        limit: int = 100
    ) -> List[FraudAnomaly]:
        """Get stored anomalies with filtering."""
        anomalies = self._anomalies
        
        if min_score > 0:
            anomalies = [a for a in anomalies if a.risk_score >= min_score]
        
        if indicator:
            anomalies = [a for a in anomalies if a.indicator == indicator]
        
        return anomalies[:limit]
    
    def get_investigations(
        self,
        status: Optional[str] = None
    ) -> List[InvestigationWorkflow]:
        """Get investigation workflows."""
        investigations = self._investigations
        
        if status:
            investigations = [i for i in investigations if i.status == status]
        
        return investigations
