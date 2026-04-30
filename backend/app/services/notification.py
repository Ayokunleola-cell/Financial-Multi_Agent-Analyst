"""
Notification Service - Email and notification management
Stage 2: Essential Agents
"""
from typing import Dict, Any, List, Optional
from enum import Enum
import structlog

from app.core.config import settings

logger = structlog.get_logger()


class NotificationType(str, Enum):
    """Types of notifications."""
    EMAIL = "email"
    IN_APP = "in_app"
    SLACK = "slack"
    WEBHOOK = "webhook"


class NotificationPriority(str, Enum):
    """Notification priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class NotificationTemplate(str, Enum):
    """Pre-defined notification templates."""
    INVOICE_PROCESSED = "invoice_processed"
    INVOICE_NEEDS_REVIEW = "invoice_needs_review"
    INVOICE_APPROVED = "invoice_approved"
    INVOICE_REJECTED = "invoice_rejected"
    EXPENSE_SUBMITTED = "expense_submitted"
    EXPENSE_APPROVED = "expense_approved"
    EXPENSE_REJECTED = "expense_rejected"
    PAYMENT_DUE = "payment_due"
    PAYMENT_OVERDUE = "payment_overdue"
    AGENT_COMPLETED = "agent_completed"
    AGENT_FAILED = "agent_failed"
    REVIEW_ASSIGNED = "review_assigned"


class NotificationService:
    """
    Centralized notification service for all system notifications.
    Supports email, in-app, Slack, and webhook notifications.
    """
    
    def __init__(self):
        self.logger = logger.bind(service="notification")
        self.templates = self._load_templates()
    
    async def send_notification(
        self,
        recipient: str,
        template: NotificationTemplate,
        data: Dict[str, Any],
        channels: List[NotificationType] = None,
        priority: NotificationPriority = NotificationPriority.NORMAL
    ) -> Dict[str, bool]:
        """
        Send notification via specified channels.
        
        Args:
            recipient: Email or user ID
            template: Notification template to use
            data: Data to populate template
            channels: List of notification channels
            priority: Notification priority
            
        Returns:
            Dict with success status per channel
        """
        channels = channels or [NotificationType.EMAIL]
        results = {}
        
        # Get template content
        subject, body = self._render_template(template, data)
        
        for channel in channels:
            try:
                if channel == NotificationType.EMAIL:
                    results[channel.value] = await self._send_email(recipient, subject, body, priority)
                elif channel == NotificationType.IN_APP:
                    results[channel.value] = await self._create_in_app_notification(recipient, subject, body, data)
                elif channel == NotificationType.SLACK:
                    results[channel.value] = await self._send_slack(recipient, subject, body)
                elif channel == NotificationType.WEBHOOK:
                    results[channel.value] = await self._send_webhook(recipient, template, data)
            except Exception as e:
                self.logger.error(
                    "notification_failed",
                    channel=channel.value,
                    recipient=recipient,
                    error=str(e)
                )
                results[channel.value] = False
        
        return results
    
    async def send_approval_request(
        self,
        approver_email: str,
        item_type: str,
        item_id: str,
        details: Dict[str, Any],
        requestor: str = None
    ) -> bool:
        """Send approval request notification."""
        self.logger.info(
            "sending_approval_request",
            approver=approver_email,
            item_type=item_type,
            item_id=item_id
        )
        
        data = {
            "item_type": item_type,
            "item_id": item_id,
            "requestor": requestor or "System",
            "amount": details.get("amount"),
            "description": details.get("description"),
            "vendor": details.get("vendor_name"),
            "approval_url": f"{settings.frontend_url}/review/{item_id}"
        }
        
        template = NotificationTemplate.INVOICE_NEEDS_REVIEW
        if item_type == "expense":
            template = NotificationTemplate.EXPENSE_SUBMITTED
        
        result = await self.send_notification(
            recipient=approver_email,
            template=template,
            data=data,
            channels=[NotificationType.EMAIL, NotificationType.IN_APP],
            priority=NotificationPriority.HIGH
        )
        
        return all(result.values())
    
    async def send_collection_reminder(
        self,
        customer_email: str,
        invoice_details: Dict[str, Any],
        reminder_type: str = "gentle"
    ) -> bool:
        """Send collection reminder for overdue invoices."""
        self.logger.info(
            "sending_collection_reminder",
            customer=customer_email,
            invoice=invoice_details.get("invoice_number"),
            type=reminder_type
        )
        
        if reminder_type == "gentle":
            template = NotificationTemplate.PAYMENT_DUE
        else:
            template = NotificationTemplate.PAYMENT_OVERDUE
        
        result = await self.send_notification(
            recipient=customer_email,
            template=template,
            data=invoice_details,
            channels=[NotificationType.EMAIL],
            priority=NotificationPriority.HIGH if reminder_type == "urgent" else NotificationPriority.NORMAL
        )
        
        return result.get(NotificationType.EMAIL.value, False)
    
    async def _send_email(
        self,
        recipient: str,
        subject: str,
        body: str,
        priority: NotificationPriority
    ) -> bool:
        """Send email notification."""
        self.logger.info("sending_email", recipient=recipient, subject=subject)
        
        # In production, integrate with SendGrid, AWS SES, etc.
        # For now, just log the email
        self.logger.info(
            "email_would_be_sent",
            to=recipient,
            subject=subject,
            body_preview=body[:200] if body else ""
        )
        
        return True
    
    async def _create_in_app_notification(
        self,
        user_id: str,
        title: str,
        message: str,
        data: Dict[str, Any]
    ) -> bool:
        """Create in-app notification."""
        self.logger.info("creating_in_app_notification", user_id=user_id)
        
        # TODO: Store in database and push via WebSocket
        return True
    
    async def _send_slack(
        self,
        channel: str,
        title: str,
        message: str
    ) -> bool:
        """Send Slack notification."""
        self.logger.info("sending_slack", channel=channel)
        
        # TODO: Integrate with Slack API
        return True
    
    async def _send_webhook(
        self,
        url: str,
        event_type: NotificationTemplate,
        data: Dict[str, Any]
    ) -> bool:
        """Send webhook notification."""
        self.logger.info("sending_webhook", url=url, event=event_type.value)
        
        import httpx
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    json={
                        "event": event_type.value,
                        "data": data,
                        "timestamp": str(__import__("datetime").datetime.utcnow().isoformat())
                    },
                    timeout=10
                )
                return response.status_code < 400
        except Exception as e:
            self.logger.error("webhook_failed", url=url, error=str(e))
            return False
    
    def _load_templates(self) -> Dict[str, Dict[str, str]]:
        """Load notification templates."""
        return {
            NotificationTemplate.INVOICE_PROCESSED: {
                "subject": "Invoice {invoice_number} Processed Successfully",
                "body": """
                Your invoice has been processed successfully.
                
                Invoice Number: {invoice_number}
                Vendor: {vendor_name}
                Amount: ${total_amount}
                Status: {status}
                
                View details: {view_url}
                """
            },
            NotificationTemplate.INVOICE_NEEDS_REVIEW: {
                "subject": "Action Required: Invoice {invoice_number} Needs Review",
                "body": """
                An invoice requires your review and approval.
                
                Invoice Number: {invoice_number}
                Vendor: {vendor_name}
                Amount: ${amount}
                Submitted by: {requestor}
                
                Reason for review: {review_reason}
                
                Approve or reject: {approval_url}
                """
            },
            NotificationTemplate.INVOICE_APPROVED: {
                "subject": "Invoice {invoice_number} Approved",
                "body": """
                Invoice {invoice_number} has been approved.
                
                Approved by: {approver}
                Amount: ${total_amount}
                Payment scheduled for: {payment_date}
                """
            },
            NotificationTemplate.EXPENSE_SUBMITTED: {
                "subject": "Expense Report Submitted for Approval",
                "body": """
                A new expense report has been submitted for your approval.
                
                Employee: {employee_name}
                Amount: ${total_amount}
                Category: {category}
                Description: {description}
                
                Review: {approval_url}
                """
            },
            NotificationTemplate.PAYMENT_DUE: {
                "subject": "Payment Reminder: Invoice {invoice_number}",
                "body": """
                This is a friendly reminder that payment is due for:
                
                Invoice Number: {invoice_number}
                Amount: ${total_amount}
                Due Date: {due_date}
                
                Please remit payment at your earliest convenience.
                """
            },
            NotificationTemplate.PAYMENT_OVERDUE: {
                "subject": "URGENT: Overdue Payment - Invoice {invoice_number}",
                "body": """
                Your payment is now overdue.
                
                Invoice Number: {invoice_number}
                Amount: ${total_amount}
                Due Date: {due_date}
                Days Overdue: {days_overdue}
                
                Please arrange payment immediately to avoid service interruption.
                """
            }
        }
    
    def _render_template(
        self,
        template: NotificationTemplate,
        data: Dict[str, Any]
    ) -> tuple:
        """Render template with data."""
        template_data = self.templates.get(template, {
            "subject": str(template.value),
            "body": str(data)
        })
        
        subject = template_data["subject"]
        body = template_data["body"]
        
        # Replace placeholders
        for key, value in data.items():
            placeholder = "{" + key + "}"
            subject = subject.replace(placeholder, str(value) if value else "")
            body = body.replace(placeholder, str(value) if value else "")
        
        return subject, body
