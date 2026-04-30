"""
Unit Tests for Repository Layer
Tests for InvoiceRepository, ExpenseRepository, and ReviewQueueRepository
"""
import pytest
import pytest_asyncio
from datetime import datetime, timedelta
from unittest.mock import MagicMock, AsyncMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.expenses import ExpenseRepository, ExpenseStatus, check_policy_violations
from app.repositories.review_queue import ReviewQueueRepository, ReviewStatus, Priority


class TestExpenseRepository:
    """Tests for ExpenseRepository."""
    
    @pytest.fixture
    def repo(self):
        """Create a fresh expense repository for each test."""
        repo = ExpenseRepository()
        repo._store = {}  # Reset the store
        return repo
    
    @pytest.mark.asyncio
    async def test_create_expense(self, repo):
        """Test creating a new expense."""
        expense_data = {
            "merchant_name": "Test Store",
            "amount": 50.00,
            "category": "meals",
            "description": "Business lunch",
        }
        
        expense = await repo.create(expense_data, user_id=1)
        
        assert expense["id"] is not None
        assert expense["merchant_name"] == "Test Store"
        assert expense["amount"] == 50.00
        assert expense["status"] == ExpenseStatus.DRAFT.value
        assert expense["employee_id"] == 1
    
    @pytest.mark.asyncio
    async def test_get_expense_by_id(self, repo):
        """Test retrieving an expense by ID."""
        expense_data = {"merchant_name": "Store", "amount": 25.00}
        created = await repo.create(expense_data, user_id=1)
        
        expense = await repo.get_by_id(created["id"])
        
        assert expense is not None
        assert expense["id"] == created["id"]
    
    @pytest.mark.asyncio
    async def test_submit_expense(self, repo):
        """Test submitting an expense for approval."""
        expense_data = {"merchant_name": "Store", "amount": 100.00}
        created = await repo.create(expense_data, user_id=1)
        
        submitted = await repo.submit(created["id"])
        
        assert submitted["status"] == ExpenseStatus.SUBMITTED.value
        assert submitted["submitted_at"] is not None
    
    @pytest.mark.asyncio
    async def test_approve_expense(self, repo):
        """Test approving an expense."""
        expense_data = {"merchant_name": "Store", "amount": 75.00}
        created = await repo.create(expense_data, user_id=1)
        await repo.submit(created["id"])
        
        approved = await repo.approve(created["id"], approver_id=2)
        
        assert approved["status"] == ExpenseStatus.APPROVED.value
        assert approved["approved_by"] == 2
        assert approved["approved_at"] is not None
    
    @pytest.mark.asyncio
    async def test_reject_expense(self, repo):
        """Test rejecting an expense."""
        expense_data = {"merchant_name": "Store", "amount": 200.00}
        created = await repo.create(expense_data, user_id=1)
        await repo.submit(created["id"])
        
        rejected = await repo.reject(created["id"], rejector_id=2, reason="Missing receipt")
        
        assert rejected["status"] == ExpenseStatus.REJECTED.value
        assert rejected["rejection_reason"] == "Missing receipt"
    
    @pytest.mark.asyncio
    async def test_list_expenses_with_filters(self, repo):
        """Test listing expenses with status filter."""
        # Create multiple expenses
        await repo.create({"merchant_name": "Store1", "amount": 50.00}, user_id=1)
        expense2 = await repo.create({"merchant_name": "Store2", "amount": 75.00}, user_id=1)
        await repo.submit(expense2["id"])
        
        # List only submitted
        expenses, total = await repo.list_expenses(status=ExpenseStatus.SUBMITTED.value)
        
        assert len(expenses) == 1
        assert expenses[0]["merchant_name"] == "Store2"
    
    @pytest.mark.asyncio
    async def test_expense_summary(self, repo):
        """Test getting expense summary."""
        await repo.create({"merchant_name": "Store1", "amount": 100.00}, user_id=1)
        expense2 = await repo.create({"merchant_name": "Store2", "amount": 50.00}, user_id=1)
        await repo.submit(expense2["id"])
        
        summary = await repo.get_summary()
        
        assert summary["expense_count"] == 2
        assert summary["total_amount"] == 150.00
        assert summary["pending_count"] == 1


class TestPolicyViolations:
    """Tests for expense policy violation checking."""
    
    def test_amount_exceeds_daily_limit(self):
        """Test detecting amount over daily limit."""
        expense = {
            "category": "meals",
            "amount": 100.00,  # Exceeds $75 limit for meals
            "receipt_attached": True,
        }
        
        violations = check_policy_violations(expense)
        
        assert len(violations) == 1
        assert "exceeds daily limit" in violations[0].lower()
    
    def test_missing_receipt(self):
        """Test detecting missing receipt for required category."""
        expense = {
            "category": "travel",  # Requires receipt
            "amount": 50.00,
            "receipt_attached": False,
        }
        
        violations = check_policy_violations(expense)
        
        assert any("receipt required" in v.lower() for v in violations)
    
    def test_large_expense_warning(self):
        """Test warning for expenses over $1000."""
        expense = {
            "category": "travel",
            "amount": 1500.00,
            "receipt_attached": True,
        }
        
        violations = check_policy_violations(expense)
        
        assert any("$1,000" in v for v in violations)


