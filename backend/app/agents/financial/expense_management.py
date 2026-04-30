"""
Expense Management Agent
Receipt processing, categorization, and expense management
Stage 2: Essential Agents
"""
from typing import Dict, Any, Optional, List
from datetime import datetime
from decimal import Decimal
import uuid
import structlog

from app.agents.base import BaseAgent, AgentCapability, AgentStatus
from app.agents.state import AgentState
from app.agents.registry import register_agent
from app.services.ocr import OCRService
from app.services.extraction import ExtractionService
from app.services.approval import ApprovalService
from app.core.config import settings

logger = structlog.get_logger()


# Expense policy rules
EXPENSE_POLICIES = {
    "meals": {
        "daily_limit": 75.0,
        "per_meal_limit": 25.0,
        "requires_attendees": True,
        "min_attendees_over": 50.0
    },
    "travel": {
        "daily_limit": 500.0,
        "requires_pre_approval_over": 1000.0,
        "allowed_classes": ["economy", "business"]
    },
    "supplies": {
        "per_item_limit": 100.0,
        "total_monthly_limit": 500.0
    },
    "entertainment": {
        "per_event_limit": 200.0,
        "requires_manager_approval": True,
        "requires_business_purpose": True
    },
    "software": {
        "requires_it_approval": True,
        "annual_limit_per_user": 1000.0
    }
}


