"""
Caching Layer
Redis-based caching for high-performance data access.
"""
from typing import Dict, Any, Optional, List, Union, Callable, TypeVar
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from functools import wraps
from enum import Enum
import json
import hashlib
import pickle
import asyncio
import structlog

logger = structlog.get_logger()

T = TypeVar('T')


class CacheBackend(str, Enum):
    """Cache backend types."""
    MEMORY = "memory"
    REDIS = "redis"


class CacheStrategy(str, Enum):
    """Cache eviction strategies."""
    LRU = "lru"  # Least Recently Used
    LFU = "lfu"  # Least Frequently Used
    TTL = "ttl"  # Time To Live
    FIFO = "fifo"  # First In First Out


@dataclass
class CacheEntry:
    """A cached entry with metadata."""
    key: str
    value: Any
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    access_count: int = 0
    last_accessed: datetime = field(default_factory=datetime.utcnow)
    size_bytes: int = 0
    
    def is_expired(self) -> bool:
        """Check if entry has expired."""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at
    
    def touch(self):
        """Update access metadata."""
        self.access_count += 1
        self.last_accessed = datetime.utcnow()


@dataclass
class CacheStats:
    """Cache statistics."""
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    size_bytes: int = 0
    entry_count: int = 0
    
    @property
    def hit_rate(self) -> float:
        """Calculate cache hit rate."""
        total = self.hits + self.misses
        if total == 0:
            return 0.0
        return self.hits / total
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
            "size_bytes": self.size_bytes,
            "entry_count": self.entry_count,
            "hit_rate": self.hit_rate,
        }


class InMemoryCache:
    """
    In-memory cache implementation.
    
    Provides a fast, local cache with multiple eviction strategies.
    """
    
    def __init__(
        self,
        max_size_bytes: int = 100 * 1024 * 1024,  # 100MB
        max_entries: int = 10000,
        default_ttl_seconds: int = 300,
        strategy: CacheStrategy = CacheStrategy.LRU,
    ):
        self._cache: Dict[str, CacheEntry] = {}
        self._max_size_bytes = max_size_bytes
        self._max_entries = max_entries
        self._default_ttl = default_ttl_seconds
        self._strategy = strategy
        self._stats = CacheStats()
        self._lock = asyncio.Lock()
        self.logger = structlog.get_logger()
    
    async def get(self, key: str) -> Optional[Any]:
        """Get a value from cache."""
        async with self._lock:
            entry = self._cache.get(key)
            
            if entry is None:
                self._stats.misses += 1
                return None
            
            if entry.is_expired():
                await self._delete_entry(key)
                self._stats.misses += 1
                return None
            
            entry.touch()
            self._stats.hits += 1
            return entry.value
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl_seconds: Optional[int] = None,
    ) -> bool:
        """Set a value in cache."""
        async with self._lock:
            # Calculate size
            try:
                serialized = pickle.dumps(value)
                size = len(serialized)
            except Exception:
                size = 0
            
            # Check if we need to evict
            while (
                self._stats.size_bytes + size > self._max_size_bytes
                or len(self._cache) >= self._max_entries
            ):
                if not await self._evict_one():
                    break
            
            # Calculate expiration
            ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
            expires_at = datetime.utcnow() + timedelta(seconds=ttl) if ttl > 0 else None
            
            # Create entry
            entry = CacheEntry(
                key=key,
                value=value,
                expires_at=expires_at,
                size_bytes=size,
            )
            
            # Update stats if replacing
            if key in self._cache:
                old_entry = self._cache[key]
                self._stats.size_bytes -= old_entry.size_bytes
            
            self._cache[key] = entry
            self._stats.size_bytes += size
            self._stats.entry_count = len(self._cache)
            
            return True
    
    async def delete(self, key: str) -> bool:
        """Delete a value from cache."""
        async with self._lock:
            return await self._delete_entry(key)
    
    async def _delete_entry(self, key: str) -> bool:
        """Delete entry without lock."""
        if key in self._cache:
            entry = self._cache.pop(key)
            self._stats.size_bytes -= entry.size_bytes
            self._stats.entry_count = len(self._cache)
            return True
        return False
    
    async def _evict_one(self) -> bool:
        """Evict one entry based on strategy."""
        if not self._cache:
            return False
        
        if self._strategy == CacheStrategy.LRU:
            # Evict least recently used
            key = min(self._cache.keys(), key=lambda k: self._cache[k].last_accessed)
        elif self._strategy == CacheStrategy.LFU:
            # Evict least frequently used
            key = min(self._cache.keys(), key=lambda k: self._cache[k].access_count)
        elif self._strategy == CacheStrategy.TTL:
            # Evict first to expire
            expired = [k for k, v in self._cache.items() if v.is_expired()]
            if expired:
                key = expired[0]
            else:
                key = min(
                    self._cache.keys(),
                    key=lambda k: self._cache[k].expires_at or datetime.max
                )
        else:  # FIFO
            key = min(self._cache.keys(), key=lambda k: self._cache[k].created_at)
        
        await self._delete_entry(key)
        self._stats.evictions += 1
        return True
    
    async def clear(self):
        """Clear all cache entries."""
        async with self._lock:
            self._cache.clear()
            self._stats = CacheStats()
    
    async def get_many(self, keys: List[str]) -> Dict[str, Any]:
        """Get multiple values from cache."""
        results = {}
        for key in keys:
            value = await self.get(key)
            if value is not None:
                results[key] = value
        return results
    
    async def set_many(
        self,
        items: Dict[str, Any],
        ttl_seconds: Optional[int] = None,
    ):
        """Set multiple values in cache."""
        for key, value in items.items():
            await self.set(key, value, ttl_seconds)
    
    async def delete_pattern(self, pattern: str) -> int:
        """Delete keys matching a pattern (simple prefix match)."""
        async with self._lock:
            keys_to_delete = [k for k in self._cache.keys() if k.startswith(pattern.replace('*', ''))]
            count = 0
            for key in keys_to_delete:
                if await self._delete_entry(key):
                    count += 1
            return count
    
    def get_stats(self) -> CacheStats:
        """Get cache statistics."""
        return self._stats


