"""
Embedding Service
Generates vector embeddings for text using various models.
Supports OpenAI, Sentence Transformers, and Cohere.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Union
from enum import Enum
from dataclasses import dataclass
import asyncio
import hashlib
import structlog

logger = structlog.get_logger()


class EmbeddingProvider(str, Enum):
    """Supported embedding providers."""
    OPENAI = "openai"
    SENTENCE_TRANSFORMERS = "sentence_transformers"
    COHERE = "cohere"
    HUGGINGFACE = "huggingface"


@dataclass
class EmbeddingConfig:
    """Configuration for embedding generation."""
    provider: EmbeddingProvider = EmbeddingProvider.OPENAI
    model: str = "text-embedding-3-small"
    dimensions: int = 1536
    batch_size: int = 100
    max_tokens: int = 8191
    api_key: Optional[str] = None


class EmbeddingCache:
    """Simple in-memory cache for embeddings."""
    
    def __init__(self, max_size: int = 10000):
        self.cache: Dict[str, List[float]] = {}
        self.max_size = max_size
    
    def _hash_text(self, text: str, model: str) -> str:
        """Generate cache key from text and model."""
        return hashlib.sha256(f"{model}:{text}".encode()).hexdigest()
    
    def get(self, text: str, model: str) -> Optional[List[float]]:
        """Get cached embedding."""
        key = self._hash_text(text, model)
        return self.cache.get(key)
    
    def set(self, text: str, model: str, embedding: List[float]):
        """Cache embedding."""
        if len(self.cache) >= self.max_size:
            # Remove oldest entries (simple LRU approximation)
            keys_to_remove = list(self.cache.keys())[:self.max_size // 4]
            for key in keys_to_remove:
                del self.cache[key]
        
        key = self._hash_text(text, model)
        self.cache[key] = embedding


class EmbeddingServiceBase(ABC):
    """Abstract base class for embedding services."""
    
    def __init__(self, config: EmbeddingConfig):
        self.config = config
        self.cache = EmbeddingCache()
        self.logger = logger.bind(
            provider=config.provider.value,
            model=config.model
        )
    
    @abstractmethod
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        pass
    
    @abstractmethod
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        pass
    
    def _truncate_text(self, text: str) -> str:
        """Truncate text to max tokens (approximate)."""
        # Rough approximation: 4 chars per token
        max_chars = self.config.max_tokens * 4
        if len(text) > max_chars:
            return text[:max_chars]
        return text


class OpenAIEmbeddingService(EmbeddingServiceBase):
    """OpenAI embedding service."""
    
    def __init__(self, config: EmbeddingConfig):
        super().__init__(config)
        self._client = None
    
    def _get_client(self):
        """Get or create OpenAI client."""
        if self._client is None:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(api_key=self.config.api_key)
        return self._client
    
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        # Check cache
        cached = self.cache.get(text, self.config.model)
        if cached:
            return cached
        
        text = self._truncate_text(text)
        
        client = self._get_client()
        response = await client.embeddings.create(
            model=self.config.model,
            input=text,
            dimensions=self.config.dimensions if "3" in self.config.model else None
        )
        
        embedding = response.data[0].embedding
        
        # Cache result
        self.cache.set(text, self.config.model, embedding)
        
        return embedding
    
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts in batches."""
        all_embeddings: List[List[float]] = []
        
        # Check cache first
        uncached_indices = []
        uncached_texts = []
        
        for i, text in enumerate(texts):
            cached = self.cache.get(text, self.config.model)
            if cached:
                all_embeddings.append((i, cached))
            else:
                uncached_indices.append(i)
                uncached_texts.append(self._truncate_text(text))
        
        # Batch process uncached texts
        if uncached_texts:
            client = self._get_client()
            
            for batch_start in range(0, len(uncached_texts), self.config.batch_size):
                batch_end = batch_start + self.config.batch_size
                batch = uncached_texts[batch_start:batch_end]
                batch_indices = uncached_indices[batch_start:batch_end]
                
                response = await client.embeddings.create(
                    model=self.config.model,
                    input=batch,
                    dimensions=self.config.dimensions if "3" in self.config.model else None
                )
                
                for j, data in enumerate(response.data):
                    original_idx = batch_indices[j]
                    original_text = texts[original_idx]
                    
                    # Cache
                    self.cache.set(original_text, self.config.model, data.embedding)
                    all_embeddings.append((original_idx, data.embedding))
        
        # Sort by original index and extract embeddings
        all_embeddings.sort(key=lambda x: x[0])
        return [emb for _, emb in all_embeddings]


