"""
Celery Worker Configuration
Background task processing for agents and document processing
"""
from celery import Celery
from celery.schedules import crontab
import structlog

from app.core.config import settings

logger = structlog.get_logger()

# Create Celery app
celery_app = Celery(
    "stoicism",
    broker=settings.celery_broker,
    backend=settings.celery_backend,
)

# Configure Celery
celery_app.conf.update(
    # Task settings
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    
    # Task execution settings
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_time_limit=600,  # 10 minutes max per task
    task_soft_time_limit=540,  # Soft limit at 9 minutes
    
    # Worker settings
    worker_prefetch_multiplier=1,
    worker_concurrency=4,
    
    # Result backend settings
    result_expires=3600,  # Results expire after 1 hour
    
    # Task routing
    task_routes={
        "app.worker.tasks.execute_agent": {"queue": "agents"},
        "app.worker.tasks.process_document": {"queue": "documents"},
        "app.worker.tasks.*": {"queue": "default"},
    },
    
    # Beat schedule for periodic tasks
    beat_schedule={
        "cleanup-expired-executions": {
            "task": "app.worker.tasks.cleanup_expired_executions",
            "schedule": crontab(hour="*/6"),  # Every 6 hours
        },
        "refresh-market-data-cache": {
            "task": "app.worker.tasks.refresh_market_data",
            "schedule": crontab(minute="*/15"),  # Every 15 minutes
        },
        "process-pending-documents": {
            "task": "app.worker.tasks.process_pending_documents",
            "schedule": crontab(minute="*/5"),  # Every 5 minutes
        },
    },
)

# Import tasks to register them
from app.worker import tasks


@celery_app.task(bind=True, max_retries=3)
def execute_agent_task(self, agent_type: str, input_data: dict, organization_id: int = None, user_id: int = None):
    """Execute an agent asynchronously."""
    import asyncio
    from app.agents.registry import AgentRegistry
    
    logger.info(
        "executing_agent_task",
        agent_type=agent_type,
        task_id=self.request.id
    )
    
    try:
        agent = AgentRegistry.create_agent(agent_type)
        if not agent:
            raise ValueError(f"Agent '{agent_type}' not found")
        
        # Run the agent
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(
            agent.run(
                input_data=input_data,
                organization_id=organization_id,
                user_id=user_id
            )
        )
        
        return result
        
    except Exception as e:
        logger.error(
            "agent_task_failed",
            agent_type=agent_type,
            error=str(e)
        )
        raise self.retry(exc=e, countdown=60)


@celery_app.task(bind=True, max_retries=3)
def process_document_task(self, document_id: str, organization_id: int = None):
    """Process a document asynchronously."""
    logger.info(
        "processing_document_task",
        document_id=document_id,
        task_id=self.request.id
    )
    
    # TODO: Implement document processing pipeline
    pass


@celery_app.task
def cleanup_expired_executions():
    """Clean up old execution records."""
    logger.info("running_cleanup_expired_executions")
    # TODO: Implement cleanup logic
    pass


@celery_app.task
def refresh_market_data():
    """Refresh cached market data."""
    logger.info("running_refresh_market_data")
    # TODO: Implement market data refresh
    pass


@celery_app.task
def process_pending_documents():
    """Process any pending documents in the queue."""
    logger.info("running_process_pending_documents")
    # TODO: Implement pending document processing
    pass
