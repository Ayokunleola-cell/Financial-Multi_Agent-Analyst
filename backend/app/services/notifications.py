"""
Notification Service
Handles email and Slack notifications for the financial platform.
"""
import asyncio
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from enum import Enum
from datetime import datetime
import structlog
from pydantic import BaseModel, EmailStr

from app.core.config import settings

logger = structlog.get_logger()


class NotificationType(str, Enum):
    """Types of notifications."""
    INVOICE_PENDING = "invoice_pending"
    INVOICE_APPROVED = "invoice_approved"
    INVOICE_REJECTED = "invoice_rejected"
    EXPENSE_SUBMITTED = "expense_submitted"
    EXPENSE_APPROVED = "expense_approved"
    EXPENSE_REJECTED = "expense_rejected"
    DOCUMENT_PROCESSED = "document_processed"
    REVIEW_ASSIGNED = "review_assigned"
    REVIEW_ESCALATED = "review_escalated"
    PAYMENT_DUE = "payment_due"
    PAYMENT_OVERDUE = "payment_overdue"
    AGENT_COMPLETED = "agent_completed"
    AGENT_FAILED = "agent_failed"


class NotificationPriority(str, Enum):
    """Notification priority levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class NotificationChannel(str, Enum):
    """Available notification channels."""
    EMAIL = "email"
    SLACK = "slack"
    IN_APP = "in_app"
    SMS = "sms"


class NotificationRequest(BaseModel):
    """Request model for sending notifications."""
    notification_type: NotificationType
    recipient_id: Optional[int] = None
    recipient_email: Optional[str] = None
    recipient_slack_id: Optional[str] = None
    subject: str
    body: str
    priority: NotificationPriority = NotificationPriority.MEDIUM
    channels: List[NotificationChannel] = [NotificationChannel.EMAIL]
    metadata: Dict[str, Any] = {}


class NotificationResult(BaseModel):
    """Result of a notification send attempt."""
    success: bool
    channel: NotificationChannel
    message_id: Optional[str] = None
    error: Optional[str] = None
    sent_at: datetime = datetime.utcnow()


class NotificationProvider(ABC):
    """Abstract base class for notification providers."""
    
    @abstractmethod
    async def send(self, request: NotificationRequest) -> NotificationResult:
        """Send a notification."""
        pass
    
    @abstractmethod
    async def validate_config(self) -> bool:
        """Validate provider configuration."""
        pass


class EmailProvider(NotificationProvider):
    """Email notification provider using SMTP."""
    
    def __init__(self):
        self.smtp_host = getattr(settings, 'smtp_host', 'localhost')
        self.smtp_port = getattr(settings, 'smtp_port', 587)
        self.smtp_user = getattr(settings, 'smtp_user', '')
        self.smtp_password = getattr(settings, 'smtp_password', '')
        self.from_email = getattr(settings, 'from_email', 'noreply@stoicism.ai')
        self.from_name = "Stoicism Platform"
    
    async def validate_config(self) -> bool:
        """Validate email configuration."""
        return bool(self.smtp_host and self.smtp_port)
    
    async def send(self, request: NotificationRequest) -> NotificationResult:
        """Send email notification."""
        if not request.recipient_email:
            return NotificationResult(
                success=False,
                channel=NotificationChannel.EMAIL,
                error="No recipient email provided"
            )
        
        try:
            # In production, use aiosmtplib for async email sending
            # For now, we'll simulate the email send
            import uuid
            
            email_content = self._build_email_content(request)
            
            # Simulate sending
            logger.info(
                "email_sent",
                to=request.recipient_email,
                subject=request.subject,
                notification_type=request.notification_type.value
            )
            
            return NotificationResult(
                success=True,
                channel=NotificationChannel.EMAIL,
                message_id=str(uuid.uuid4())
            )
        except Exception as e:
            logger.error("email_send_failed", error=str(e))
            return NotificationResult(
                success=False,
                channel=NotificationChannel.EMAIL,
                error=str(e)
            )
    
    def _build_email_content(self, request: NotificationRequest) -> str:
        """Build HTML email content."""
        template = EMAIL_TEMPLATES.get(request.notification_type)
        if template:
            return template.format(
                subject=request.subject,
                body=request.body,
                **request.metadata
            )
        return f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); padding: 20px; text-align: center;">
                <h1 style="color: white; margin: 0;">Stoicism</h1>
            </div>
            <div style="padding: 30px; background: #f5f5f5;">
                <h2 style="color: #333;">{request.subject}</h2>
                <p style="color: #666; line-height: 1.6;">{request.body}</p>
            </div>
            <div style="padding: 20px; text-align: center; color: #999; font-size: 12px;">
                This is an automated message from Stoicism Financial Platform.
            </div>
        </body>
        </html>
        """


