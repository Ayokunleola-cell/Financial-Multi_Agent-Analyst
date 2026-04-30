"""
Accounts Receivable Agent
Invoice generation, payment tracking, and automated collections
Stage 2: Essential Agents
"""
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from decimal import Decimal
import uuid
import structlog

from app.agents.base import BaseAgent, AgentCapability, AgentStatus
from app.agents.state import AgentState
from app.agents.registry import register_agent
from app.services.notification import NotificationService, NotificationTemplate
from app.core.config import settings

logger = structlog.get_logger()


# Collection reminder templates
REMINDER_TEMPLATES = {
    "gentle": {
        "days_overdue": 7,
        "tone": "friendly",
        "subject": "Friendly Payment Reminder",
        "actions": ["send_email"]
    },
    "firm": {
        "days_overdue": 14,
        "tone": "professional",
        "subject": "Payment Past Due Notice",
        "actions": ["send_email", "log_call"]
    },
    "urgent": {
        "days_overdue": 30,
        "tone": "urgent",
        "subject": "URGENT: Payment Required",
        "actions": ["send_email", "call", "escalate"]
    },
    "final": {
        "days_overdue": 60,
        "tone": "final",
        "subject": "Final Notice Before Collections",
        "actions": ["send_email", "call", "collections_referral"]
    }
}