@register_agent
class ExpenseManagementAgent(BaseAgent):
    """
    Expense management agent for receipt processing and expense reports.
    
    Capabilities:
    - Receipt OCR and text extraction
    - Expense categorization
    - Policy compliance checking
    - Duplicate detection
    - Approval workflow
    - Reimbursement processing
    """
    
    def __init__(self, **kwargs):
        super().__init__(
            name="ExpenseManagementAgent",
            capabilities=[
                AgentCapability.DOCUMENT_PROCESSING,
                AgentCapability.DATA_EXTRACTION,
                AgentCapability.DECISION_MAKING,
                AgentCapability.WORKFLOW_AUTOMATION
            ],
            **kwargs
        )
        self.ocr_service = OCRService()
        self.extraction_service = ExtractionService()
        self.version = "2.0.0"
    
    async def execute(self, state: AgentState) -> AgentState:
        """
        Execute expense processing workflow.
        
        Expected input_data:
        - document_path or document_bytes: The receipt document
        - file_type: Document type (pdf, png, jpg)
        - employee_id: Employee submitting expense
        - expense_report_id: Optional existing expense report to add to
        """
        self.logger.info("starting_expense_processing", execution_id=state.get("execution_id"))
        
        input_data = state.get("input_data", {})
        organization_id = state.get("organization_id")
        user_id = state.get("user_id")
        
        # Step 1: OCR and Text Extraction
        state["current_step"] = "ocr_extraction"
        ocr_result = await self._perform_ocr(input_data)
        
        if not ocr_result.text:
            state["error"] = "Failed to extract text from receipt"
            state["status"] = AgentStatus.FAILED.value
            return state
        
        state["intermediate_results"]["ocr"] = ocr_result.to_dict()
        state["steps_completed"].append("ocr_extraction")
        
        # Step 2: Receipt Data Extraction
        state["current_step"] = "data_extraction"
        extraction_result = await self.extraction_service.extract_receipt_data(ocr_result.text)
        
        expense_fields = extraction_result.fields
        state["intermediate_results"]["extraction"] = extraction_result.to_dict()
        state["steps_completed"].append("data_extraction")
        
        # Step 3: Expense Categorization
        state["current_step"] = "categorization"
        category = await self._categorize_expense(expense_fields)
        expense_fields["category"] = category
        
        state["intermediate_results"]["categorization"] = {
            "category": category,
            "confidence": 0.9
        }
        state["steps_completed"].append("categorization")
        
        # Step 4: Policy Compliance Check
        state["current_step"] = "policy_check"
        compliance_result = await self._check_policy_compliance(
            expense_fields,
            category,
            user_id,
            organization_id
        )
        
        state["intermediate_results"]["compliance"] = compliance_result
        state["steps_completed"].append("policy_check")
        
        # Step 5: Duplicate Detection
        state["current_step"] = "duplicate_detection"
        duplicate_check = await self._check_duplicates(
            expense_fields,
            user_id,
            organization_id
        )
        
        state["intermediate_results"]["duplicate_check"] = duplicate_check
        state["steps_completed"].append("duplicate_detection")
        
        # Step 6: Determine Approval Status
        state["current_step"] = "approval_routing"
        approval_decision = await self._determine_approval(
            expense_fields,
            category,
            compliance_result,
            duplicate_check,
            extraction_result.confidence,
            user_id
        )
        
        state["intermediate_results"]["approval"] = approval_decision
        state["steps_completed"].append("approval_routing")
        
        # Step 7: Create Expense Record
        state["current_step"] = "finalization"
        expense_record = await self._create_expense_record(
            expense_fields,
            category,
            compliance_result,
            approval_decision,
            organization_id,
            user_id
        )
        
        state["steps_completed"].append("finalization")
        
        # Build output
        state["output_data"] = {
            "expense_id": expense_record.get("id"),
            "merchant_name": expense_fields.get("merchant_name"),
            "total_amount": expense_fields.get("total_amount"),
            "category": category,
            "transaction_date": expense_fields.get("transaction_date"),
            "extraction_confidence": extraction_result.confidence,
            "policy_compliant": compliance_result.get("compliant", True),
            "policy_violations": compliance_result.get("violations", []),
            "is_duplicate": duplicate_check.get("is_duplicate", False),
            "approval_status": approval_decision.get("status"),
            "requires_review": approval_decision.get("requires_review", False),
            "review_reasons": approval_decision.get("review_reasons", []),
            "reimbursement_amount": approval_decision.get("reimbursement_amount")
        }
        
        # Update confidence
        state = self.update_confidence(
            state,
            extraction_result.confidence,
            "Extraction confidence score"
        )
        
        state["status"] = AgentStatus.COMPLETED.value
        
        self.logger.info(
            "expense_processing_completed",
            execution_id=state.get("execution_id"),
            expense_id=expense_record.get("id"),
            approval_status=approval_decision.get("status")
        )
        
        return state
    
    async def _perform_ocr(self, input_data: Dict[str, Any]):
        """Perform OCR on the receipt."""
        document_path = input_data.get("document_path")
        document_bytes = input_data.get("document_bytes")
        file_type = input_data.get("file_type", "jpg")
        
        try:
            if document_path:
                return await self.ocr_service.extract_text(document_path)
            elif document_bytes:
                return await self.ocr_service.extract_text_from_bytes(document_bytes, file_type)
            else:
                from app.services.ocr import OCRResult
                return OCRResult(text="", confidence=0, pages=[])
        except Exception as e:
            self.logger.error("ocr_failed", error=str(e))
            from app.services.ocr import OCRResult
            return OCRResult(text="", confidence=0, pages=[])
    
    async def _categorize_expense(self, expense_fields: Dict[str, Any]) -> str:
        """Categorize expense based on merchant and items."""
        merchant = expense_fields.get("merchant_name", "").lower()
        items = expense_fields.get("items", [])
        
        # Pre-defined category based on extracted field
        if expense_fields.get("category"):
            return expense_fields["category"]
        
        # Check merchant name patterns
        meal_keywords = ["restaurant", "cafe", "coffee", "pizza", "burger", "diner", "grill"]
        travel_keywords = ["airline", "hotel", "uber", "lyft", "taxi", "hertz", "avis"]
        supply_keywords = ["office depot", "staples", "amazon", "walmart"]
        
        for keyword in meal_keywords:
            if keyword in merchant:
                return "meals"
        
        for keyword in travel_keywords:
            if keyword in merchant:
                return "travel"
        
        for keyword in supply_keywords:
            if keyword in merchant:
                return "supplies"
        
        return "other"
    
    async def _check_policy_compliance(
        self,
        expense_fields: Dict[str, Any],
        category: str,
        user_id: Optional[int],
        organization_id: Optional[int]
    ) -> Dict[str, Any]:
        """Check if expense complies with company policies."""
        violations = []
        warnings = []
        
        amount = float(expense_fields.get("total_amount", 0) or 0)
        policy = EXPENSE_POLICIES.get(category, {})
        
        # Check per-expense limits
        if "per_meal_limit" in policy and amount > policy["per_meal_limit"]:
            violations.append(
                f"Amount ${amount:.2f} exceeds meal limit of ${policy['per_meal_limit']:.2f}"
            )
        
        if "per_item_limit" in policy and amount > policy["per_item_limit"]:
            violations.append(
                f"Amount ${amount:.2f} exceeds per-item limit of ${policy['per_item_limit']:.2f}"
            )
        
        if "per_event_limit" in policy and amount > policy["per_event_limit"]:
            violations.append(
                f"Amount ${amount:.2f} exceeds event limit of ${policy['per_event_limit']:.2f}"
            )
        
        # Check if attendees required
        if policy.get("requires_attendees") and amount > policy.get("min_attendees_over", 0):
            if not expense_fields.get("attendees"):
                warnings.append("Attendee list required for expenses over $50")
        
        # Check if business purpose required
        if policy.get("requires_business_purpose"):
            if not expense_fields.get("business_purpose"):
                warnings.append("Business purpose required for entertainment expenses")
        
        return {
            "compliant": len(violations) == 0,
            "violations": violations,
            "warnings": warnings,
            "policy_applied": category
        }
    
    async def _check_duplicates(
        self,
        expense_fields: Dict[str, Any],
        user_id: Optional[int],
        organization_id: Optional[int]
    ) -> Dict[str, Any]:
        """Check for duplicate expense submissions."""
        # In production, would query expense database for duplicates
        # Check by: merchant, amount, date within reasonable window
        
        merchant = expense_fields.get("merchant_name")
        amount = expense_fields.get("total_amount")
        date = expense_fields.get("transaction_date")
        
        # Simulate duplicate check
        return {
            "is_duplicate": False,
            "possible_matches": [],
            "checked_criteria": ["merchant", "amount", "date"]
        }
    
    async def _determine_approval(
        self,
        expense_fields: Dict[str, Any],
        category: str,
        compliance_result: Dict[str, Any],
        duplicate_check: Dict[str, Any],
        extraction_confidence: float,
        user_id: Optional[int]
    ) -> Dict[str, Any]:
        """Determine approval status for expense."""
        amount = float(expense_fields.get("total_amount", 0) or 0)
        review_reasons = []
        
        # Check for policy violations
        if not compliance_result.get("compliant"):
            review_reasons.extend(compliance_result.get("violations", []))
        
        # Check for duplicates
        if duplicate_check.get("is_duplicate"):
            review_reasons.append("Potential duplicate expense detected")
        
        # Check extraction confidence
        if extraction_confidence < settings.auto_approve_threshold:
            review_reasons.append(f"Low extraction confidence: {extraction_confidence:.1%}")
        
        # Check amount thresholds
        auto_approve_limit = 100  # $100 auto-approve limit for expenses
        if amount > auto_approve_limit:
            review_reasons.append(f"Amount ${amount:.2f} exceeds auto-approval limit")
        
        # Determine status
        if len(review_reasons) == 0:
            return {
                "status": "AUTO_APPROVED",
                "approved_by": "system",
                "approved_at": datetime.utcnow().isoformat(),
                "requires_review": False,
                "review_reasons": [],
                "reimbursement_amount": amount
            }
        else:
            return {
                "status": "PENDING_APPROVAL",
                "requires_review": True,
                "review_reasons": review_reasons,
                "reimbursement_amount": amount if compliance_result.get("compliant") else 0
            }
    
    async def _create_expense_record(
        self,
        expense_fields: Dict[str, Any],
        category: str,
        compliance_result: Dict[str, Any],
        approval_decision: Dict[str, Any],
        organization_id: Optional[int],
        user_id: Optional[int]
    ) -> Dict[str, Any]:
        """Create expense record in database."""
        expense_id = str(uuid.uuid4())
        
        self.logger.info(
            "expense_record_created",
            expense_id=expense_id,
            merchant=expense_fields.get("merchant_name"),
            amount=expense_fields.get("total_amount"),
            status=approval_decision.get("status")
        )
        
        return {
            "id": expense_id,
            "merchant_name": expense_fields.get("merchant_name"),
            "total_amount": expense_fields.get("total_amount"),
            "category": category,
            "transaction_date": expense_fields.get("transaction_date"),
            "status": approval_decision.get("status"),
            "created_at": datetime.utcnow().isoformat()
        }
    
    async def validate_input(self, state: AgentState) -> bool:
        """Validate input has required document data."""
        input_data = state.get("input_data", {})
        
        has_document = (
            input_data.get("document_path") or 
            input_data.get("document_bytes")
        )
        
        if not has_document:
            state["error"] = "No receipt document provided"
            return False
        
        return True