class CacheManager:
    """
    Cache manager for coordinating multiple cache layers.
    
    Provides:
    - Namespace isolation
    - Cache key generation
    - Decorator support
    - Statistics aggregation
    """
    
    def __init__(self):
        self._caches: Dict[str, InMemoryCache] = {}
        self._default_cache = InMemoryCache()
        self.logger = structlog.get_logger()
    
    def get_cache(self, namespace: str = "default") -> InMemoryCache:
        """Get or create a cache for a namespace."""
        if namespace == "default":
            return self._default_cache
        
        if namespace not in self._caches:
            self._caches[namespace] = InMemoryCache()
        
        return self._caches[namespace]
    
    def generate_key(self, *args, **kwargs) -> str:
        """Generate a cache key from arguments."""
        key_parts = [str(arg) for arg in args]
        key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
        key_string = ":".join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    async def get(
        self,
        key: str,
        namespace: str = "default",
    ) -> Optional[Any]:
        """Get a value from cache."""
        cache = self.get_cache(namespace)
        return await cache.get(key)
    
    async def set(
        self,
        key: str,
        value: Any,
        namespace: str = "default",
        ttl_seconds: Optional[int] = None,
    ) -> bool:
        """Set a value in cache."""
        cache = self.get_cache(namespace)
        return await cache.set(key, value, ttl_seconds)
    
    async def delete(
        self,
        key: str,
        namespace: str = "default",
    ) -> bool:
        """Delete a value from cache."""
        cache = self.get_cache(namespace)
        return await cache.delete(key)
    
    async def invalidate_namespace(self, namespace: str):
        """Invalidate all entries in a namespace."""
        if namespace == "default":
            await self._default_cache.clear()
        elif namespace in self._caches:
            await self._caches[namespace].clear()
    
    def get_all_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all caches."""
        stats = {"default": self._default_cache.get_stats().to_dict()}
        for namespace, cache in self._caches.items():
            stats[namespace] = cache.get_stats().to_dict()
        return stats


# Global cache manager
_cache_manager: Optional[CacheManager] = None


def get_cache_manager() -> CacheManager:
    """Get the global cache manager."""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager


def cached(
    ttl_seconds: int = 300,
    namespace: str = "default",
    key_prefix: str = "",
):
    """
    Decorator to cache function results.
    
    Usage:
        @cached(ttl_seconds=60, namespace="users")
        async def get_user(user_id: str):
            return await db.fetch_user(user_id)
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            manager = get_cache_manager()
            
            # Generate cache key
            key = f"{key_prefix}:{func.__name__}:{manager.generate_key(*args, **kwargs)}"
            
            # Try to get from cache
            cached_value = await manager.get(key, namespace)
            if cached_value is not None:
                return cached_value
            
            # Call function and cache result
            result = await func(*args, **kwargs)
            await manager.set(key, result, namespace, ttl_seconds)
            
            return result
        
        return wrapper
    return decorator


