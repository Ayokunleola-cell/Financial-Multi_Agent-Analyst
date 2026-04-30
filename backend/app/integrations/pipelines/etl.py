"""
ETL Pipeline Framework
Extract, Transform, Load pipelines for data integration.
"""
from typing import Dict, Any, List, Optional, Callable, Awaitable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import asyncio
import structlog
import uuid

from app.core.config import settings

logger = structlog.get_logger()


class PipelineStatus(str, Enum):
    """Pipeline execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StepStatus(str, Enum):
    """Step execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    FAILED = "failed"


@dataclass
class StepResult:
    """Result of a pipeline step."""
    step_name: str
    status: StepStatus
    records_processed: int = 0
    records_output: int = 0
    data: Any = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_name": self.step_name,
            "status": self.status.value,
            "records_processed": self.records_processed,
            "records_output": self.records_output,
            "error": self.error,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_ms": self.duration_ms,
        }


@dataclass
class PipelineResult:
    """Result of pipeline execution."""
    pipeline_id: str
    pipeline_name: str
    status: PipelineStatus
    steps: List[StepResult] = field(default_factory=list)
    total_records_processed: int = 0
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    duration_ms: int = 0
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "pipeline_id": self.pipeline_id,
            "pipeline_name": self.pipeline_name,
            "status": self.status.value,
            "steps": [s.to_dict() for s in self.steps],
            "total_records_processed": self.total_records_processed,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_ms": self.duration_ms,
            "error": self.error,
        }


class PipelineStep:
    """A single step in an ETL pipeline."""
    
    def __init__(
        self,
        name: str,
        handler: Callable[[Any, Dict[str, Any]], Awaitable[Any]],
        description: str = "",
        skip_on_empty: bool = True,
        retry_count: int = 0,
        retry_delay: float = 1.0,
    ):
        self.name = name
        self.handler = handler
        self.description = description
        self.skip_on_empty = skip_on_empty
        self.retry_count = retry_count
        self.retry_delay = retry_delay
        self.logger = logger.bind(step=name)
    
    async def execute(
        self,
        input_data: Any,
        context: Dict[str, Any]
    ) -> StepResult:
        """Execute the step."""
        start_time = datetime.utcnow()
        result = StepResult(
            step_name=self.name,
            status=StepStatus.PENDING,
            started_at=start_time,
        )
        
        # Check if we should skip
        if self.skip_on_empty and (input_data is None or input_data == [] or input_data == {}):
            result.status = StepStatus.SKIPPED
            result.completed_at = datetime.utcnow()
            return result
        
        result.status = StepStatus.RUNNING
        last_error = None
        
        for attempt in range(self.retry_count + 1):
            try:
                # Execute handler
                output = await self.handler(input_data, context)
                
                # Calculate counts
                if isinstance(input_data, list):
                    result.records_processed = len(input_data)
                elif input_data is not None:
                    result.records_processed = 1
                
                if isinstance(output, list):
                    result.records_output = len(output)
                elif output is not None:
                    result.records_output = 1
                
                result.data = output
                result.status = StepStatus.COMPLETED
                break
                
            except Exception as e:
                last_error = str(e)
                self.logger.warning(
                    "step_retry",
                    attempt=attempt + 1,
                    max_attempts=self.retry_count + 1,
                    error=last_error
                )
                if attempt < self.retry_count:
                    await asyncio.sleep(self.retry_delay * (attempt + 1))
        
        if result.status != StepStatus.COMPLETED:
            result.status = StepStatus.FAILED
            result.error = last_error
        
        result.completed_at = datetime.utcnow()
        result.duration_ms = int(
            (result.completed_at - start_time).total_seconds() * 1000
        )
        
        return result


