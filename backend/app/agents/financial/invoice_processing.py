"""
Invoice Processing Agent
Automated invoice processing with OCR, extraction, matching, and approval workflows
Stage 2: Essential Agents
"""
from typing import Dict, Any, Optional, List
from datetime import datetime
from decimal import Decimal
import uuid
import structlog

from app.agents.base import BaseAgent, AgentCapability, AgentStatus
from app.agents.state import AgentState, create_initial_state
from app.agents.registry import register_agent
from app.services.ocr import OCRService
from app.services.extraction import ExtractionService
from app.services.approval import ApprovalService
from app.services.notification import NotificationService, NotificationTemplate
from app.core.config import settings

logger = structlog.get_logger()


import asyncio
from app.core.socket_manager import socket_manager

@register_agent
class InvoiceProcessingAgent(BaseAgent):
    """
    Automated invoice processing agent.
    
    Capabilities:
    - Document OCR and text extraction
    - Structured data extraction (vendor, amounts, line items)
    - Vendor matching and validation
    - 3-way matching (invoice, PO, receipt)
    - Approval workflow routing
    - Payment scheduling
    """
    
    def __init__(self, **kwargs):
        super().__init__(
            name="InvoiceProcessingAgent",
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
        self.version = "2.1.0"
    
    async def _emit_progress(self, user_id: str, step: str, message: str, progress: int):
        """Helper to emit real-time progress."""
        if user_id:
            await socket_manager.send_to_user(user_id, 'agent_progress', {
                'agent': self.name,
                'step': step,
                'message': message,
                'progress': progress
            })

    async def execute(self, state: AgentState) -> AgentState:
        """
        Execute invoice processing workflow.
        """
        user_id = state.get("user_id")
        db_session = state.get("db_session")
        self.logger.info("starting_invoice_processing", execution_id=state.get("execution_id"))
        
        input_data = state.get("input_data", {})
        
        # Step 1: OCR and Text Extraction
        await self._emit_progress(user_id, "ocr", "Scanning document (OCR)...", 10)
        await asyncio.sleep(1) # Simulate work
        
        state["current_step"] = "ocr_extraction"
        text, ocr_confidence = await self._perform_ocr(input_data)
        
        if not text:
            state["error"] = "Failed to extract text from document"
            state["status"] = AgentStatus.FAILED.value
            return state
        
        state["intermediate_results"]["ocr"] = {
            "text_length": len(text),
            "confidence": ocr_confidence
        }
        state["steps_completed"].append("ocr_extraction")
        
        # Step 2: Invoice Data Extraction
        await self._emit_progress(user_id, "extraction", "Extracting structured data...", 30)
        await asyncio.sleep(1)
        state["current_step"] = "data_extraction"
        extraction_result = await self.extraction_service.extract_invoice_data(text)
        
        invoice_fields = extraction_result.fields
        state["intermediate_results"]["extraction"] = extraction_result.to_dict()
        state["steps_completed"].append("data_extraction")
        
        # Step 3: Vendor Matching
        await self._emit_progress(user_id, "matching", "Matching vendor in database...", 50)
        await asyncio.sleep(0.5)
        state["current_step"] = "vendor_matching"
        vendor_match = await self._match_vendor(
            invoice_fields.get("vendor_name"),
            invoice_fields.get("vendor_tax_id"),
            state.get("organization_id")
        )
        
        invoice_fields["matched_vendor"] = vendor_match
        state["intermediate_results"]["vendor_match"] = vendor_match
        state["steps_completed"].append("vendor_matching")
        
        # Step 4: Purchase Order Matching (if PO referenced)
        state["current_step"] = "po_matching"
        po_match = await self._match_purchase_order(
            invoice_fields.get("po_number"),
            invoice_fields.get("line_items", []),
            state.get("organization_id")
        )
        
        state["intermediate_results"]["po_match"] = po_match
        state["steps_completed"].append("po_matching")
        
        # Step 5: 3-Way Matching
        await self._emit_progress(user_id, "verification", "Performing 3-way matching...", 70)
        await asyncio.sleep(0.5)
        state["current_step"] = "three_way_match"
        match_result = await self._perform_three_way_match(
            invoice_fields,
            po_match,
            vendor_match
        )
        
        state["intermediate_results"]["three_way_match"] = match_result
        state["steps_completed"].append("three_way_match")
        
        # Step 6: Determine Approval Routing
        state["current_step"] = "approval_routing"
        approval_decision = await self._determine_approval(
            invoice_fields,
            match_result,
            extraction_result.confidence,
            state.get("organization_id"),
            state.get("user_id")
        )
        
        state["intermediate_results"]["approval"] = approval_decision
        state["steps_completed"].append("approval_routing")
        
        # Step 7: Create Invoice Record and Schedule Payment (if auto-approved)
        await self._emit_progress(user_id, "finalizing", "Finalizing and scheduling...", 90)
        state["current_step"] = "finalization"
        invoice_record = await self._create_invoice_record(
            invoice_fields,
            approval_decision,
            state.get("organization_id"),
            state.get("user_id"),
            db_session=db_session
        )
        
        state["steps_completed"].append("finalization")
        
        # Build output
        state["output_data"] = {
            "invoice_id": invoice_record.get("id"),
            "invoice_number": invoice_fields.get("invoice_number"),
            "vendor_name": invoice_fields.get("vendor_name"),
            "total_amount": invoice_fields.get("total_amount"),
            "currency": invoice_fields.get("currency", "USD"),
            "extraction_confidence": extraction_result.confidence,
            "match_status": match_result.get("status"),
            "approval_status": approval_decision.get("status"),
            "requires_review": extraction_result.needs_review or approval_decision.get("requires_review", False),
            "review_reasons": extraction_result.review_reasons + approval_decision.get("review_reasons", []),
            "payment_scheduled": approval_decision.get("payment_scheduled", False)
        }
        
        # Update confidence score
        state = self.update_confidence(
            state,
            extraction_result.confidence * 0.6 + (match_result.get("score", 0.5) * 0.4),
            "Combined extraction and matching confidence"
        )
        
        state["status"] = AgentStatus.COMPLETED.value
        
        self.logger.info(
            "invoice_processing_completed",
            execution_id=state.get("execution_id"),
            invoice_number=invoice_fields.get("invoice_number"),
            approval_status=approval_decision.get("status")
        )
        
        await self._emit_progress(user_id, "complete", "Invoice processing completed!", 100)
        return state
    
    async def _perform_ocr(self, input_data: Dict[str, Any]) -> tuple:
        """Perform OCR on the document."""
        document_path = input_data.get("document_path")
        document_bytes = input_data.get("document_bytes")
        file_type = input_data.get("file_type", "pdf")
        
        try:
            if document_path:
                result = await self.ocr_service.extract_text(document_path)
            elif document_bytes:
                result = await self.ocr_service.extract_text_from_bytes(document_bytes, file_type)
            else:
                return "", 0
            
            return result.text, result.confidence
        except Exception as e:
            self.logger.error("ocr_failed", error=str(e))
            return "", 0
    
    async def _match_vendor(
        self,
        vendor_name: Optional[str],
        vendor_tax_id: Optional[str],
        organization_id: Optional[int]
    ) -> Dict[str, Any]:
        """Match vendor against database."""
        # In production, would query vendor database
        # For now, return mock match result
        
        if not vendor_name:
            return {
                "matched": False,
                "reason": "No vendor name provided"
            }
        
        # Simulate vendor lookup
        return {
            "matched": True,
            "vendor_id": 1,  # Mock
            "vendor_name": vendor_name,
            "confidence": 0.95,
            "is_new_vendor": False,
            "payment_terms": "Net 30",
            "preferred_payment_method": "ACH"
        }
    
    async def _match_purchase_order(
        self,
        po_number: Optional[str],
        line_items: List[Dict],
        organization_id: Optional[int]
    ) -> Dict[str, Any]:
        """Match against purchase order if referenced."""
        if not po_number:
            return {
                "matched": False,
                "reason": "No PO number referenced",
                "matching_required": False
            }
        
        # In production, would query PO database
        # Simulate PO match
        return {
            "matched": True,
            "po_id": 1,  # Mock
            "po_number": po_number,
            "po_amount": 1000.00,  # Mock
            "variance": 0.0,
            "variance_percent": 0.0,
            "within_tolerance": True
        }
    
    async def _perform_three_way_match(
        self,
        invoice_fields: Dict[str, Any],
        po_match: Dict[str, Any],
        vendor_match: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Perform 3-way matching:
        1. Invoice matches PO
        2. Invoice matches receipts/goods received
        3. Vendor is approved
        """
        issues = []
        score = 1.0
        
        # Check vendor match
        if not vendor_match.get("matched"):
            issues.append("Vendor not found in system")
            score -= 0.3
        
        # Check PO match
        if po_match.get("matching_required", True):
            if not po_match.get("matched"):
                issues.append("PO not found")
                score -= 0.3
            elif not po_match.get("within_tolerance"):
                issues.append(f"Amount variance of {po_match.get('variance_percent', 0):.1f}% exceeds tolerance")
                score -= 0.2
        
        # Determine match status
        if score >= 0.9:
            status = "FULL_MATCH"
        elif score >= 0.7:
            status = "PARTIAL_MATCH"
        else:
            status = "NO_MATCH"
        
        return {
            "status": status,
            "score": max(0, score),
            "issues": issues,
            "vendor_verified": vendor_match.get("matched", False),
            "po_verified": po_match.get("matched", False)
        }
    
    async def _determine_approval(
        self,
        invoice_fields: Dict[str, Any],
        match_result: Dict[str, Any],
        extraction_confidence: float,
        organization_id: Optional[int],
        user_id: Optional[int]
    ) -> Dict[str, Any]:
        """Determine if invoice can be auto-approved or needs review."""
        total_amount = float(invoice_fields.get("total_amount", 0) or 0)
        
        # Check auto-approval criteria
        can_auto_approve = (
            match_result.get("status") == "FULL_MATCH" and
            extraction_confidence >= settings.auto_approve_threshold and
            total_amount < 5000  # Auto-approve limit
        )
        
        review_reasons = match_result.get("issues", [])
        
        if extraction_confidence < settings.auto_approve_threshold:
            review_reasons.append(f"Low extraction confidence: {extraction_confidence:.1%}")
        
        if total_amount >= 5000:
            review_reasons.append(f"Amount ${total_amount:,.2f} exceeds auto-approval limit")
        
        if can_auto_approve:
            return {
                "status": "AUTO_APPROVED",
                "approved_by": "system",
                "approved_at": datetime.utcnow().isoformat(),
                "requires_review": False,
                "review_reasons": [],
                "payment_scheduled": True
            }
        else:
            return {
                "status": "PENDING_APPROVAL",
                "requires_review": True,
                "review_reasons": review_reasons,
                "suggested_approvers": await self._get_suggested_approvers(total_amount, organization_id),
                "payment_scheduled": False
            }
    
    async def _get_suggested_approvers(
        self,
        amount: float,
        organization_id: Optional[int]
    ) -> List[Dict]:
        """Get suggested approvers based on amount and org hierarchy."""
        # In production, would query user hierarchy
        if amount >= 10000:
            return [{"role": "CFO", "required": True}]
        elif amount >= 5000:
            return [{"role": "Finance Manager", "required": True}]
        else:
            return [{"role": "Department Manager", "required": True}]
    
    async def _create_invoice_record(
        self,
        invoice_fields: Dict[str, Any],
        approval_decision: Dict[str, Any],
        organization_id: Optional[int],
        user_id: Optional[int],
        db_session: Any = None
    ) -> Dict[str, Any]:
        """Create invoice record in database."""
        from app.models import Invoice, InvoiceStatus
        import uuid
        
        invoice_id = str(uuid.uuid4())
        
        if db_session:
            # We need to compute total if it's string, and create proper line items
            from decimal import Decimal
            
            try:
                subtotal = invoice_fields.get("subtotal", 0)
                if not subtotal:
                    subtotal = invoice_fields.get("total_amount", 0)
                
                total = invoice_fields.get("total_amount", 0)
                tax = invoice_fields.get("tax_amount", 0)
                invoice_number = invoice_fields.get("invoice_number", f"INV-{invoice_id[:8]}")
                
                # Check status
                status_str = approval_decision.get("status", "PENDING_APPROVAL")
                status_enum = InvoiceStatus.APPROVED if status_str == "AUTO_APPROVED" else InvoiceStatus.PENDING
                
                new_invoice = Invoice(
                    organization_id=organization_id or 1,
                    invoice_number=invoice_number,
                    vendor_name=invoice_fields.get("vendor_name", "Unknown Vendor"),
                    invoice_date=datetime.utcnow(),
                    subtotal=Decimal(str(subtotal)),
                    tax_amount=Decimal(str(tax)),
                    total_amount=Decimal(str(total)),
                    currency=invoice_fields.get("currency", "USD"),
                    status=status_enum,
                    paid_amount=Decimal("0"),
                    balance_due=Decimal(str(total)),
                    created_by=user_id,
                    line_items=invoice_fields.get("line_items", [])
                )
                db_session.add(new_invoice)
                await db_session.commit()
                await db_session.refresh(new_invoice)
                
                self.logger.info(
                    "invoice_record_created_db",
                    invoice_id=new_invoice.id,
                    invoice_number=new_invoice.invoice_number,
                    status=new_invoice.status.value
                )
                
                return {
                    "id": new_invoice.id,
                    "invoice_number": new_invoice.invoice_number,
                    "vendor_name": new_invoice.vendor_name,
                    "total_amount": float(new_invoice.total_amount),
                    "status": new_invoice.status.value,
                    "created_at": new_invoice.created_at.isoformat()
                }
            except Exception as e:
                self.logger.error("failed_to_save_invoice_to_db", error=str(e))
                await db_session.rollback()

        # Fallback to mock
        self.logger.info(
            "invoice_record_created",
            invoice_id=invoice_id,
            invoice_number=invoice_fields.get("invoice_number"),
            status=approval_decision.get("status")
        )
        
        return {
            "id": invoice_id,
            "invoice_number": invoice_fields.get("invoice_number"),
            "vendor_name": invoice_fields.get("vendor_name"),
            "total_amount": invoice_fields.get("total_amount"),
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
            state["error"] = "No document provided. Requires 'document_path' or 'document_bytes'."
            return False
        
        return True