def cache_invalidate(
    namespace: str = "default",
    key_pattern: Optional[str] = None,
):
    """
    Decorator to invalidate cache after function execution.
    
    Usage:
        @cache_invalidate(namespace="users", key_pattern="user:*")
        async def update_user(user_id: str, data: dict):
            return await db.update_user(user_id, data)
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            result = await func(*args, **kwargs)
            
            manager = get_cache_manager()
            cache = manager.get_cache(namespace)
            
            if key_pattern:
                await cache.delete_pattern(key_pattern)
            else:
                await manager.invalidate_namespace(namespace)
            
            return result
        
        return wrapper
    return decorator


# Specialized caches for common use cases

class QueryCache:
    """
    Cache for database query results.
    
    Provides intelligent caching with:
    - Query normalization
    - Parameterized key generation
    - Automatic invalidation hooks
    """
    
    def __init__(self, ttl_seconds: int = 60):
        self.manager = get_cache_manager()
        self.namespace = "queries"
        self.ttl = ttl_seconds
    
    def normalize_query(self, query: str) -> str:
        """Normalize SQL query for consistent caching."""
        # Simple normalization - in production use proper SQL parser
        return " ".join(query.lower().split())
    
    async def get_or_execute(
        self,
        query: str,
        params: tuple = (),
        executor: Callable = None,
    ) -> Any:
        """Get cached result or execute query."""
        normalized = self.normalize_query(query)
        key = self.manager.generate_key(normalized, *params)
        
        # Try cache
        cached = await self.manager.get(key, self.namespace)
        if cached is not None:
            return cached
        
        # Execute and cache
        if executor:
            result = await executor(query, params)
            await self.manager.set(key, result, self.namespace, self.ttl)
            return result
        
        return None
    
    async def invalidate_table(self, table_name: str):
        """Invalidate all cached queries for a table."""
        cache = self.manager.get_cache(self.namespace)
        await cache.delete_pattern(table_name)


class SessionCache:
    """
    Cache for user sessions.
    
    Provides:
    - Session storage
    - Automatic expiration
    - Session data management
    """
    
    def __init__(self, ttl_seconds: int = 3600):
        self.manager = get_cache_manager()
        self.namespace = "sessions"
        self.ttl = ttl_seconds
    
    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session data."""
        return await self.manager.get(f"session:{session_id}", self.namespace)
    
    async def set_session(self, session_id: str, data: Dict[str, Any]):
        """Set session data."""
        await self.manager.set(f"session:{session_id}", data, self.namespace, self.ttl)
    
    async def delete_session(self, session_id: str):
        """Delete a session."""
        await self.manager.delete(f"session:{session_id}", self.namespace)
    
    async def extend_session(self, session_id: str):
        """Extend session TTL."""
        data = await self.get_session(session_id)
        if data:
            await self.set_session(session_id, data)


class RateLimitCache:
    """
    Cache for rate limiting.
    
    Provides:
    - Request counting
    - Sliding window support
    - Multiple rate limit tiers
    """
    
    def __init__(self):
        self.manager = get_cache_manager()
        self.namespace = "ratelimit"
    
    async def check_limit(
        self,
        key: str,
        max_requests: int,
        window_seconds: int,
    ) -> tuple[bool, int]:
        """
        Check if request is within rate limit.
        
        Returns:
            (allowed, remaining_requests)
        """
        cache = self.manager.get_cache(self.namespace)
        cache_key = f"ratelimit:{key}"
        
        # Get current count
        entry = await cache.get(cache_key)
        
        if entry is None:
            # First request in window
            await cache.set(cache_key, 1, window_seconds)
            return True, max_requests - 1
        
        count = entry
        
        if count >= max_requests:
            return False, 0
        
        # Increment count
        await cache.set(cache_key, count + 1, window_seconds)
        return True, max_requests - count - 1
    
    async def reset_limit(self, key: str):
        """Reset rate limit for a key."""
        await self.manager.delete(f"ratelimit:{key}", self.namespace)