class SentenceTransformerEmbeddingService(EmbeddingServiceBase):
    """Sentence Transformers embedding service (local)."""
    
    def __init__(self, config: EmbeddingConfig):
        super().__init__(config)
        self._model = None
    
    def _get_model(self):
        """Get or create model."""
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.config.model)
        return self._model
    
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        cached = self.cache.get(text, self.config.model)
        if cached:
            return cached
        
        text = self._truncate_text(text)
        
        # Run in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        model = self._get_model()
        
        embedding = await loop.run_in_executor(
            None,
            lambda: model.encode(text).tolist()
        )
        
        self.cache.set(text, self.config.model, embedding)
        return embedding
    
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        # Check cache
        uncached_texts = []
        cached_embeddings = {}
        
        for i, text in enumerate(texts):
            cached = self.cache.get(text, self.config.model)
            if cached:
                cached_embeddings[i] = cached
            else:
                uncached_texts.append((i, self._truncate_text(text)))
        
        # Generate uncached
        if uncached_texts:
            loop = asyncio.get_event_loop()
            model = self._get_model()
            
            texts_to_encode = [t for _, t in uncached_texts]
            embeddings = await loop.run_in_executor(
                None,
                lambda: model.encode(texts_to_encode).tolist()
            )
            
            for (idx, orig_text), embedding in zip(uncached_texts, embeddings):
                cached_embeddings[idx] = embedding
                self.cache.set(texts[idx], self.config.model, embedding)
        
        # Return in order
        return [cached_embeddings[i] for i in range(len(texts))]


class EmbeddingService:
    """
    Main embedding service with provider abstraction.
    """
    
    def __init__(
        self,
        provider: EmbeddingProvider = EmbeddingProvider.OPENAI,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        **kwargs
    ):
        # Default models per provider
        default_models = {
            EmbeddingProvider.OPENAI: "text-embedding-3-small",
            EmbeddingProvider.SENTENCE_TRANSFORMERS: "all-MiniLM-L6-v2",
            EmbeddingProvider.COHERE: "embed-english-v3.0",
        }
        
        # Default dimensions per model
        default_dimensions = {
            "text-embedding-3-small": 1536,
            "text-embedding-3-large": 3072,
            "text-embedding-ada-002": 1536,
            "all-MiniLM-L6-v2": 384,
            "all-mpnet-base-v2": 768,
        }
        
        model = model or default_models.get(provider)
        dimensions = kwargs.get("dimensions", default_dimensions.get(model, 1536))
        
        config = EmbeddingConfig(
            provider=provider,
            model=model,
            dimensions=dimensions,
            api_key=api_key,
            **kwargs
        )
        
        self.config = config
        self._service = self._create_service(config)
        self.logger = logger.bind(service="embedding", provider=provider.value)
    
    def _create_service(self, config: EmbeddingConfig) -> EmbeddingServiceBase:
        """Create the appropriate embedding service."""
        if config.provider == EmbeddingProvider.OPENAI:
            return OpenAIEmbeddingService(config)
        elif config.provider == EmbeddingProvider.SENTENCE_TRANSFORMERS:
            return SentenceTransformerEmbeddingService(config)
        else:
            raise ValueError(f"Unsupported provider: {config.provider}")
    
    @property
    def dimensions(self) -> int:
        """Get embedding dimensions."""
        return self.config.dimensions
    
    @property
    def model(self) -> str:
        """Get model name."""
        return self.config.model
    
    async def embed(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        return await self._service.generate_embedding(text)
    
    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        return await self._service.generate_embeddings(texts)
    
    async def embed_documents(
        self,
        documents: List[Dict[str, Any]],
        text_field: str = "text"
    ) -> List[Dict[str, Any]]:
        """Embed documents, adding 'embedding' field to each."""
        texts = [doc.get(text_field, "") for doc in documents]
        embeddings = await self.embed_batch(texts)
        
        for doc, embedding in zip(documents, embeddings):
            doc["embedding"] = embedding
        
        return documents


# Singleton instance
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service(
    provider: EmbeddingProvider = EmbeddingProvider.OPENAI,
    **kwargs
) -> EmbeddingService:
    """Get or create embedding service instance."""
    global _embedding_service
    
    if _embedding_service is None:
        _embedding_service = EmbeddingService(provider=provider, **kwargs)
    
    return _embedding_service