@register_agent
class AccountsReceivableAgent(BaseAgent):
    """
    Accounts Receivable management agent.
    
    Capabilities:
    - Generate customer invoices
    - Track payment status
    - Automated collections workflow
    - Payment reminders
    - Customer communication history
    - Aging reports
    """
    
    def __init__(self, **kwargs):
        super().__init__(
            name="AccountsReceivableAgent",
            capabilities=[
                AgentCapability.FINANCIAL_ANALYSIS,
                AgentCapability.WORKFLOW_AUTOMATION,
                AgentCapability.REPORTING
            ],
            **kwargs
        )
        self.notification_service = NotificationService()
        self.version = "2.0.0"
    
    async def execute(self, state: AgentState) -> AgentState:
        """
        Execute AR workflow based on action.
        
        Expected input_data:
        - action: "generate_invoice" | "track_payment" | "collections" | "aging_report"
        - For generate_invoice: customer_id, line_items, payment_terms
        - For track_payment: invoice_id, payment_info
        - For collections: process overdue invoices
        - For aging_report: generate aging analysis
        """
        self.logger.info("starting_ar_workflow", execution_id=state.get("execution_id"))
        
        input_data = state.get("input_data", {})
        action = input_data.get("action", "collections")
        organization_id = state.get("organization_id")
        
        state["current_step"] = action
        
        if action == "generate_invoice":
            result = await self._generate_invoice(input_data, organization_id)
        elif action == "track_payment":
            result = await self._track_payment(input_data, organization_id)
        elif action == "collections":
            result = await self._run_collections_workflow(input_data, organization_id)
        elif action == "aging_report":
            result = await self._generate_aging_report(input_data, organization_id)
        else:
            result = {"error": f"Unknown action: {action}"}
        
        state["steps_completed"].append(action)
        state["output_data"] = result
        state["status"] = AgentStatus.COMPLETED.value
        
        return state
    
    async def _generate_invoice(
        self,
        input_data: Dict[str, Any],
        organization_id: Optional[int]
    ) -> Dict[str, Any]:
        """Generate a customer invoice."""
        self.logger.info("generating_invoice")
        
        customer_id = input_data.get("customer_id")
        line_items = input_data.get("line_items", [])
        payment_terms = input_data.get("payment_terms", "Net 30")
        
        if not customer_id or not line_items:
            return {"error": "customer_id and line_items are required"}
        
        # Calculate totals
        subtotal = sum(
            float(item.get("quantity", 1)) * float(item.get("unit_price", 0))
            for item in line_items
        )
        tax_rate = input_data.get("tax_rate", 0.0825)  # Default 8.25%
        tax_amount = subtotal * tax_rate
        total_amount = subtotal + tax_amount
        
        # Determine due date
        terms_days = {
            "Net 15": 15,
            "Net 30": 30,
            "Net 45": 45,
            "Net 60": 60,
            "Due on Receipt": 0
        }
        days = terms_days.get(payment_terms, 30)
        due_date = datetime.utcnow() + timedelta(days=days)
        
        # Generate invoice
        invoice_id = str(uuid.uuid4())
        invoice_number = f"INV-{datetime.utcnow().strftime('%Y%m%d')}-{str(uuid.uuid4())[:6].upper()}"
        
        invoice = {
            "id": invoice_id,
            "invoice_number": invoice_number,
            "customer_id": customer_id,
            "invoice_date": datetime.utcnow().isoformat(),
            "due_date": due_date.isoformat(),
            "payment_terms": payment_terms,
            "line_items": line_items,
            "subtotal": round(subtotal, 2),
            "tax_rate": tax_rate,
            "tax_amount": round(tax_amount, 2),
            "total_amount": round(total_amount, 2),
            "currency": input_data.get("currency", "USD"),
            "status": "SENT",
            "amount_paid": 0,
            "balance_due": round(total_amount, 2)
        }
        
        # Send invoice to customer
        await self._send_invoice_notification(invoice, customer_id)
        
        self.logger.info(
            "invoice_generated",
            invoice_number=invoice_number,
            total_amount=total_amount
        )
        
        return invoice
    
    async def _track_payment(
        self,
        input_data: Dict[str, Any],
        organization_id: Optional[int]
    ) -> Dict[str, Any]:
        """Record a payment against an invoice."""
        self.logger.info("tracking_payment")
        
        invoice_id = input_data.get("invoice_id")
        payment_amount = float(input_data.get("payment_amount", 0))
        payment_date = input_data.get("payment_date", datetime.utcnow().isoformat())
        payment_method = input_data.get("payment_method", "check")
        reference_number = input_data.get("reference_number")
        
        if not invoice_id or not payment_amount:
            return {"error": "invoice_id and payment_amount are required"}
        
        # In production, would fetch actual invoice and update
        # Simulating payment application
        payment = {
            "id": str(uuid.uuid4()),
            "invoice_id": invoice_id,
            "payment_amount": payment_amount,
            "payment_date": payment_date,
            "payment_method": payment_method,
            "reference_number": reference_number,
            "applied_at": datetime.utcnow().isoformat()
        }
        
        # Determine if invoice is fully paid
        # In production, would calculate from actual invoice balance
        invoice_balance = input_data.get("invoice_balance", payment_amount)
        new_balance = invoice_balance - payment_amount
        
        invoice_status = "PAID" if new_balance <= 0 else "PARTIAL"
        
        self.logger.info(
            "payment_recorded",
            invoice_id=invoice_id,
            payment_amount=payment_amount,
            new_status=invoice_status
        )
        
        return {
            "payment": payment,
            "invoice_id": invoice_id,
            "new_balance": max(0, new_balance),
            "invoice_status": invoice_status
        }
    
    async def _run_collections_workflow(
        self,
        input_data: Dict[str, Any],
        organization_id: Optional[int]
    ) -> Dict[str, Any]:
        """
        Run automated collections workflow for overdue invoices.
        """
        self.logger.info("running_collections_workflow")
        
        # Get overdue invoices (simulated)
        overdue_invoices = await self._get_overdue_invoices(organization_id)
        
        actions_taken = []
        
        for invoice in overdue_invoices:
            days_overdue = invoice.get("days_overdue", 0)
            customer_id = invoice.get("customer_id")
            
            # Determine reminder stage
            reminder_type = self._get_reminder_type(days_overdue)
            
            if not reminder_type:
                continue
            
            template = REMINDER_TEMPLATES[reminder_type]
            
            # Get customer info (simulated)
            customer = await self._get_customer_info(customer_id)
            
            # Check communication history to avoid over-contacting
            last_contact = await self._get_last_contact(invoice["id"])
            if last_contact and (datetime.utcnow() - last_contact).days < 7:
                continue  # Don't contact more than weekly
            
            # Execute reminder actions
            for action in template["actions"]:
                if action == "send_email":
                    await self._send_collection_email(
                        customer,
                        invoice,
                        reminder_type
                    )
                    actions_taken.append({
                        "invoice_id": invoice["id"],
                        "action": "email",
                        "type": reminder_type
                    })
                
                elif action == "escalate":
                    await self._escalate_to_manager(invoice)
                    actions_taken.append({
                        "invoice_id": invoice["id"],
                        "action": "escalate",
                        "type": reminder_type
                    })
                
                elif action == "collections_referral":
                    await self._refer_to_collections(invoice, customer)
                    actions_taken.append({
                        "invoice_id": invoice["id"],
                        "action": "collections_referral",
                        "type": reminder_type
                    })
        
        return {
            "invoices_processed": len(overdue_invoices),
            "actions_taken": actions_taken,
            "summary": {
                "emails_sent": len([a for a in actions_taken if a["action"] == "email"]),
                "escalations": len([a for a in actions_taken if a["action"] == "escalate"]),
                "collections_referrals": len([a for a in actions_taken if a["action"] == "collections_referral"])
            }
        }
    
    async def _generate_aging_report(
        self,
        input_data: Dict[str, Any],
        organization_id: Optional[int]
    ) -> Dict[str, Any]:
        """Generate AR aging report."""
        self.logger.info("generating_aging_report")
        
        # In production, would query actual invoice data
        # Simulating aging buckets
        aging_data = {
            "as_of_date": datetime.utcnow().isoformat(),
            "buckets": {
                "current": {
                    "amount": 50000.00,
                    "count": 25,
                    "percentage": 40
                },
                "1_30_days": {
                    "amount": 35000.00,
                    "count": 15,
                    "percentage": 28
                },
                "31_60_days": {
                    "amount": 20000.00,
                    "count": 8,
                    "percentage": 16
                },
                "61_90_days": {
                    "amount": 12000.00,
                    "count": 5,
                    "percentage": 10
                },
                "over_90_days": {
                    "amount": 8000.00,
                    "count": 3,
                    "percentage": 6
                }
            },
            "total_receivables": 125000.00,
            "total_overdue": 75000.00,
            "overdue_percentage": 60,
            "average_days_outstanding": 32,
            "top_delinquent_customers": [
                {"customer_id": 1, "name": "Acme Corp", "balance": 15000},
                {"customer_id": 2, "name": "TechStart Inc", "balance": 8000},
                {"customer_id": 3, "name": "Global Industries", "balance": 5000}
            ]
        }
        
        return aging_data
    
    async def _get_overdue_invoices(
        self,
        organization_id: Optional[int]
    ) -> List[Dict[str, Any]]:
        """Get list of overdue invoices."""
        # Simulated overdue invoices
        return [
            {
                "id": "inv-001",
                "invoice_number": "INV-2024-0001",
                "customer_id": 1,
                "total_amount": 5000.00,
                "balance_due": 5000.00,
                "due_date": (datetime.utcnow() - timedelta(days=8)).isoformat(),
                "days_overdue": 8
            },
            {
                "id": "inv-002",
                "invoice_number": "INV-2024-0002",
                "customer_id": 2,
                "total_amount": 3500.00,
                "balance_due": 3500.00,
                "due_date": (datetime.utcnow() - timedelta(days=35)).isoformat(),
                "days_overdue": 35
            }
        ]
    
    async def _get_customer_info(self, customer_id: int) -> Dict[str, Any]:
        """Get customer information."""
        # Simulated customer data
        return {
            "id": customer_id,
            "name": f"Customer {customer_id}",
            "email": f"customer{customer_id}@example.com",
            "phone": "555-0100",
            "payment_history": "good"
        }
    
    async def _get_last_contact(self, invoice_id: str) -> Optional[datetime]:
        """Get last contact date for an invoice."""
        # In production, would query communication log
        return None
    
    def _get_reminder_type(self, days_overdue: int) -> Optional[str]:
        """Determine reminder type based on days overdue."""
        if days_overdue >= 60:
            return "final"
        elif days_overdue >= 30:
            return "urgent"
        elif days_overdue >= 14:
            return "firm"
        elif days_overdue >= 7:
            return "gentle"
        return None
    
    async def _send_collection_email(
        self,
        customer: Dict,
        invoice: Dict,
        reminder_type: str
    ):
        """Send collection reminder email."""
        template = NotificationTemplate.PAYMENT_DUE
        if reminder_type in ["urgent", "final"]:
            template = NotificationTemplate.PAYMENT_OVERDUE
        
        await self.notification_service.send_notification(
            recipient=customer.get("email"),
            template=template,
            data={
                "invoice_number": invoice.get("invoice_number"),
                "total_amount": invoice.get("balance_due"),
                "due_date": invoice.get("due_date"),
                "days_overdue": invoice.get("days_overdue"),
                "customer_name": customer.get("name")
            }
        )
    
    async def _send_invoice_notification(
        self,
        invoice: Dict,
        customer_id: int
    ):
        """Send invoice to customer."""
        customer = await self._get_customer_info(customer_id)
        
        await self.notification_service.send_notification(
            recipient=customer.get("email"),
            template=NotificationTemplate.INVOICE_PROCESSED,
            data={
                "invoice_number": invoice.get("invoice_number"),
                "vendor_name": "Your Company",  # Would come from org settings
                "total_amount": invoice.get("total_amount"),
                "status": "New Invoice",
                "view_url": f"/invoices/{invoice.get('id')}"
            }
        )
    
    async def _escalate_to_manager(self, invoice: Dict):
        """Escalate overdue invoice to manager."""
        self.logger.warning(
            "invoice_escalated",
            invoice_id=invoice.get("id"),
            days_overdue=invoice.get("days_overdue")
        )
    
    async def _refer_to_collections(self, invoice: Dict, customer: Dict):
        """Refer invoice to external collections."""
        self.logger.warning(
            "invoice_referred_to_collections",
            invoice_id=invoice.get("id"),
            customer_id=customer.get("id"),
            balance=invoice.get("balance_due")
        )
