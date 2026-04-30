"""
Vector Search & Semantic Layer
Stage 4: Enable semantic search across all integrated data.

This module provides:
- Vector database integration (Pinecone, FAISS)
- Embedding generation (OpenAI, Sentence Transformers)
- Semantic search service
- Document indexing
- Customer 360 unified view
"""
from app.vector.client import (
    VectorDBBase,
    VectorDBProvider,
    VectorDocument,
    SearchResult,
    IndexStats,
    PineconeClient,
    FAISSClient,
    get_vector_client,
    get_default_client,
)

from app.vector.embeddings import (
    EmbeddingService,
    EmbeddingProvider,
    EmbeddingConfig,
    get_embedding_service,
)

from app.vector.search import (
    SemanticSearchService,
    SemanticSearchResult,
    SearchQuery,
    IndexType,
    get_search_service,
)

from app.vector.indexer import (
    DocumentIndexer,
    IndexingJob,
    IndexingConfig,
    DocumentStatus,
    get_document_indexer,
)

from app.vector.customer_360 import (
    Customer360Service,
    Customer360View,
    CustomerFinancials,
    CustomerCommunication,
    CustomerContracts,
    ChurnPrediction,
    CustomerHealthStatus,
    get_customer_360_service,
)

__all__ = [
    # Vector DB
    "VectorDBBase",
    "VectorDBProvider",
    "VectorDocument",
    "SearchResult",
    "IndexStats",
    "PineconeClient",
    "FAISSClient",
    "get_vector_client",
    "get_default_client",
    
    # Embeddings
    "EmbeddingService",
    "EmbeddingProvider",
    "EmbeddingConfig",
    "get_embedding_service",
    
    # Search
    "SemanticSearchService",
    "SemanticSearchResult",
    "SearchQuery",
    "IndexType",
    "get_search_service",
    
    # Indexer
    "DocumentIndexer",
    "IndexingJob",
    "IndexingConfig",
    "DocumentStatus",
    "get_document_indexer",
    
    # Customer 360
    "Customer360Service",
    "Customer360View",
    "CustomerFinancials",
    "CustomerCommunication",
    "CustomerContracts",
    "ChurnPrediction",
    "CustomerHealthStatus",
    "get_customer_360_service",
]