class SlackProvider(NotificationProvider):
    """Slack notification provider using webhooks."""
    
    def __init__(self):
        self.webhook_url = getattr(settings, 'slack_webhook_url', '')
        self.default_channel = getattr(settings, 'slack_default_channel', '#financial-alerts')
        self.bot_name = "Stoicism Bot"
        self.bot_icon = ":robot_face:"
    
    async def validate_config(self) -> bool:
        """Validate Slack configuration."""
        return bool(self.webhook_url)
    
    async def send(self, request: NotificationRequest) -> NotificationResult:
        """Send Slack notification."""
        try:
            import aiohttp
            import uuid
            
            payload = self._build_slack_message(request)
            
            if not self.webhook_url:
                # Simulate if no webhook configured
                logger.info(
                    "slack_notification_simulated",
                    channel=self.default_channel,
                    notification_type=request.notification_type.value
                )
                return NotificationResult(
                    success=True,
                    channel=NotificationChannel.SLACK,
                    message_id=str(uuid.uuid4())
                )
            
            async with aiohttp.ClientSession() as session:
                async with session.post(self.webhook_url, json=payload) as response:
                    if response.status == 200:
                        return NotificationResult(
                            success=True,
                            channel=NotificationChannel.SLACK,
                            message_id=str(uuid.uuid4())
                        )
                    else:
                        return NotificationResult(
                            success=False,
                            channel=NotificationChannel.SLACK,
                            error=f"Slack API returned {response.status}"
                        )
        except Exception as e:
            logger.error("slack_send_failed", error=str(e))
            return NotificationResult(
                success=False,
                channel=NotificationChannel.SLACK,
                error=str(e)
            )
    
    def _build_slack_message(self, request: NotificationRequest) -> Dict[str, Any]:
        """Build Slack message payload."""
        color = self._get_priority_color(request.priority)
        icon = self._get_type_icon(request.notification_type)
        
        return {
            "username": self.bot_name,
            "icon_emoji": self.bot_icon,
            "attachments": [
                {
                    "color": color,
                    "blocks": [
                        {
                            "type": "header",
                            "text": {
                                "type": "plain_text",
                                "text": f"{icon} {request.subject}",
                                "emoji": True
                            }
                        },
                        {
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": request.body
                            }
                        },
                        {
                            "type": "context",
                            "elements": [
                                {
                                    "type": "mrkdwn",
                                    "text": f"*Type:* {request.notification_type.value} | *Priority:* {request.priority.value}"
                                }
                            ]
                        }
                    ]
                }
            ]
        }
    
    def _get_priority_color(self, priority: NotificationPriority) -> str:
        """Get Slack attachment color based on priority."""
        colors = {
            NotificationPriority.LOW: "#36a64f",
            NotificationPriority.MEDIUM: "#2196F3",
            NotificationPriority.HIGH: "#ff9800",
            NotificationPriority.URGENT: "#f44336",
        }
        return colors.get(priority, "#2196F3")
    
    def _get_type_icon(self, notification_type: NotificationType) -> str:
        """Get emoji icon for notification type."""
        icons = {
            NotificationType.INVOICE_PENDING: "📄",
            NotificationType.INVOICE_APPROVED: "✅",
            NotificationType.INVOICE_REJECTED: "❌",
            NotificationType.EXPENSE_SUBMITTED: "💳",
            NotificationType.EXPENSE_APPROVED: "✅",
            NotificationType.EXPENSE_REJECTED: "❌",
            NotificationType.DOCUMENT_PROCESSED: "📁",
            NotificationType.REVIEW_ASSIGNED: "👤",
            NotificationType.REVIEW_ESCALATED: "🚨",
            NotificationType.PAYMENT_DUE: "💰",
            NotificationType.PAYMENT_OVERDUE: "⏰",
            NotificationType.AGENT_COMPLETED: "🤖",
            NotificationType.AGENT_FAILED: "🔴",
        }
        return icons.get(notification_type, "📢")


