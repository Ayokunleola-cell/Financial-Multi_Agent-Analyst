"""
API Router Module
Stage 1: Foundation & Core Refactor
Stage 2: Essential Agents - Documents, Invoices, Expenses, Review Queue
Stage 3: Data Integration Hub - Connectors and Pipelines
Stage 4: Vector Search & Semantic Layer
Stage 5: Advanced Agents - Audit, Fraud Detection, Customer Intelligence
"""
from fastapi import APIRouter
from app.api.auth import router as auth_router
from app.api.query import router as query_router
from app.api.market_data import router as market_data_router
from app.api.news import router as news_router
from app.api.watchlist import router as watchlist_router
from app.api.v1.agents import router as agents_router
from app.api.v1.review import router as review_router
from app.api.v1.documents import router as documents_router
from app.api.v1.invoices import router as invoices_router
from app.api.v1.expenses import router as expenses_router
from app.api.v1.integrations import router as integrations_router
from app.api.v1.search import router as search_router
from app.api.v1.advanced_agents import router as advanced_agents_router
from app.api.v1.marketplace import router as marketplace_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.analysis import router as analysis_router

# Create main API router
api_router = APIRouter()

# Include all route modules
api_router.include_router(auth_router)
api_router.include_router(query_router)
api_router.include_router(market_data_router)
api_router.include_router(news_router)
api_router.include_router(watchlist_router)
api_router.include_router(agents_router)
api_router.include_router(review_router)

# Stage 2: Financial Management APIs
api_router.include_router(documents_router)
api_router.include_router(invoices_router)
api_router.include_router(expenses_router)

# Stage 3: Data Integration Hub
api_router.include_router(integrations_router)

# Stage 4: Vector Search & Semantic Layer
api_router.include_router(search_router)

# Stage 5: Advanced Agents
api_router.include_router(advanced_agents_router)


# Stage 6: Analytics & Marketplace
api_router.include_router(marketplace_router)
api_router.include_router(analytics_router)
api_router.include_router(analysis_router, prefix="/analysis", tags=["Analysis"])

# Users & Organizations
from app.api.v1.users import router as users_router
api_router.include_router(users_router)
