"""
Search API
REST endpoints for semantic search and Customer 360 views.
"""
from fastapi import APIRouter, HTTPException, Depends, Query, Body
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import structlog

from app.vector import (
    get_search_service,
    get_document_indexer,
    get_customer_360_service,
    SemanticSearchService,
    DocumentIndexer,
    Customer360Service,
    IndexType,
    SearchQuery,
)

logger = structlog.get_logger()
router = APIRouter(prefix="/search", tags=["search"])


# Request/Response Models
class SearchRequest(BaseModel):
    """Semantic search request."""
    query: str = Field(..., description="Search query text")
    indexes: Optional[List[str]] = Field(None, description="Indexes to search")
    filters: Optional[Dict[str, Any]] = Field(None, description="Metadata filters")
    top_k: int = Field(10, ge=1, le=100, description="Max results to return")
    min_score: float = Field(0.0, ge=0.0, le=1.0, description="Min similarity score")
    rerank: bool = Field(False, description="Enable result reranking")


class SearchResultResponse(BaseModel):
    """Single search result."""
    id: str
    score: float
    title: str
    snippet: str
    source_type: str
    source_index: str
    metadata: Dict[str, Any]
    highlights: List[str] = []
    created_at: Optional[str] = None


class SearchResponse(BaseModel):
    """Search response."""
    query: str
    total_results: int
    results: List[SearchResultResponse]
    indexes_searched: List[str]
    search_time_ms: float


class IndexDocumentRequest(BaseModel):
    """Request to index a document."""
    document_id: str = Field(..., description="Unique document ID")
    text: str = Field(..., description="Document text content")
    title: Optional[str] = Field(None, description="Document title")
    document_type: Optional[str] = Field(None, description="Document type")
    index_type: Optional[str] = Field(None, description="Target index")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class IndexBatchRequest(BaseModel):
    """Request to index multiple documents."""
    documents: List[Dict[str, Any]] = Field(..., description="Documents to index")
    index_type: Optional[str] = Field(None, description="Target index for all")
    id_field: str = Field("id", description="Field containing document ID")
    text_field: str = Field("text", description="Field containing text")
    title_field: str = Field("title", description="Field containing title")


class IndexingResponse(BaseModel):
    """Indexing operation response."""
    success: bool
    job_id: str
    document_id: str
    status: str
    vectors_created: int = 0
    error: Optional[str] = None


class Customer360Request(BaseModel):
    """Customer 360 view request."""
    customer_id: str = Field(..., description="Customer identifier")
    customer_name: Optional[str] = Field(None, description="Customer display name")
    include_financials: bool = Field(True, description="Include financial data")
    include_communications: bool = Field(True, description="Include communications")
    include_contracts: bool = Field(True, description="Include contract data")
    include_churn: bool = Field(True, description="Include churn prediction")


class IndexStatsResponse(BaseModel):
    """Index statistics response."""
    indexes: Dict[str, Dict[str, Any]]
    total_vectors: int
    last_updated: str


# Dependency injection
def get_search_svc() -> SemanticSearchService:
    return get_search_service()


def get_indexer() -> DocumentIndexer:
    return get_document_indexer()


def get_customer_360_svc() -> Customer360Service:
    return get_customer_360_service()


# Endpoints
@router.post("/semantic", response_model=SearchResponse)
async def semantic_search(
    request: SearchRequest,
    search_service: SemanticSearchService = Depends(get_search_svc)
):
    """
    Perform semantic search across indexed content.
    
    Searches across financial documents, contracts, communications,
    and other indexed content using vector similarity.
    """
    import time
    start_time = time.time()
    
    try:
        # Parse index types
        indexes = None
        if request.indexes:
            indexes = [
                IndexType(idx) for idx in request.indexes
                if idx in [it.value for it in IndexType]
            ]
        
        # Build search query
        query = SearchQuery(
            text=request.query,
            indexes=indexes or list(IndexType),
            filters=request.filters or {},
            top_k=request.top_k,
            min_score=request.min_score,
            rerank=request.rerank
        )
        
        # Execute search
        results = await search_service.search(query)
        
        # Calculate search time
        search_time_ms = (time.time() - start_time) * 1000
        
        return SearchResponse(
            query=request.query,
            total_results=len(results),
            results=[
                SearchResultResponse(
                    id=r.id,
                    score=r.score,
                    title=r.title,
                    snippet=r.snippet,
                    source_type=r.source_type,
                    source_index=r.source_index,
                    metadata=r.metadata,
                    highlights=r.highlights,
                    created_at=r.created_at.isoformat() if r.created_at else None
                )
                for r in results
            ],
            indexes_searched=[it.value for it in query.indexes],
            search_time_ms=search_time_ms
        )
        
    except Exception as e:
        error_msg = str(e)
        logger.error("search_failed", error=error_msg)
        
        # Handle missing API key gracefully
        if "api_key" in error_msg and "client option must be set" in error_msg:
            raise HTTPException(
                status_code=503, 
                detail="Search service unavailable: OpenAI API key not configured. Please set the OPENAI_API_KEY environment variable."
            )
            
        raise HTTPException(status_code=500, detail=error_msg)


@router.get("/suggest")
async def search_suggestions(
    q: str = Query(..., min_length=2, description="Query prefix"),
    limit: int = Query(5, ge=1, le=20),
    search_service: SemanticSearchService = Depends(get_search_svc)
):
    """
    Get search suggestions based on query prefix.
    Uses semantic similarity to find related terms.
    """
    try:
        # Search with short query
        results = await search_service.search(
            query=q,
            top_k=limit * 2
        )
        
        # Extract unique titles as suggestions
        suggestions = []
        seen = set()
        
        for result in results:
            title = result.title
            if title not in seen:
                suggestions.append({
                    "text": title,
                    "type": result.source_type,
                    "score": result.score
                })
                seen.add(title)
            
            if len(suggestions) >= limit:
                break
        
        return {"query": q, "suggestions": suggestions}
        
    except Exception as e:
        logger.error("suggestions_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/index", response_model=IndexingResponse)
async def index_document(
    request: IndexDocumentRequest,
    indexer: DocumentIndexer = Depends(get_indexer)
):
    """
    Index a document for semantic search.
    
    Documents are chunked, embedded, and stored in the appropriate
    vector index based on document type.
    """
    try:
        # Parse index type
        index_type = None
        if request.index_type:
            try:
                index_type = IndexType(request.index_type)
            except ValueError:
                pass
        
        # Index the document
        job = await indexer.index_document(
            document_id=request.document_id,
            text=request.text,
            document_type=request.document_type,
            index_type=index_type,
            title=request.title,
            metadata=request.metadata
        )
        
        return IndexingResponse(
            success=job.status.value == "indexed",
            job_id=job.id,
            document_id=job.document_id,
            status=job.status.value,
            vectors_created=job.vectors_created,
            error=job.error
        )
        
    except Exception as e:
        logger.error("indexing_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/index/batch")
async def index_batch(
    request: IndexBatchRequest,
    indexer: DocumentIndexer = Depends(get_indexer)
):
    """
    Index multiple documents in batch.
    More efficient than indexing one at a time.
    """
    try:
        # Parse index type
        index_type = None
        if request.index_type:
            try:
                index_type = IndexType(request.index_type)
            except ValueError:
                pass
        
        # Index batch
        jobs = await indexer.index_batch(
            documents=request.documents,
            index_type=index_type,
            id_field=request.id_field,
            text_field=request.text_field,
            title_field=request.title_field
        )
        
        successful = sum(1 for j in jobs if j.status.value == "indexed")
        failed = sum(1 for j in jobs if j.status.value == "failed")
        
        return {
            "success": True,
            "total": len(jobs),
            "indexed": successful,
            "failed": failed,
            "jobs": [
                {
                    "document_id": j.document_id,
                    "status": j.status.value,
                    "error": j.error
                }
                for j in jobs
            ]
        }
        
    except Exception as e:
        logger.error("batch_indexing_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/index/{document_id}")
async def delete_document(
    document_id: str,
    index_type: str = Query(..., description="Index type"),
    search_service: SemanticSearchService = Depends(get_search_svc)
):
    """Delete a document from the search index."""
    try:
        idx_type = IndexType(index_type)
        await search_service.delete_document(idx_type, document_id)
        return {"success": True, "document_id": document_id}
        
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid index type: {index_type}")
    except Exception as e:
        logger.error("deletion_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=IndexStatsResponse)
async def get_index_stats(
    search_service: SemanticSearchService = Depends(get_search_svc)
):
    """Get statistics for all search indexes."""
    try:
        stats = await search_service.get_index_stats()
        
        total_vectors = sum(
            s.get("total_vectors", 0)
            for s in stats.values()
            if "error" not in s
        )
        
        return IndexStatsResponse(
            indexes=stats,
            total_vectors=total_vectors,
            last_updated=datetime.utcnow().isoformat()
        )
        
    except Exception as e:
        logger.error("stats_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/indexes")
async def list_indexes():
    """List available search indexes and their descriptions."""
    from app.vector.search import SemanticSearchService
    
    indexes = []
    for index_type in IndexType:
        config = SemanticSearchService.INDEX_CONFIGS[index_type]
        indexes.append({
            "id": index_type.value,
            "name": config["name"],
            "description": config["description"],
            "dimensions": config["dimensions"]
        })
    
    return {"indexes": indexes}


# Customer 360 endpoints
@router.post("/customer-360")
async def get_customer_360(
    request: Customer360Request,
    service: Customer360Service = Depends(get_customer_360_svc)
):
    """
    Get 360-degree customer view.
    
    Combines financial data, communications, contracts, and 
    predictive analytics into a unified customer profile.
    """
    try:
        view = await service.get_customer_360(
            customer_id=request.customer_id,
            customer_name=request.customer_name,
            include_financials=request.include_financials,
            include_communications=request.include_communications,
            include_contracts=request.include_contracts,
            include_churn=request.include_churn
        )
        
        return view.to_dict()
        
    except Exception as e:
        logger.error("customer_360_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/customer-360/{customer_id}")
async def get_customer_360_by_id(
    customer_id: str,
    service: Customer360Service = Depends(get_customer_360_svc)
):
    """Get Customer 360 view by customer ID."""
    try:
        view = await service.get_customer_360(customer_id=customer_id)
        return view.to_dict()
        
    except Exception as e:
        logger.error("customer_360_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))