class InAppProvider(NotificationProvider):
    """In-app notification provider (stores in database)."""
    
    # In-memory store for demo
    _notifications: List[Dict[str, Any]] = []
    
    async def validate_config(self) -> bool:
        return True
    
    async def send(self, request: NotificationRequest) -> NotificationResult:
        """Store in-app notification."""
        import uuid
        
        notification_id = str(uuid.uuid4())
        notification = {
            "id": notification_id,
            "recipient_id": request.recipient_id,
            "type": request.notification_type.value,
            "subject": request.subject,
            "body": request.body,
            "priority": request.priority.value,
            "read": False,
            "created_at": datetime.utcnow().isoformat(),
            "metadata": request.metadata,
        }
        
        self._notifications.append(notification)
        
        logger.info(
            "in_app_notification_created",
            notification_id=notification_id,
            recipient_id=request.recipient_id
        )
        
        return NotificationResult(
            success=True,
            channel=NotificationChannel.IN_APP,
            message_id=notification_id
        )
    
    @classmethod
    def get_notifications(cls, user_id: int, unread_only: bool = False) -> List[Dict]:
        """Get notifications for a user."""
        notifications = [n for n in cls._notifications if n.get("recipient_id") == user_id]
        if unread_only:
            notifications = [n for n in notifications if not n.get("read")]
        return sorted(notifications, key=lambda x: x.get("created_at", ""), reverse=True)
    
    @classmethod
    def mark_read(cls, notification_id: str) -> bool:
        """Mark a notification as read."""
        for notification in cls._notifications:
            if notification.get("id") == notification_id:
                notification["read"] = True
                return True
        return False


class NotificationService:
    """Main notification service that orchestrates all providers."""
    
    def __init__(self):
        self.providers: Dict[NotificationChannel, NotificationProvider] = {
            NotificationChannel.EMAIL: EmailProvider(),
            NotificationChannel.SLACK: SlackProvider(),
            NotificationChannel.IN_APP: InAppProvider(),
        }
    
    async def send(self, request: NotificationRequest) -> List[NotificationResult]:
        """Send notification through specified channels."""
        results = []
        
        for channel in request.channels:
            provider = self.providers.get(channel)
            if not provider:
                results.append(NotificationResult(
                    success=False,
                    channel=channel,
                    error=f"No provider configured for {channel}"
                ))
                continue
            
            if not await provider.validate_config():
                logger.warning("provider_not_configured", channel=channel.value)
                # Still try to send (providers should handle gracefully)
            
            result = await provider.send(request)
            results.append(result)
        
        return results
    
    async def notify_invoice_status(
        self,
        invoice_id: str,
        invoice_number: str,
        status: str,
        recipient_email: str,
        recipient_id: Optional[int] = None,
        reason: Optional[str] = None,
    ) -> List[NotificationResult]:
        """Send invoice status notification."""
        notification_type = {
            "pending": NotificationType.INVOICE_PENDING,
            "approved": NotificationType.INVOICE_APPROVED,
            "rejected": NotificationType.INVOICE_REJECTED,
        }.get(status, NotificationType.INVOICE_PENDING)
        
        subject = f"Invoice {invoice_number} - {status.title()}"
        body = f"Invoice {invoice_number} has been {status}."
        if reason:
            body += f"\n\nReason: {reason}"
        
        request = NotificationRequest(
            notification_type=notification_type,
            recipient_id=recipient_id,
            recipient_email=recipient_email,
            subject=subject,
            body=body,
            priority=NotificationPriority.HIGH if status == "rejected" else NotificationPriority.MEDIUM,
            channels=[NotificationChannel.EMAIL, NotificationChannel.IN_APP],
            metadata={"invoice_id": invoice_id, "invoice_number": invoice_number}
        )
        
        return await self.send(request)
    
    async def notify_expense_status(
        self,
        expense_id: str,
        status: str,
        amount: float,
        recipient_email: str,
        recipient_id: Optional[int] = None,
        reason: Optional[str] = None,
    ) -> List[NotificationResult]:
        """Send expense status notification."""
        notification_type = {
            "submitted": NotificationType.EXPENSE_SUBMITTED,
            "approved": NotificationType.EXPENSE_APPROVED,
            "rejected": NotificationType.EXPENSE_REJECTED,
        }.get(status, NotificationType.EXPENSE_SUBMITTED)
        
        subject = f"Expense ${amount:.2f} - {status.title()}"
        body = f"Your expense of ${amount:.2f} has been {status}."
        if reason:
            body += f"\n\nReason: {reason}"
        
        request = NotificationRequest(
            notification_type=notification_type,
            recipient_id=recipient_id,
            recipient_email=recipient_email,
            subject=subject,
            body=body,
            priority=NotificationPriority.MEDIUM,
            channels=[NotificationChannel.EMAIL, NotificationChannel.IN_APP],
            metadata={"expense_id": expense_id, "amount": amount}
        )
        
        return await self.send(request)
    
    async def notify_review_assigned(
        self,
        review_id: int,
        item_type: str,
        assignee_email: str,
        assignee_id: int,
    ) -> List[NotificationResult]:
        """Send review assignment notification."""
        request = NotificationRequest(
            notification_type=NotificationType.REVIEW_ASSIGNED,
            recipient_id=assignee_id,
            recipient_email=assignee_email,
            subject=f"Review Assigned: {item_type.title()} Item",
            body=f"A new {item_type} item has been assigned to you for review. Please check your review queue.",
            priority=NotificationPriority.MEDIUM,
            channels=[NotificationChannel.EMAIL, NotificationChannel.SLACK, NotificationChannel.IN_APP],
            metadata={"review_id": review_id, "item_type": item_type}
        )
        
        return await self.send(request)
    
    async def notify_agent_completion(
        self,
        agent_name: str,
        execution_id: str,
        success: bool,
        recipient_email: Optional[str] = None,
        recipient_id: Optional[int] = None,
        error: Optional[str] = None,
    ) -> List[NotificationResult]:
        """Send agent execution completion notification."""
        notification_type = NotificationType.AGENT_COMPLETED if success else NotificationType.AGENT_FAILED
        status = "completed successfully" if success else "failed"
        
        body = f"Agent {agent_name} has {status}."
        if error:
            body += f"\n\nError: {error}"
        
        request = NotificationRequest(
            notification_type=notification_type,
            recipient_id=recipient_id,
            recipient_email=recipient_email,
            subject=f"Agent {agent_name} - {'Success' if success else 'Failed'}",
            body=body,
            priority=NotificationPriority.HIGH if not success else NotificationPriority.LOW,
            channels=[NotificationChannel.SLACK, NotificationChannel.IN_APP],
            metadata={"agent_name": agent_name, "execution_id": execution_id, "success": success}
        )
        
        return await self.send(request)


