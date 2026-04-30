"""
Document Indexer
Automatically indexes documents for semantic search.
Integrates with document processing pipeline.
"""
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import asyncio
import structlog

from app.vector.search import SemanticSearchService, IndexType, get_search_service

logger = structlog.get_logger()


class DocumentStatus(str, Enum):
    """Document indexing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class IndexingJob:
    """Represents a document indexing job."""
    id: str
    document_id: str
    index_type: IndexType
    status: DocumentStatus = DocumentStatus.PENDING
    created_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    vectors_created: int = 0


@dataclass
class IndexingConfig:
    """Configuration for the document indexer."""
    chunk_size: int = 1000
    chunk_overlap: int = 200
    batch_size: int = 50
    max_document_size: int = 1_000_000  # 1MB text
    extract_metadata: bool = True
    enable_ocr: bool = True


class DocumentIndexer:
    """
    Indexes documents for semantic search.
    
    Features:
    - Automatic document type detection
    - Text extraction from various formats
    - Chunking for long documents
    - Batch processing
    - Progress tracking
    """
    
    # Document type to index mapping
    TYPE_INDEX_MAP = {
        "invoice": IndexType.INVOICES,
        "receipt": IndexType.INVOICES,
        "bill": IndexType.INVOICES,
        "contract": IndexType.CONTRACTS,
        "agreement": IndexType.CONTRACTS,
        "nda": IndexType.CONTRACTS,
        "email": IndexType.COMMUNICATIONS,
        "message": IndexType.COMMUNICATIONS,
        "report": IndexType.FINANCIAL_DOCS,
        "statement": IndexType.FINANCIAL_DOCS,
        "policy": IndexType.KNOWLEDGE_BASE,
        "procedure": IndexType.KNOWLEDGE_BASE,
    }
    
    def __init__(
        self,
        search_service: Optional[SemanticSearchService] = None,
        config: Optional[IndexingConfig] = None
    ):
        self.search_service = search_service or get_search_service()
        self.config = config or IndexingConfig()
        self.logger = logger.bind(service="document_indexer")
        
        # Job tracking
        self._jobs: Dict[str, IndexingJob] = {}
        self._progress_callbacks: List[Callable] = []
    
    async def index_document(
        self,
        document_id: str,
        text: str,
        document_type: Optional[str] = None,
        index_type: Optional[IndexType] = None,
        title: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> IndexingJob:
        """
        Index a single document.
        
        Args:
            document_id: Unique document identifier
            text: Document text content
            document_type: Type of document (invoice, contract, etc.)
            index_type: Specific index to use (overrides auto-detection)
            title: Document title
            metadata: Additional metadata
            
        Returns:
            IndexingJob with status
        """
        # Determine index type
        if index_type is None:
            index_type = self._detect_index_type(document_type, text)
        
        # Create job
        job = IndexingJob(
            id=f"idx_{document_id}_{datetime.utcnow().timestamp()}",
            document_id=document_id,
            index_type=index_type,
            status=DocumentStatus.PROCESSING
        )
        self._jobs[job.id] = job
        
        try:
            # Validate document size
            if len(text) > self.config.max_document_size:
                self.logger.warning(
                    "document_too_large",
                    document_id=document_id,
                    size=len(text)
                )
                text = text[:self.config.max_document_size]
            
            # Extract additional metadata if enabled
            if self.config.extract_metadata:
                extracted = self._extract_metadata(text, document_type)
                metadata = {**(metadata or {}), **extracted}
            
            # Index the document
            vectors_created = await self.search_service.index_document(
                index_type=index_type,
                document_id=document_id,
                text=text,
                title=title,
                metadata=metadata,
                chunk=True,
                chunk_size=self.config.chunk_size,
                chunk_overlap=self.config.chunk_overlap
            )
            
            job.status = DocumentStatus.INDEXED
            job.vectors_created = vectors_created
            job.completed_at = datetime.utcnow()
            
            self.logger.info(
                "document_indexed",
                document_id=document_id,
                vectors=vectors_created
            )
            
        except Exception as e:
            job.status = DocumentStatus.FAILED
            job.error = str(e)
            job.completed_at = datetime.utcnow()
            
            self.logger.error(
                "indexing_failed",
                document_id=document_id,
                error=str(e)
            )
        
        # Notify callbacks
        await self._notify_progress(job)
        
        return job
    
    async def index_batch(
        self,
        documents: List[Dict[str, Any]],
        index_type: Optional[IndexType] = None,
        id_field: str = "id",
        text_field: str = "text",
        title_field: str = "title",
        type_field: str = "type"
    ) -> List[IndexingJob]:
        """
        Index multiple documents in batch.
        
        Args:
            documents: List of document dictionaries
            index_type: Force specific index type
            id_field: Field containing document ID
            text_field: Field containing document text
            title_field: Field containing document title
            type_field: Field containing document type
            
        Returns:
            List of IndexingJob results
        """
        jobs = []
        
        # Group by index type for efficient batching
        by_index: Dict[IndexType, List[Dict]] = {}
        
        for doc in documents:
            doc_type = doc.get(type_field)
            idx_type = index_type or self._detect_index_type(doc_type)
            
            if idx_type not in by_index:
                by_index[idx_type] = []
            by_index[idx_type].append(doc)
        
        # Process each index type
        for idx_type, docs in by_index.items():
            # Process in batches
            for i in range(0, len(docs), self.config.batch_size):
                batch = docs[i:i + self.config.batch_size]
                
                try:
                    count = await self.search_service.index_batch(
                        index_type=idx_type,
                        documents=batch,
                        text_field=text_field,
                        id_field=id_field,
                        title_field=title_field
                    )
                    
                    # Create job records
                    for doc in batch:
                        job = IndexingJob(
                            id=f"idx_{doc.get(id_field)}",
                            document_id=str(doc.get(id_field)),
                            index_type=idx_type,
                            status=DocumentStatus.INDEXED,
                            vectors_created=1,
                            completed_at=datetime.utcnow()
                        )
                        jobs.append(job)
                        
                except Exception as e:
                    self.logger.error("batch_indexing_failed", error=str(e))
                    
                    for doc in batch:
                        job = IndexingJob(
                            id=f"idx_{doc.get(id_field)}",
                            document_id=str(doc.get(id_field)),
                            index_type=idx_type,
                            status=DocumentStatus.FAILED,
                            error=str(e),
                            completed_at=datetime.utcnow()
                        )
                        jobs.append(job)
        
        return jobs
    
    async def reindex_all(
        self,
        index_type: IndexType,
        document_loader: Callable[[], List[Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """
        Reindex all documents of a specific type.
        
        Args:
            index_type: Index to rebuild
            document_loader: Async function that returns documents to index
            
        Returns:
            Summary of reindexing operation
        """
        self.logger.info("reindex_started", index=index_type.value)
        
        start_time = datetime.utcnow()
        
        # Load documents
        documents = await asyncio.to_thread(document_loader)
        
        # Index in batches
        jobs = await self.index_batch(documents, index_type=index_type)
        
        # Calculate stats
        successful = sum(1 for j in jobs if j.status == DocumentStatus.INDEXED)
        failed = sum(1 for j in jobs if j.status == DocumentStatus.FAILED)
        
        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()
        
        summary = {
            "index": index_type.value,
            "total_documents": len(documents),
            "successful": successful,
            "failed": failed,
            "duration_seconds": duration,
            "started_at": start_time.isoformat(),
            "completed_at": end_time.isoformat(),
        }
        
        self.logger.info("reindex_completed", **summary)
        
        return summary
    
    def _detect_index_type(
        self,
        document_type: Optional[str] = None,
        text: Optional[str] = None
    ) -> IndexType:
        """Detect appropriate index based on document type or content."""
        if document_type:
            doc_type_lower = document_type.lower()
            for key, index in self.TYPE_INDEX_MAP.items():
                if key in doc_type_lower:
                    return index
        
        # Content-based detection (simple heuristics)
        if text:
            text_lower = text.lower()[:2000]  # Check first 2000 chars
            
            if any(kw in text_lower for kw in ["invoice", "amount due", "bill to"]):
                return IndexType.INVOICES
            elif any(kw in text_lower for kw in ["agreement", "parties", "whereas", "terms and conditions"]):
                return IndexType.CONTRACTS
            elif any(kw in text_lower for kw in ["from:", "to:", "subject:", "sent:"]):
                return IndexType.COMMUNICATIONS
            elif any(kw in text_lower for kw in ["quarterly", "annual report", "fiscal", "revenue"]):
                return IndexType.FINANCIAL_DOCS
        
        # Default to knowledge base
        return IndexType.KNOWLEDGE_BASE
    
    def _extract_metadata(
        self,
        text: str,
        document_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """Extract structured metadata from document text."""
        metadata = {}
        
        # Word count
        metadata["word_count"] = len(text.split())
        
        # Character count
        metadata["char_count"] = len(text)
        
        # Language detection (simple heuristic)
        metadata["language"] = "en"  # Default, could use langdetect
        
        # Extract dates (simple pattern)
        import re
        date_pattern = r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}'
        dates = re.findall(date_pattern, text[:5000])
        if dates:
            metadata["mentioned_dates"] = dates[:5]
        
        # Extract amounts (simple pattern)
        amount_pattern = r'\$[\d,]+\.?\d*'
        amounts = re.findall(amount_pattern, text[:5000])
        if amounts:
            metadata["mentioned_amounts"] = amounts[:5]
        
        return metadata
    
    async def _notify_progress(self, job: IndexingJob):
        """Notify registered callbacks about job progress."""
        for callback in self._progress_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(job)
                else:
                    callback(job)
            except Exception as e:
                self.logger.error("progress_callback_error", error=str(e))
    
    def on_progress(self, callback: Callable):
        """Register a progress callback."""
        self._progress_callbacks.append(callback)
    
    def get_job(self, job_id: str) -> Optional[IndexingJob]:
        """Get job by ID."""
        return self._jobs.get(job_id)
    
    def get_jobs(
        self,
        status: Optional[DocumentStatus] = None,
        limit: int = 100
    ) -> List[IndexingJob]:
        """Get jobs, optionally filtered by status."""
        jobs = list(self._jobs.values())
        
        if status:
            jobs = [j for j in jobs if j.status == status]
        
        # Sort by created_at descending
        jobs.sort(key=lambda j: j.created_at, reverse=True)
        
        return jobs[:limit]


# Singleton instance
_indexer: Optional[DocumentIndexer] = None


def get_document_indexer() -> DocumentIndexer:
    """Get or create document indexer instance."""
    global _indexer
    
    if _indexer is None:
        _indexer = DocumentIndexer()
    
    return _indexer