class TestReviewQueueRepository:
    """Tests for ReviewQueueRepository."""
    
    @pytest.fixture
    def repo(self):
        """Create a fresh review queue repository."""
        repo = ReviewQueueRepository()
        repo._store = {}
        return repo
    
    @pytest.mark.asyncio
    async def test_create_review_item(self, repo):
        """Test creating a review queue item."""
        item = await repo.create(
            item_type="invoice",
            item_id="INV-001",
            reason="Amount exceeds threshold",
            ai_suggestion="Recommend approval",
            confidence_score=0.85,
            priority="high"
        )
        
        assert item["id"] is not None
        assert item["item_type"] == "invoice"
        assert item["status"] == ReviewStatus.PENDING.value
        assert item["priority"] == "high"
    
    @pytest.mark.asyncio
    async def test_approve_review_item(self, repo):
        """Test approving a review item."""
        item = await repo.create(
            item_type="expense",
            item_id="EXP-001",
            reason="Review needed"
        )
        
        approved = await repo.approve(item["id"], user_id=1, notes="Looks good")
        
        assert approved["status"] == ReviewStatus.APPROVED.value
        assert approved["completed_by"] == 1
        assert len(approved["notes"]) == 1
    
    @pytest.mark.asyncio
    async def test_escalate_review_item(self, repo):
        """Test escalating a review item."""
        item = await repo.create(
            item_type="document",
            item_id="DOC-001",
            reason="OCR confidence low"
        )
        
        escalated = await repo.escalate(item["id"], user_id=1, reason="Need manager review")
        
        assert escalated["status"] == ReviewStatus.ESCALATED.value
        assert escalated["priority"] == Priority.URGENT.value
    
    @pytest.mark.asyncio
    async def test_assign_review_item(self, repo):
        """Test assigning a review item."""
        item = await repo.create(
            item_type="invoice",
            item_id="INV-002",
            reason="Amount verification"
        )
        
        assigned = await repo.assign(item["id"], assignee_id=5, assigner_id=1)
        
        assert assigned["assigned_to"] == 5
        assert assigned["status"] == ReviewStatus.IN_PROGRESS.value
    
    @pytest.mark.asyncio
    async def test_review_statistics(self, repo):
        """Test getting review queue statistics."""
        await repo.create(item_type="invoice", item_id="1", reason="r1")
        await repo.create(item_type="expense", item_id="2", reason="r2", priority="urgent")
        item3 = await repo.create(item_type="document", item_id="3", reason="r3")
        await repo.approve(item3["id"], user_id=1)
        
        stats = await repo.get_statistics()
        
        assert stats["pending_count"] == 2
        assert stats["urgent_count"] == 1
        assert "invoice" in stats["items_by_type"]
    
    @pytest.mark.asyncio
    async def test_bulk_approve(self, repo):
        """Test bulk approving items."""
        item1 = await repo.create(item_type="invoice", item_id="1", reason="r1")
        item2 = await repo.create(item_type="invoice", item_id="2", reason="r2")
        
        approved_count = await repo.bulk_approve([item1["id"], item2["id"]], user_id=1)
        
        assert approved_count == 2


class TestNotificationService:
    """Tests for NotificationService."""
    
    @pytest.mark.asyncio
    async def test_send_notification_email(self):
        """Test sending email notification."""
        from app.services.notifications import (
            NotificationService, NotificationRequest, 
            NotificationType, NotificationChannel
        )
        
        service = NotificationService()
        request = NotificationRequest(
            notification_type=NotificationType.INVOICE_APPROVED,
            recipient_email="test@example.com",
            subject="Invoice Approved",
            body="Your invoice has been approved",
            channels=[NotificationChannel.EMAIL]
        )
        
        results = await service.send(request)
        
        assert len(results) == 1
        assert results[0].success is True
        assert results[0].channel == NotificationChannel.EMAIL
    
    @pytest.mark.asyncio
    async def test_in_app_notifications(self):
        """Test in-app notification storage and retrieval."""
        from app.services.notifications import (
            NotificationService, NotificationRequest,
            NotificationType, NotificationChannel,
            InAppProvider
        )
        
        # Clear existing
        InAppProvider._notifications = []
        
        service = NotificationService()
        request = NotificationRequest(
            notification_type=NotificationType.EXPENSE_SUBMITTED,
            recipient_id=1,
            subject="Expense Submitted",
            body="Your expense has been submitted",
            channels=[NotificationChannel.IN_APP]
        )
        
        await service.send(request)
        
        # Retrieve notifications
        notifications = InAppProvider.get_notifications(user_id=1)
        
        assert len(notifications) == 1
        assert notifications[0]["subject"] == "Expense Submitted"


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
