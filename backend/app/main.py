"""
Stoicism - Enterprise Financial Multi-Agent Platform
Main FastAPI Application
Stage 1: Foundation & Core Refactor
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import structlog
from datetime import datetime

from app.core.config import settings, Environment
from app.core.database import init_db, close_db, check_db_connection
from app.api import api_router


# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer() if settings.log_format == "json" else structlog.dev.ConsoleRenderer()
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle."""
    # Startup
    logger.info(
        "Starting Stoicism Financial Multi-Agent Platform", 
        version=settings.app_version,
        environment=settings.environment.value
    )
    await init_db()
    logger.info("Database initialized")
    
    # Initialize agent registry
    logger.info("Initializing agent registry")
    from app.agents import AgentRegistry
    logger.info(f"Registered agents: {AgentRegistry.list_agents()}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Stoicism Financial Multi-Agent Platform")
    await close_db()


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    redirect_slashes=False,
    description="""
    ## Stoicism - Enterprise Financial Multi-Agent Platform
    
    A comprehensive multi-agent SaaS platform for business automation and financial intelligence.
    
    ### Core Capabilities:
    - **Multi-Agent Orchestration**: Intelligent agent coordination with LangGraph
    - **Financial Operations**: Invoice processing, expense management, accounts receivable
    - **Market Intelligence**: Real-time quotes, technical analysis, sentiment analysis
    - **Document Processing**: OCR, entity extraction, semantic search
    - **Human-in-the-Loop**: Review queue for agent exceptions
    
    ### Agent Categories:
    - **Financial Operations Agents**: Invoice, Expense, AR, Bank Reconciliation
    - **Analysis Agents**: Financial Analysis, Market Data, Sentiment, Customer Intelligence
    - **Management Agents**: Executive Dashboard, Strategic Planning
    - **Audit Agents**: Continuous Audit, Fraud Detection, Compliance
    
    ### Authentication:
    Use the `/api/v1/auth/login` endpoint to obtain a JWT token, then include it in the Authorization header.
    
    ### API Version: v1
    Base URL: `/api/v1`
    """,
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    openapi_tags=[
        {"name": "Auth", "description": "Authentication endpoints"},
        {"name": "Agents", "description": "Agent execution and management"},
        {"name": "Documents", "description": "Document upload and processing"},
        {"name": "Query", "description": "Financial analysis queries"},
        {"name": "Market Data", "description": "Real-time and historical market data"},
        {"name": "Organizations", "description": "Multi-tenant organization management"},
        {"name": "Health", "description": "System health and status"},
    ]
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors with better messages."""
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "Validation error",
            "errors": errors
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    logger.error(
        "unhandled_exception",
        error=str(exc),
        path=request.url.path,
        method=request.method
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "An unexpected error occurred",
            "error": str(exc) if settings.debug else "Internal server error"
        }
    )


# Include API router
from app.core.socket_manager import socket_manager

# Mount Socket.IO app
# The socket.io app handles its own paths (e.g. /socket.io/)
app.mount('/socket.io', socket_manager.app)

app.include_router(api_router, prefix=settings.API_V1_STR)


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint with system status.
    Returns database connectivity and registered agents.
    """
    db_healthy = await check_db_connection()
    
    from app.agents import AgentRegistry
    registered_agents = AgentRegistry.list_agents()
    
    return {
        "status": "healthy" if db_healthy else "degraded",
        "version": settings.app_version,
        "environment": settings.environment.value,
        "timestamp": datetime.utcnow().isoformat(),
        "components": {
            "database": "healthy" if db_healthy else "unhealthy",
            "agents": len(registered_agents)
        }
    }


@app.get("/health/detailed", tags=["Health"])
async def detailed_health_check():
    """Detailed health check with all component statuses."""
    db_healthy = await check_db_connection()
    
    from app.agents import AgentRegistry
    registered_agents = AgentRegistry.list_agents()
    
    return {
        "status": "healthy" if db_healthy else "degraded",
        "version": settings.app_version,
        "environment": settings.environment.value,
        "timestamp": datetime.utcnow().isoformat(),
        "platform": "Stoicism Financial Multi-Agent Platform",
        "stage": "2 - Essential Agents (In Progress)",
        "components": {
            "database": {
                "status": "healthy" if db_healthy else "unhealthy",
                "type": "postgresql" if not settings.use_sqlite else "sqlite"
            },
            "cache": {
                "status": "configured",
                "type": "redis",
                "url": settings.redis_host
            },
            "agents": {
                "status": "healthy",
                "count": len(registered_agents),
                "registered": registered_agents
            }
        },
        "features": {
            "multi_tenancy": settings.multi_tenant_enabled,
            "review_queue": settings.review_queue_enabled,
            "rate_limiting": settings.rate_limit_enabled
        }
    }


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information."""
    from app.agents import AgentRegistry
    
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "description": "Stoicism - Enterprise Financial Multi-Agent Platform for Business Automation",
        "stage": "2 - Essential Agents (In Progress)",
        "documentation": "/docs",
        "api_base": "/api/v1",
        "endpoints": {
            "auth": "/api/v1/auth",
            "agents": "/api/v1/agents",
            "query": "/api/v1/query",
            "market_data": "/api/v1/market-data",
            "news": "/api/v1/news",
            "watchlist": "/api/v1/watchlist",
            # Stage 2 Endpoints
            "documents": "/api/v1/documents",
            "invoices": "/api/v1/invoices",
            "expenses": "/api/v1/expenses",
            "review_queue": "/api/v1/review"
        },
        "agents": {
            "registered": AgentRegistry.list_agents(),
            "count": len(AgentRegistry.list_agents())
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )

