"""
Semantic Search Service
Provides unified semantic search across all indexed content.
"""
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import asyncio
import structlog

from app.vector.client import (
    VectorDBBase, VectorDocument, SearchResult,
    get_default_client, VectorDBProvider, get_vector_client
)
from app.vector.embeddings import (
    EmbeddingService, EmbeddingProvider, get_embedding_service
)

logger = structlog.get_logger()


class IndexType(str, Enum):
    """Types of content indexes."""
    FINANCIAL_DOCS = "financial_docs"
    CONTRACTS = "contracts"
    COMMUNICATIONS = "communications"
    INVOICES = "invoices"
    KNOWLEDGE_BASE = "knowledge_base"


@dataclass
class SemanticSearchResult:
    """Enhanced search result with rich metadata."""
    id: str
    score: float
    title: str
    snippet: str
    source_type: str
    source_index: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    highlights: List[str] = field(default_factory=list)
    created_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "score": self.score,
            "title": self.title,
            "snippet": self.snippet,
            "source_type": self.source_type,
            "source_index": self.source_index,
            "metadata": self.metadata,
            "highlights": self.highlights,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


@dataclass
class SearchQuery:
    """Structured search query."""
    text: str
    indexes: List[IndexType] = field(default_factory=list)
    filters: Dict[str, Any] = field(default_factory=dict)
    top_k: int = 10
    min_score: float = 0.0
    include_metadata: bool = True
    rerank: bool = False


class SemanticSearchService:
    """
    Unified semantic search service.
    
    Features:
    - Multi-index search
    - Hybrid search (semantic + keyword)
    - Result reranking
    - Faceted filtering
    - Search analytics
    """
    
    # Index configurations
    INDEX_CONFIGS = {
        IndexType.FINANCIAL_DOCS: {
            "name": "financial_docs",
            "dimensions": 1536,
            "description": "Financial documents, reports, statements",
        },
        IndexType.CONTRACTS: {
            "name": "contracts",
            "dimensions": 1536,
            "description": "Contracts, agreements, legal documents",
        },
        IndexType.COMMUNICATIONS: {
            "name": "communications",
            "dimensions": 1536,
            "description": "Emails, messages, meeting notes",
        },
        IndexType.INVOICES: {
            "name": "invoices",
            "dimensions": 1536,
            "description": "Invoices, bills, receipts",
        },
        IndexType.KNOWLEDGE_BASE: {
            "name": "knowledge_base",
            "dimensions": 1536,
            "description": "Internal knowledge, policies, procedures",
        },
    }
    
    def __init__(
        self,
        vector_client: Optional[VectorDBBase] = None,
        embedding_service: Optional[EmbeddingService] = None,
    ):
        self.vector_client = vector_client or get_default_client()
        self.embedding_service = embedding_service or get_embedding_service()
        self.logger = logger.bind(service="semantic_search")
        self._initialized_indexes: set = set()
    
    async def ensure_indexes(self, indexes: Optional[List[IndexType]] = None):
        """Ensure required indexes exist."""
        indexes = indexes or list(IndexType)
        
        for index_type in indexes:
            if index_type in self._initialized_indexes:
                continue
            
            config = self.INDEX_CONFIGS[index_type]
            existing = await self.vector_client.list_indexes()
            
            if config["name"] not in existing:
                await self.vector_client.create_index(
                    name=config["name"],
                    dimensions=config["dimensions"]
                )
                self.logger.info("index_created", index=config["name"])
            
            self._initialized_indexes.add(index_type)
    
    async def index_document(
        self,
        index_type: IndexType,
        document_id: str,
        text: str,
        title: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        chunk: bool = True,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> int:
        """
        Index a document for semantic search.
        
        Args:
            index_type: Target index
            document_id: Unique document ID
            text: Document text content
            title: Document title
            metadata: Additional metadata
            chunk: Whether to chunk long documents
            chunk_size: Characters per chunk
            chunk_overlap: Overlap between chunks
            
        Returns:
            Number of vectors indexed
        """
        await self.ensure_indexes([index_type])
        
        config = self.INDEX_CONFIGS[index_type]
        metadata = metadata or {}
        metadata["title"] = title or document_id
        metadata["source_type"] = index_type.value
        metadata["indexed_at"] = datetime.utcnow().isoformat()
        
        # Chunk if needed
        if chunk and len(text) > chunk_size:
            chunks = self._chunk_text(text, chunk_size, chunk_overlap)
        else:
            chunks = [(text, 0)]
        
        # Create vector documents
        documents = []
        for i, (chunk_text, start_pos) in enumerate(chunks):
            chunk_id = f"{document_id}_chunk_{i}" if len(chunks) > 1 else document_id
            
            # Generate embedding
            embedding = await self.embedding_service.embed(chunk_text)
            
            documents.append(VectorDocument(
                id=chunk_id,
                text=chunk_text,
                embedding=embedding,
                metadata={
                    **metadata,
                    "parent_id": document_id,
                    "chunk_index": i,
                    "chunk_start": start_pos,
                    "total_chunks": len(chunks),
                }
            ))
        
        # Upsert to vector DB
        count = await self.vector_client.upsert(
            index_name=config["name"],
            documents=documents
        )
        
        self.logger.info(
            "document_indexed",
            document_id=document_id,
            index=config["name"],
            chunks=len(chunks)
        )
        
        return count
    
    async def index_batch(
        self,
        index_type: IndexType,
        documents: List[Dict[str, Any]],
        text_field: str = "text",
        id_field: str = "id",
        title_field: str = "title"
    ) -> int:
        """Index multiple documents in batch."""
        await self.ensure_indexes([index_type])
        
        config = self.INDEX_CONFIGS[index_type]
        
        # Generate embeddings in batch
        texts = [doc.get(text_field, "") for doc in documents]
        embeddings = await self.embedding_service.embed_batch(texts)
        
        # Create vector documents
        vector_docs = []
        for doc, embedding in zip(documents, embeddings):
            metadata = {k: v for k, v in doc.items() if k not in [text_field, id_field]}
            metadata["source_type"] = index_type.value
            metadata["indexed_at"] = datetime.utcnow().isoformat()
            
            vector_docs.append(VectorDocument(
                id=str(doc.get(id_field)),
                text=doc.get(text_field, "")[:1000],  # Truncate for storage
                embedding=embedding,
                metadata=metadata
            ))
        
        count = await self.vector_client.upsert(
            index_name=config["name"],
            documents=vector_docs
        )
        
        self.logger.info(
            "batch_indexed",
            index=config["name"],
            count=count
        )
        
        return count
    
    async def search(
        self,
        query: Union[str, SearchQuery],
        indexes: Optional[List[IndexType]] = None,
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None,
        min_score: float = 0.0
    ) -> List[SemanticSearchResult]:
        """
        Perform semantic search across indexes.
        
        Args:
            query: Search query text or SearchQuery object
            indexes: Indexes to search (default: all)
            top_k: Number of results per index
            filters: Metadata filters
            min_score: Minimum similarity score
            
        Returns:
            List of search results sorted by relevance
        """
        if isinstance(query, str):
            query = SearchQuery(
                text=query,
                indexes=indexes or list(IndexType),
                top_k=top_k,
                filters=filters or {},
                min_score=min_score
            )
        
        # Generate query embedding
        query_embedding = await self.embedding_service.embed(query.text)
        
        # Search each index
        all_results: List[SemanticSearchResult] = []
        search_tasks = []
        
        for index_type in query.indexes:
            config = self.INDEX_CONFIGS[index_type]
            search_tasks.append(
                self._search_index(
                    index_name=config["name"],
                    index_type=index_type,
                    query_embedding=query_embedding,
                    top_k=query.top_k,
                    filters=query.filters
                )
            )
        
        # Execute searches in parallel
        results_lists = await asyncio.gather(*search_tasks, return_exceptions=True)
        
        for results in results_lists:
            if isinstance(results, Exception):
                self.logger.error("search_error", error=str(results))
                continue
            all_results.extend(results)
        
        # Filter by min score
        all_results = [r for r in all_results if r.score >= query.min_score]
        
        # Sort by score
        all_results.sort(key=lambda x: x.score, reverse=True)
        
        # Apply reranking if requested
        if query.rerank and len(all_results) > 0:
            all_results = await self._rerank_results(query.text, all_results)
        
        return all_results[:query.top_k]
    
    async def _search_index(
        self,
        index_name: str,
        index_type: IndexType,
        query_embedding: List[float],
        top_k: int,
        filters: Dict[str, Any]
    ) -> List[SemanticSearchResult]:
        """Search a single index."""
        try:
            results = await self.vector_client.search(
                index_name=index_name,
                query_vector=query_embedding,
                top_k=top_k,
                filters=filters if filters else None
            )
            
            return [
                SemanticSearchResult(
                    id=r.id,
                    score=r.score,
                    title=r.metadata.get("title", r.id),
                    snippet=r.text or r.metadata.get("text", "")[:200],
                    source_type=index_type.value,
                    source_index=index_name,
                    metadata=r.metadata,
                    created_at=datetime.fromisoformat(r.metadata["indexed_at"])
                    if "indexed_at" in r.metadata else None
                )
                for r in results
            ]
            
        except Exception as e:
            self.logger.error(
                "index_search_failed",
                index=index_name,
                error=str(e)
            )
            return []
    
    async def _rerank_results(
        self,
        query: str,
        results: List[SemanticSearchResult],
        top_k: int = 10
    ) -> List[SemanticSearchResult]:
        """Rerank results using cross-encoder model (TODO: implement)."""
        # For now, just return as-is
        # Future: Use cross-encoder model for better ranking
        return results
    
    def _chunk_text(
        self,
        text: str,
        chunk_size: int = 1000,
        overlap: int = 200
    ) -> List[tuple]:
        """Split text into overlapping chunks."""
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence end
                for boundary in [". ", ".\n", "? ", "?\n", "! ", "!\n"]:
                    last_boundary = text.rfind(boundary, start, end)
                    if last_boundary > start + chunk_size // 2:
                        end = last_boundary + 1
                        break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append((chunk, start))
            
            start = end - overlap
        
        return chunks
    
    async def delete_document(
        self,
        index_type: IndexType,
        document_id: str
    ) -> bool:
        """Delete a document and its chunks from the index."""
        config = self.INDEX_CONFIGS[index_type]
        
        # Delete by ID pattern (handles chunks)
        await self.vector_client.delete(
            index_name=config["name"],
            filters={"parent_id": document_id}
        )
        
        # Also try direct ID
        await self.vector_client.delete(
            index_name=config["name"],
            ids=[document_id]
        )
        
        self.logger.info(
            "document_deleted",
            document_id=document_id,
            index=config["name"]
        )
        
        return True
    
    async def get_similar_documents(
        self,
        index_type: IndexType,
        document_id: str,
        top_k: int = 5
    ) -> List[SemanticSearchResult]:
        """Find documents similar to a given document."""
        config = self.INDEX_CONFIGS[index_type]
        
        # Get document embedding (would need to fetch from DB)
        # For now, this is a placeholder
        raise NotImplementedError("TODO: Implement document similarity")
    
    async def get_index_stats(self) -> Dict[str, Any]:
        """Get statistics for all indexes."""
        stats = {}
        
        for index_type in IndexType:
            config = self.INDEX_CONFIGS[index_type]
            try:
                index_stats = await self.vector_client.get_stats(config["name"])
                stats[index_type.value] = {
                    "total_vectors": index_stats.total_vectors,
                    "dimensions": index_stats.dimensions,
                    "namespaces": index_stats.namespaces,
                }
            except Exception as e:
                stats[index_type.value] = {"error": str(e)}
        
        return stats


# Singleton instance
_search_service: Optional[SemanticSearchService] = None


def get_search_service() -> SemanticSearchService:
    """Get or create search service instance."""
    global _search_service
    
    if _search_service is None:
        _search_service = SemanticSearchService()
    
    return _search_service