class ETLPipeline:
    """
    ETL Pipeline for data integration.
    
    Chains together Extract, Transform, and Load steps.
    """
    
    def __init__(
        self,
        name: str,
        description: str = "",
        schedule: Optional[str] = None,  # Cron expression
    ):
        self.name = name
        self.description = description
        self.schedule = schedule
        self.steps: List[PipelineStep] = []
        self.context: Dict[str, Any] = {}
        self.logger = logger.bind(pipeline=name)
    
    def add_step(
        self,
        name: str,
        handler: Callable[[Any, Dict[str, Any]], Awaitable[Any]],
        **kwargs
    ) -> "ETLPipeline":
        """Add a step to the pipeline."""
        step = PipelineStep(name, handler, **kwargs)
        self.steps.append(step)
        return self
    
    def extract(
        self,
        handler: Callable[[Any, Dict[str, Any]], Awaitable[Any]],
        **kwargs
    ) -> "ETLPipeline":
        """Add an extract step."""
        return self.add_step("extract", handler, **kwargs)
    
    def transform(
        self,
        handler: Callable[[Any, Dict[str, Any]], Awaitable[Any]],
        name: str = "transform",
        **kwargs
    ) -> "ETLPipeline":
        """Add a transform step."""
        return self.add_step(name, handler, **kwargs)
    
    def load(
        self,
        handler: Callable[[Any, Dict[str, Any]], Awaitable[Any]],
        **kwargs
    ) -> "ETLPipeline":
        """Add a load step."""
        return self.add_step("load", handler, **kwargs)
    
    def set_context(self, key: str, value: Any) -> "ETLPipeline":
        """Set a context value for the pipeline."""
        self.context[key] = value
        return self
    
    async def run(
        self,
        initial_data: Any = None,
        context: Optional[Dict[str, Any]] = None
    ) -> PipelineResult:
        """Run the pipeline."""
        pipeline_id = str(uuid.uuid4())
        start_time = datetime.utcnow()
        
        result = PipelineResult(
            pipeline_id=pipeline_id,
            pipeline_name=self.name,
            status=PipelineStatus.PENDING,
            started_at=start_time,
        )
        
        self.logger.info("pipeline_started", pipeline_id=pipeline_id)
        
        # Merge context
        run_context = {**self.context}
        if context:
            run_context.update(context)
        run_context["pipeline_id"] = pipeline_id
        
        result.status = PipelineStatus.RUNNING
        current_data = initial_data
        
        try:
            for step in self.steps:
                self.logger.info("step_started", step=step.name)
                
                step_result = await step.execute(current_data, run_context)
                result.steps.append(step_result)
                result.total_records_processed += step_result.records_processed
                
                if step_result.status == StepStatus.FAILED:
                    self.logger.error(
                        "step_failed",
                        step=step.name,
                        error=step_result.error
                    )
                    result.status = PipelineStatus.FAILED
                    result.error = f"Step '{step.name}' failed: {step_result.error}"
                    break
                
                # Pass data to next step
                current_data = step_result.data
                
                self.logger.info(
                    "step_completed",
                    step=step.name,
                    status=step_result.status.value,
                    records=step_result.records_processed
                )
            
            if result.status != PipelineStatus.FAILED:
                result.status = PipelineStatus.COMPLETED
                
        except Exception as e:
            self.logger.error("pipeline_error", error=str(e))
            result.status = PipelineStatus.FAILED
            result.error = str(e)
        
        result.completed_at = datetime.utcnow()
        result.duration_ms = int(
            (result.completed_at - start_time).total_seconds() * 1000
        )
        
        self.logger.info(
            "pipeline_completed",
            pipeline_id=pipeline_id,
            status=result.status.value,
            duration_ms=result.duration_ms
        )
        
        return result