# Email templates
EMAIL_TEMPLATES = {
    NotificationType.INVOICE_APPROVED: """
    <html>
    <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%); padding: 20px; text-align: center;">
            <h1 style="color: white; margin: 0;">✅ Invoice Approved</h1>
        </div>
        <div style="padding: 30px; background: #f5f5f5;">
            <h2 style="color: #333;">{subject}</h2>
            <p style="color: #666; line-height: 1.6;">{body}</p>
            <a href="{frontend_url}/dashboard/invoices" style="display: inline-block; background: #22c55e; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; margin-top: 20px;">View Invoice</a>
        </div>
    </body>
    </html>
    """,
    NotificationType.INVOICE_REJECTED: """
    <html>
    <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%); padding: 20px; text-align: center;">
            <h1 style="color: white; margin: 0;">❌ Invoice Rejected</h1>
        </div>
        <div style="padding: 30px; background: #f5f5f5;">
            <h2 style="color: #333;">{subject}</h2>
            <p style="color: #666; line-height: 1.6;">{body}</p>
            <a href="{frontend_url}/dashboard/invoices" style="display: inline-block; background: #ef4444; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; margin-top: 20px;">Review Details</a>
        </div>
    </body>
    </html>
    """,
}


# Global notification service instance
notification_service = NotificationService()


# Convenience functions
async def send_notification(request: NotificationRequest) -> List[NotificationResult]:
    """Send a notification using the global service."""
    return await notification_service.send(request)


def get_user_notifications(user_id: int, unread_only: bool = False) -> List[Dict]:
    """Get in-app notifications for a user."""
    return InAppProvider.get_notifications(user_id, unread_only)


def mark_notification_read(notification_id: str) -> bool:
    """Mark an in-app notification as read."""
    return InAppProvider.mark_read(notification_id)
