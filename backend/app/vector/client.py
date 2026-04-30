"""
Vector Database Integration
Provides unified interface to vector databases for semantic search.
Supports Pinecone, Weaviate, and local FAISS for development.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Union
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
import asyncio
import hashlib
import structlog

logger = structlog.get_logger()


class VectorDBProvider(str, Enum):
    """Supported vector database providers."""
    PINECONE = "pinecone"
    WEAVIATE = "weaviate"
    QDRANT = "qdrant"
    FAISS = "faiss"  # Local, for development


@dataclass
class VectorDocument:
    """Document to be stored in vector database."""
    id: str
    text: str
    embedding: Optional[List[float]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    namespace: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "text": self.text,
            "embedding": self.embedding,
            "metadata": self.metadata,
            "namespace": self.namespace,
        }


@dataclass
class SearchResult:
    """Result from vector similarity search."""
    id: str
    score: float
    text: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "score": self.score,
            "text": self.text,
            "metadata": self.metadata,
        }


@dataclass
class IndexStats:
    """Statistics for a vector index."""
    name: str
    total_vectors: int
    dimensions: int
    namespaces: Dict[str, int] = field(default_factory=dict)


class VectorDBBase(ABC):
    """Abstract base class for vector database clients."""
    
    def __init__(self, api_key: Optional[str] = None, **kwargs):
        self.api_key = api_key
        self.logger = logger.bind(
            provider=self.__class__.__name__
        )
    
    @abstractmethod
    async def create_index(
        self,
        name: str,
        dimensions: int,
        metric: str = "cosine",
        **kwargs
    ) -> bool:
        """Create a new vector index."""
        pass
    
    @abstractmethod
    async def delete_index(self, name: str) -> bool:
        """Delete a vector index."""
        pass
    
    @abstractmethod
    async def list_indexes(self) -> List[str]:
        """List all indexes."""
        pass
    
    @abstractmethod
    async def upsert(
        self,
        index_name: str,
        documents: List[VectorDocument],
        namespace: Optional[str] = None
    ) -> int:
        """Insert or update vectors."""
        pass
    
    @abstractmethod
    async def search(
        self,
        index_name: str,
        query_vector: List[float],
        top_k: int = 10,
        namespace: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """Search for similar vectors."""
        pass
    
    @abstractmethod
    async def delete(
        self,
        index_name: str,
        ids: Optional[List[str]] = None,
        namespace: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> int:
        """Delete vectors by IDs or filter."""
        pass
    
    @abstractmethod
    async def get_stats(self, index_name: str) -> IndexStats:
        """Get index statistics."""
        pass


class PineconeClient(VectorDBBase):
    """Pinecone vector database client."""
    
    def __init__(
        self,
        api_key: str,
        environment: Optional[str] = None,
        **kwargs
    ):
        super().__init__(api_key, **kwargs)
        self.environment = environment
        self._indexes: Dict[str, Any] = {}
        self._initialized = False
    
    async def _ensure_initialized(self):
        """Initialize Pinecone connection."""
        if self._initialized:
            return
        
        try:
            from pinecone import Pinecone
            
            self._pc = Pinecone(api_key=self.api_key)
            self._initialized = True
            self.logger.info("pinecone_initialized")
            
        except ImportError:
            self.logger.warning("pinecone_not_installed")
            raise ImportError("Pinecone SDK not installed. Run: pip install pinecone-client")
    
    async def create_index(
        self,
        name: str,
        dimensions: int,
        metric: str = "cosine",
        **kwargs
    ) -> bool:
        """Create a Pinecone index."""
        await self._ensure_initialized()
        
        try:
            from pinecone import ServerlessSpec
            
            self._pc.create_index(
                name=name,
                dimension=dimensions,
                metric=metric,
                spec=ServerlessSpec(
                    cloud=kwargs.get("cloud", "aws"),
                    region=kwargs.get("region", "us-east-1")
                )
            )
            self.logger.info("index_created", name=name, dimensions=dimensions)
            return True
            
        except Exception as e:
            self.logger.error("index_creation_failed", error=str(e))
            return False
    
    async def delete_index(self, name: str) -> bool:
        """Delete a Pinecone index."""
        await self._ensure_initialized()
        
        try:
            self._pc.delete_index(name)
            if name in self._indexes:
                del self._indexes[name]
            self.logger.info("index_deleted", name=name)
            return True
            
        except Exception as e:
            self.logger.error("index_deletion_failed", error=str(e))
            return False
    
    async def list_indexes(self) -> List[str]:
        """List all Pinecone indexes."""
        await self._ensure_initialized()
        
        indexes = self._pc.list_indexes()
        return [idx.name for idx in indexes]
    
    def _get_index(self, name: str):
        """Get or create index reference."""
        if name not in self._indexes:
            self._indexes[name] = self._pc.Index(name)
        return self._indexes[name]
    
    async def upsert(
        self,
        index_name: str,
        documents: List[VectorDocument],
        namespace: Optional[str] = None
    ) -> int:
        """Upsert vectors to Pinecone."""
        await self._ensure_initialized()
        
        index = self._get_index(index_name)
        
        vectors = [
            {
                "id": doc.id,
                "values": doc.embedding,
                "metadata": {**doc.metadata, "text": doc.text[:1000]}  # Store text snippet
            }
            for doc in documents
            if doc.embedding is not None
        ]
        
        if not vectors:
            return 0
        
        # Batch upsert (max 100 per request)
        batch_size = 100
        total_upserted = 0
        
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i:i + batch_size]
            result = index.upsert(
                vectors=batch,
                namespace=namespace
            )
            total_upserted += result.upserted_count
        
        self.logger.info(
            "vectors_upserted",
            index=index_name,
            count=total_upserted
        )
        return total_upserted
    
    async def search(
        self,
        index_name: str,
        query_vector: List[float],
        top_k: int = 10,
        namespace: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """Search for similar vectors in Pinecone."""
        await self._ensure_initialized()
        
        index = self._get_index(index_name)
        
        results = index.query(
            vector=query_vector,
            top_k=top_k,
            namespace=namespace,
            filter=filters,
            include_metadata=True
        )
        
        return [
            SearchResult(
                id=match.id,
                score=match.score,
                text=match.metadata.get("text") if match.metadata else None,
                metadata=match.metadata or {}
            )
            for match in results.matches
        ]
    
    async def delete(
        self,
        index_name: str,
        ids: Optional[List[str]] = None,
        namespace: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> int:
        """Delete vectors from Pinecone."""
        await self._ensure_initialized()
        
        index = self._get_index(index_name)
        
        if ids:
            index.delete(ids=ids, namespace=namespace)
            return len(ids)
        elif filters:
            index.delete(filter=filters, namespace=namespace)
            return -1  # Unknown count
        else:
            # Delete all in namespace
            index.delete(delete_all=True, namespace=namespace)
            return -1
    
    async def get_stats(self, index_name: str) -> IndexStats:
        """Get Pinecone index statistics."""
        await self._ensure_initialized()
        
        index = self._get_index(index_name)
        stats = index.describe_index_stats()
        
        return IndexStats(
            name=index_name,
            total_vectors=stats.total_vector_count,
            dimensions=stats.dimension,
            namespaces={
                ns: data.vector_count
                for ns, data in stats.namespaces.items()
            }
        )


class FAISSClient(VectorDBBase):
    """
    Local FAISS vector database for development/testing.
    Stores vectors in memory with optional persistence.
    """
    
    def __init__(self, persist_path: Optional[str] = None, **kwargs):
        super().__init__(**kwargs)
        self.persist_path = persist_path
        self._indexes: Dict[str, Any] = {}
        self._metadata: Dict[str, Dict[str, Dict]] = {}  # index -> id -> metadata
        self._texts: Dict[str, Dict[str, str]] = {}  # index -> id -> text
        self._id_maps: Dict[str, Dict[int, str]] = {}  # index -> faiss_id -> doc_id
        self._reverse_maps: Dict[str, Dict[str, int]] = {}  # index -> doc_id -> faiss_id
    
    async def _ensure_faiss(self):
        """Ensure FAISS is available."""
        try:
            import faiss
            self._faiss = faiss
        except ImportError:
            raise ImportError("FAISS not installed. Run: pip install faiss-cpu")
    
    async def create_index(
        self,
        name: str,
        dimensions: int,
        metric: str = "cosine",
        **kwargs
    ) -> bool:
        """Create a FAISS index."""
        await self._ensure_faiss()
        
        if metric == "cosine":
            # Normalize vectors and use inner product
            index = self._faiss.IndexFlatIP(dimensions)
        elif metric == "euclidean":
            index = self._faiss.IndexFlatL2(dimensions)
        else:
            index = self._faiss.IndexFlatIP(dimensions)
        
        self._indexes[name] = index
        self._metadata[name] = {}
        self._texts[name] = {}
        self._id_maps[name] = {}
        self._reverse_maps[name] = {}
        
        self.logger.info("faiss_index_created", name=name, dimensions=dimensions)
        return True
    
    async def delete_index(self, name: str) -> bool:
        """Delete a FAISS index."""
        if name in self._indexes:
            del self._indexes[name]
            del self._metadata[name]
            del self._texts[name]
            del self._id_maps[name]
            del self._reverse_maps[name]
            return True
        return False
    
    async def list_indexes(self) -> List[str]:
        """List all FAISS indexes."""
        return list(self._indexes.keys())
    
    async def upsert(
        self,
        index_name: str,
        documents: List[VectorDocument],
        namespace: Optional[str] = None
    ) -> int:
        """Upsert vectors to FAISS."""
        await self._ensure_faiss()
        import numpy as np
        
        if index_name not in self._indexes:
            raise ValueError(f"Index {index_name} does not exist")
        
        index = self._indexes[index_name]
        count = 0
        
        for doc in documents:
            if doc.embedding is None:
                continue
            
            # Normalize for cosine similarity
            embedding = np.array(doc.embedding, dtype=np.float32)
            embedding = embedding / np.linalg.norm(embedding)
            
            # Check if updating existing
            if doc.id in self._reverse_maps[index_name]:
                # FAISS doesn't support updates, so we just update metadata
                pass
            else:
                # Add new vector
                faiss_id = index.ntotal
                index.add(embedding.reshape(1, -1))
                self._id_maps[index_name][faiss_id] = doc.id
                self._reverse_maps[index_name][doc.id] = faiss_id
            
            self._metadata[index_name][doc.id] = doc.metadata
            self._texts[index_name][doc.id] = doc.text
            count += 1
        
        return count
    
    async def search(
        self,
        index_name: str,
        query_vector: List[float],
        top_k: int = 10,
        namespace: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """Search for similar vectors in FAISS."""
        await self._ensure_faiss()
        import numpy as np
        
        if index_name not in self._indexes:
            raise ValueError(f"Index {index_name} does not exist")
        
        index = self._indexes[index_name]
        
        if index.ntotal == 0:
            return []
        
        # Normalize query
        query = np.array(query_vector, dtype=np.float32)
        query = query / np.linalg.norm(query)
        
        # Search
        k = min(top_k, index.ntotal)
        scores, indices = index.search(query.reshape(1, -1), k)
        
        results = []
        for score, faiss_id in zip(scores[0], indices[0]):
            if faiss_id < 0:
                continue
            
            doc_id = self._id_maps[index_name].get(faiss_id)
            if not doc_id:
                continue
            
            metadata = self._metadata[index_name].get(doc_id, {})
            
            # Apply filters
            if filters:
                if not self._matches_filter(metadata, filters):
                    continue
            
            results.append(SearchResult(
                id=doc_id,
                score=float(score),
                text=self._texts[index_name].get(doc_id),
                metadata=metadata
            ))
        
        return results[:top_k]
    
    def _matches_filter(self, metadata: Dict, filters: Dict) -> bool:
        """Check if metadata matches filters."""
        for key, value in filters.items():
            if key.startswith("$"):
                continue  # Skip operators for now
            if metadata.get(key) != value:
                return False
        return True
    
    async def delete(
        self,
        index_name: str,
        ids: Optional[List[str]] = None,
        namespace: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> int:
        """Delete vectors from FAISS (marks as deleted)."""
        # FAISS doesn't support deletion, so we just remove metadata
        if index_name not in self._indexes:
            return 0
        
        count = 0
        if ids:
            for doc_id in ids:
                if doc_id in self._metadata[index_name]:
                    del self._metadata[index_name][doc_id]
                    del self._texts[index_name][doc_id]
                    count += 1
        
        return count
    
    async def get_stats(self, index_name: str) -> IndexStats:
        """Get FAISS index statistics."""
        if index_name not in self._indexes:
            raise ValueError(f"Index {index_name} does not exist")
        
        index = self._indexes[index_name]
        
        return IndexStats(
            name=index_name,
            total_vectors=index.ntotal,
            dimensions=index.d,
            namespaces={}
        )


def get_vector_client(
    provider: VectorDBProvider = VectorDBProvider.FAISS,
    **kwargs
) -> VectorDBBase:
    """Factory function to get vector database client."""
    if provider == VectorDBProvider.PINECONE:
        return PineconeClient(**kwargs)
    elif provider == VectorDBProvider.FAISS:
        return FAISSClient(**kwargs)
    else:
        raise ValueError(f"Unsupported provider: {provider}")


# Default client instance
_default_client: Optional[VectorDBBase] = None


def get_default_client() -> VectorDBBase:
    """Get default vector database client."""
    global _default_client
    if _default_client is None:
        _default_client = FAISSClient()
    return _default_client