class PipelineScheduler:
    """Schedule and manage pipeline executions."""
    
    def __init__(self):
        self.pipelines: Dict[str, ETLPipeline] = {}
        self.running: Dict[str, asyncio.Task] = {}
        self.history: List[PipelineResult] = []
        self.logger = logger.bind(service="pipeline_scheduler")
    
    def register(self, pipeline: ETLPipeline) -> None:
        """Register a pipeline."""
        self.pipelines[pipeline.name] = pipeline
        self.logger.info("pipeline_registered", name=pipeline.name)
    
    async def run_pipeline(
        self,
        name: str,
        initial_data: Any = None,
        context: Optional[Dict[str, Any]] = None
    ) -> PipelineResult:
        """Run a pipeline by name."""
        pipeline = self.pipelines.get(name)
        if not pipeline:
            raise ValueError(f"Pipeline not found: {name}")
        
        result = await pipeline.run(initial_data, context)
        self.history.append(result)
        
        # Keep only last 100 results
        if len(self.history) > 100:
            self.history = self.history[-100:]
        
        return result
    
    async def run_pipeline_async(
        self,
        name: str,
        initial_data: Any = None,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Run a pipeline asynchronously and return execution ID."""
        pipeline = self.pipelines.get(name)
        if not pipeline:
            raise ValueError(f"Pipeline not found: {name}")
        
        execution_id = str(uuid.uuid4())
        
        async def _run():
            result = await pipeline.run(initial_data, context)
            self.history.append(result)
            del self.running[execution_id]
            return result
        
        task = asyncio.create_task(_run())
        self.running[execution_id] = task
        
        return execution_id
    
    def get_status(self, execution_id: str) -> Optional[str]:
        """Get status of a running pipeline."""
        task = self.running.get(execution_id)
        if task:
            if task.done():
                return "completed"
            return "running"
        return None
    
    def get_history(
        self,
        pipeline_name: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Get pipeline execution history."""
        results = self.history
        if pipeline_name:
            results = [r for r in results if r.pipeline_name == pipeline_name]
        
        return [r.to_dict() for r in results[-limit:]]


# Pre-built pipeline templates

def create_financial_sync_pipeline(
    connector: Any,
    repository: Any,
    resource_types: List[str] = None
) -> ETLPipeline:
    """Create a pipeline for syncing financial data."""
    resource_types = resource_types or ["invoices", "transactions"]
    
    async def extract_data(_, context):
        """Extract data from connector."""
        all_data = {}
        for resource_type in resource_types:
            data, _ = await connector.fetch_data(resource_type)
            all_data[resource_type] = data
        return all_data
    
    async def transform_data(data, context):
        """Transform data to internal format."""
        transformed = {}
        for resource_type, records in data.items():
            # Apply any transformations
            transformed[resource_type] = [
                {**r, "_synced_at": datetime.utcnow().isoformat()}
                for r in records
            ]
        return transformed
    
    async def load_data(data, context):
        """Load data into repository."""
        stats = {"created": 0, "updated": 0}
        for resource_type, records in data.items():
            for record in records:
                # In production, would upsert to database
                stats["created"] += 1
        return stats
    
    pipeline = ETLPipeline(
        name="financial_sync",
        description="Sync financial data from external source"
    )
    
    pipeline.extract(extract_data)
    pipeline.transform(transform_data)
    pipeline.load(load_data)
    
    return pipeline


def create_document_processing_pipeline() -> ETLPipeline:
    """Create a pipeline for batch document processing."""
    from app.integrations.documents.processor import document_processor
    
    async def fetch_documents(_, context):
        """Fetch documents to process."""
        # In production, would query pending documents from database
        return context.get("documents", [])
    
    async def process_documents(documents, context):
        """Process each document."""
        results = []
        for doc in documents:
            result = await document_processor.process(**doc)
            results.append(result.to_dict())
        return results
    
    async def store_results(results, context):
        """Store processing results."""
        # In production, would update database records
        return {"processed": len(results)}
    
    pipeline = ETLPipeline(
        name="document_processing",
        description="Batch process documents"
    )
    
    pipeline.extract(fetch_documents, skip_on_empty=False)
    pipeline.transform(process_documents, name="ocr_extract")
    pipeline.load(store_results)
    
    return pipeline


# Global scheduler
pipeline_scheduler = PipelineScheduler()


# Register default pipelines
pipeline_scheduler.register(create_document_processing_pipeline())
