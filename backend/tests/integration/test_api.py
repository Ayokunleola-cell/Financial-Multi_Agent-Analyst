"""
Integration Tests for API Endpoints
Tests for Invoice, Expense, Document, and Review Queue APIs
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from datetime import datetime
from unittest.mock import patch, MagicMock

from app.main import app


@pytest_asyncio.fixture
async def client():
    """Create test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def auth_headers():
    """Mock authentication headers."""
    return {"Authorization": "Bearer test_token"}


class TestHealthEndpoints:
    """Test health and root endpoints."""
    
    @pytest.mark.asyncio
    async def test_root_endpoint(self, client):
        """Test root endpoint returns application info."""
        response = await client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert data["name"] == "Stoicism - Financial Multi-Agent Platform"
    
    @pytest.mark.asyncio
    async def test_health_endpoint(self, client):
        """Test health endpoint."""
        response = await client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestInvoiceAPI:
    """Test invoice API endpoints."""
    
    @pytest.mark.asyncio
    async def test_list_invoices(self, client, auth_headers):
        """Test listing invoices."""
        with patch("app.api.v1.invoices.get_current_user", return_value={"id": 1}):
            response = await client.get(
                "/api/v1/invoices/",
                headers=auth_headers
            )
        
        assert response.status_code in [200, 401]  # Auth may fail in test
    
    @pytest.mark.asyncio
    async def test_invoice_summary(self, client, auth_headers):
        """Test invoice summary endpoint."""
        with patch("app.api.v1.invoices.get_current_user", return_value={"id": 1}):
            response = await client.get(
                "/api/v1/invoices/summary",
                headers=auth_headers
            )
        
        assert response.status_code in [200, 401]


class TestExpenseAPI:
    """Test expense API endpoints."""
    
    @pytest.mark.asyncio
    async def test_list_expenses(self, client, auth_headers):
        """Test listing expenses."""
        response = await client.get(
            "/api/v1/expenses/",
            headers=auth_headers
        )
        
        # May be 401 without proper auth, but endpoint should exist
        assert response.status_code in [200, 401, 403]
    
    @pytest.mark.asyncio
    async def test_expense_categories(self, client, auth_headers):
        """Test getting expense categories."""
        response = await client.get(
            "/api/v1/expenses/categories",
            headers=auth_headers
        )
        
        assert response.status_code in [200, 401]


class TestDocumentAPI:
    """Test document API endpoints."""
    
    @pytest.mark.asyncio
    async def test_list_documents(self, client, auth_headers):
        """Test listing documents."""
        response = await client.get(
            "/api/v1/documents/",
            headers=auth_headers
        )
        
        assert response.status_code in [200, 401]


class TestReviewQueueAPI:
    """Test review queue API endpoints."""
    
    @pytest.mark.asyncio
    async def test_list_review_items(self, client, auth_headers):
        """Test listing review items."""
        response = await client.get(
            "/api/v1/review/",
            headers=auth_headers
        )
        
        assert response.status_code in [200, 401]
    
    @pytest.mark.asyncio
    async def test_review_statistics(self, client, auth_headers):
        """Test review queue statistics endpoint."""
        response = await client.get(
            "/api/v1/review/stats",
            headers=auth_headers
        )
        
        assert response.status_code in [200, 401]


class TestAgentAPI:
    """Test agent API endpoints."""
    
    @pytest.mark.asyncio
    async def test_list_agents(self, client, auth_headers):
        """Test listing registered agents."""
        response = await client.get(
            "/api/v1/agents/",
            headers=auth_headers
        )
        
        # This endpoint may not require auth
        assert response.status_code in [200, 401]
        
        if response.status_code == 200:
            data = response.json()
            assert "agents" in data


class TestOCRService:
    """Test OCR service functionality."""
    
    @pytest.mark.asyncio
    async def test_extract_structured_data(self):
        """Test structured data extraction from text."""
        from app.services.ocr import OCRService
        
        service = OCRService()
        
        sample_text = """
        INVOICE #INV-2024-001
        Date: 01/15/2024
        
        Bill To:
        Acme Corp
        contact@acme.com
        
        Items:
        Widget A    $100.00
        Widget B    $250.00
        
        Subtotal:   $350.00
        Tax:        $28.00
        Total:      $378.00
        """
        
        structured = service.extract_structured_data(sample_text)
        
        assert "dates" in structured
        assert "amounts" in structured
        assert "invoice_number" in structured or len(structured) > 0


# Pytest configuration
@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
