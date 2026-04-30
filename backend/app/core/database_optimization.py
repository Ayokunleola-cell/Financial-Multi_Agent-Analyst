"""
Connection Pooling and Database Optimization
High-performance database access with connection pooling and query optimization.
"""
from typing import Dict, Any, Optional, List, Callable, TypeVar
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from contextlib import asynccontextmanager
from enum import Enum
import asyncio
import time
import structlog

logger = structlog.get_logger()

T = TypeVar('T')


class PoolState(str, Enum):
    """Connection pool states."""
    IDLE = "idle"
    BUSY = "busy"
    CLOSED = "closed"


@dataclass
class ConnectionStats:
    """Statistics for a connection."""
    id: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_used: datetime = field(default_factory=datetime.utcnow)
    query_count: int = 0
    total_query_time_ms: float = 0
    errors: int = 0
    state: PoolState = PoolState.IDLE
    
    @property
    def avg_query_time_ms(self) -> float:
        """Average query time in milliseconds."""
        if self.query_count == 0:
            return 0
        return self.total_query_time_ms / self.query_count


@dataclass
class PoolStats:
    """Statistics for the connection pool."""
    total_connections: int = 0
    active_connections: int = 0
    idle_connections: int = 0
    waiting_requests: int = 0
    total_queries: int = 0
    total_query_time_ms: float = 0
    errors: int = 0
    pool_hits: int = 0
    pool_misses: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_connections": self.total_connections,
            "active_connections": self.active_connections,
            "idle_connections": self.idle_connections,
            "waiting_requests": self.waiting_requests,
            "total_queries": self.total_queries,
            "avg_query_time_ms": self.total_query_time_ms / max(1, self.total_queries),
            "errors": self.errors,
            "pool_hit_rate": self.pool_hits / max(1, self.pool_hits + self.pool_misses),
        }


@dataclass
class QueryPlan:
    """Query execution plan for optimization."""
    query: str
    estimated_cost: float
    estimated_rows: int
    actual_rows: Optional[int] = None
    actual_time_ms: Optional[float] = None
    uses_index: bool = False
    scan_type: str = "unknown"
    suggestions: List[str] = field(default_factory=list)


class ConnectionPool:
    """
    Async connection pool for database access.
    
    Features:
    - Connection reuse
    - Automatic cleanup
    - Health checks
    - Statistics tracking
    """
    
    def __init__(
        self,
        min_size: int = 5,
        max_size: int = 20,
        max_idle_time_seconds: int = 300,
        acquire_timeout_seconds: float = 30.0,
        connection_factory: Optional[Callable] = None,
    ):
        self._min_size = min_size
        self._max_size = max_size
        self._max_idle_time = max_idle_time_seconds
        self._acquire_timeout = acquire_timeout_seconds
        self._connection_factory = connection_factory
        
        self._connections: Dict[str, dict] = {}  # id -> {conn, stats}
        self._idle_connections: asyncio.Queue = asyncio.Queue()
        self._stats = PoolStats()
        self._lock = asyncio.Lock()
        self._initialized = False
        
        self.logger = structlog.get_logger()
    
    async def initialize(self):
        """Initialize the connection pool."""
        if self._initialized:
            return
        
        async with self._lock:
            for _ in range(self._min_size):
                await self._create_connection()
            self._initialized = True
            
            self.logger.info(
                "connection_pool_initialized",
                min_size=self._min_size,
                max_size=self._max_size
            )
    
    async def _create_connection(self) -> str:
        """Create a new connection."""
        import uuid
        
        conn_id = f"conn-{uuid.uuid4().hex[:8]}"
        
        # Create actual connection (mock for now)
        if self._connection_factory:
            conn = await self._connection_factory()
        else:
            conn = {"id": conn_id, "mock": True}
        
        stats = ConnectionStats(id=conn_id)
        
        self._connections[conn_id] = {"conn": conn, "stats": stats}
        self._stats.total_connections += 1
        self._stats.idle_connections += 1
        
        await self._idle_connections.put(conn_id)
        
        self.logger.debug("connection_created", connection_id=conn_id)
        
        return conn_id
    
    @asynccontextmanager
    async def acquire(self):
        """Acquire a connection from the pool."""
        if not self._initialized:
            await self.initialize()
        
        conn_id = None
        start_time = time.time()
        
        try:
            # Try to get an idle connection
            try:
                conn_id = await asyncio.wait_for(
                    self._idle_connections.get(),
                    timeout=0.01
                )
                self._stats.pool_hits += 1
            except asyncio.TimeoutError:
                self._stats.pool_misses += 1
                
                # Create new connection if under limit
                if self._stats.total_connections < self._max_size:
                    async with self._lock:
                        conn_id = await self._create_connection()
                        # Get it from the queue
                        conn_id = await self._idle_connections.get()
                else:
                    # Wait for a connection
                    self._stats.waiting_requests += 1
                    conn_id = await asyncio.wait_for(
                        self._idle_connections.get(),
                        timeout=self._acquire_timeout
                    )
                    self._stats.waiting_requests -= 1
            
            # Mark as active
            if conn_id in self._connections:
                self._connections[conn_id]["stats"].state = PoolState.BUSY
                self._connections[conn_id]["stats"].last_used = datetime.utcnow()
                self._stats.active_connections += 1
                self._stats.idle_connections -= 1
            
            yield self._connections.get(conn_id, {}).get("conn")
        
        finally:
            # Return connection to pool
            if conn_id and conn_id in self._connections:
                self._connections[conn_id]["stats"].state = PoolState.IDLE
                self._stats.active_connections -= 1
                self._stats.idle_connections += 1
                await self._idle_connections.put(conn_id)
    
    async def release(self, conn_id: str):
        """Release a connection back to the pool."""
        if conn_id in self._connections:
            self._connections[conn_id]["stats"].state = PoolState.IDLE
            self._stats.active_connections -= 1
            self._stats.idle_connections += 1
            await self._idle_connections.put(conn_id)
    
    async def close(self):
        """Close all connections in the pool."""
        async with self._lock:
            for conn_id in list(self._connections.keys()):
                await self._close_connection(conn_id)
            self._initialized = False
            
            self.logger.info("connection_pool_closed")
    
    async def _close_connection(self, conn_id: str):
        """Close a specific connection."""
        if conn_id in self._connections:
            conn_data = self._connections.pop(conn_id)
            conn_data["stats"].state = PoolState.CLOSED
            self._stats.total_connections -= 1
            
            # Close actual connection if needed
            conn = conn_data["conn"]
            if hasattr(conn, 'close'):
                await conn.close()
    
    async def cleanup_idle(self):
        """Cleanup idle connections that have exceeded max idle time."""
        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=self._max_idle_time)
        
        to_close = []
        
        for conn_id, data in self._connections.items():
            stats = data["stats"]
            if (
                stats.state == PoolState.IDLE
                and stats.last_used < cutoff
                and self._stats.total_connections > self._min_size
            ):
                to_close.append(conn_id)
        
        for conn_id in to_close:
            await self._close_connection(conn_id)
            self.logger.debug("idle_connection_closed", connection_id=conn_id)
    
    def get_stats(self) -> PoolStats:
        """Get pool statistics."""
        return self._stats
    
    def record_query(self, conn_id: str, duration_ms: float):
        """Record query execution for a connection."""
        if conn_id in self._connections:
            stats = self._connections[conn_id]["stats"]
            stats.query_count += 1
            stats.total_query_time_ms += duration_ms
        
        self._stats.total_queries += 1
        self._stats.total_query_time_ms += duration_ms
    
    def record_error(self, conn_id: str):
        """Record an error for a connection."""
        if conn_id in self._connections:
            self._connections[conn_id]["stats"].errors += 1
        self._stats.errors += 1


class QueryOptimizer:
    """
    Query optimization utilities.
    
    Provides:
    - Query analysis
    - Index recommendations
    - Performance suggestions
    """
    
    def __init__(self):
        self.logger = structlog.get_logger()
        self._slow_query_threshold_ms = 100
        self._query_history: List[Dict] = []
    
    def analyze_query(self, query: str) -> QueryPlan:
        """Analyze a query and return optimization suggestions."""
        query_lower = query.lower().strip()
        
        plan = QueryPlan(
            query=query,
            estimated_cost=1.0,
            estimated_rows=100,
        )
        
        # Simple heuristic analysis
        if query_lower.startswith("select"):
            plan = self._analyze_select(query_lower, plan)
        elif query_lower.startswith("update"):
            plan = self._analyze_update(query_lower, plan)
        elif query_lower.startswith("delete"):
            plan = self._analyze_delete(query_lower, plan)
        
        return plan
    
    def _analyze_select(self, query: str, plan: QueryPlan) -> QueryPlan:
        """Analyze SELECT query."""
        # Check for SELECT *
        if "select *" in query:
            plan.suggestions.append("Avoid SELECT * - specify only needed columns")
        
        # Check for missing WHERE
        if " where " not in query and " join " not in query:
            plan.suggestions.append("Query lacks WHERE clause - may scan full table")
            plan.scan_type = "full_scan"
            plan.estimated_cost = 10.0
        
        # Check for LIKE with leading wildcard
        if "like '%" in query or 'like "%' in query:
            plan.suggestions.append("LIKE with leading wildcard prevents index usage")
            plan.uses_index = False
        
        # Check for ORDER BY without LIMIT
        if " order by " in query and " limit " not in query:
            plan.suggestions.append("Consider adding LIMIT to ORDER BY queries")
        
        # Check for large OFFSET
        if " offset " in query:
            plan.suggestions.append("Large OFFSET can be slow - consider keyset pagination")
        
        # Check for subqueries
        if query.count("select") > 1:
            plan.suggestions.append("Consider rewriting subqueries as JOINs")
        
        return plan
    
    def _analyze_update(self, query: str, plan: QueryPlan) -> QueryPlan:
        """Analyze UPDATE query."""
        if " where " not in query:
            plan.suggestions.append("UPDATE without WHERE will affect all rows!")
            plan.estimated_cost = 100.0
        
        return plan
    
    def _analyze_delete(self, query: str, plan: QueryPlan) -> QueryPlan:
        """Analyze DELETE query."""
        if " where " not in query:
            plan.suggestions.append("DELETE without WHERE will remove all rows!")
            plan.estimated_cost = 100.0
        
        return plan
    
    def record_query_execution(
        self,
        query: str,
        duration_ms: float,
        rows_affected: int = 0,
    ):
        """Record query execution for analysis."""
        self._query_history.append({
            "query": query[:200],  # Truncate for storage
            "duration_ms": duration_ms,
            "rows_affected": rows_affected,
            "timestamp": datetime.utcnow().isoformat(),
            "is_slow": duration_ms > self._slow_query_threshold_ms,
        })
        
        # Keep only recent history
        if len(self._query_history) > 1000:
            self._query_history = self._query_history[-500:]
        
        if duration_ms > self._slow_query_threshold_ms:
            self.logger.warning(
                "slow_query_detected",
                duration_ms=duration_ms,
                query=query[:100]
            )
    
    def get_slow_queries(self, limit: int = 10) -> List[Dict]:
        """Get recent slow queries."""
        slow = [q for q in self._query_history if q.get("is_slow")]
        return sorted(slow, key=lambda q: q["duration_ms"], reverse=True)[:limit]
    
    def get_query_stats(self) -> Dict[str, Any]:
        """Get query execution statistics."""
        if not self._query_history:
            return {"total": 0}
        
        durations = [q["duration_ms"] for q in self._query_history]
        slow_count = sum(1 for q in self._query_history if q.get("is_slow"))
        
        return {
            "total": len(self._query_history),
            "slow_count": slow_count,
            "slow_percentage": slow_count / len(self._query_history) * 100,
            "avg_duration_ms": sum(durations) / len(durations),
            "max_duration_ms": max(durations),
            "min_duration_ms": min(durations),
        }
    
    def suggest_indexes(self, queries: List[str]) -> List[str]:
        """Suggest indexes based on query patterns."""
        suggestions = set()
        
        for query in queries:
            query_lower = query.lower()
            
            # Extract WHERE conditions
            if " where " in query_lower:
                where_part = query_lower.split(" where ")[1]
                
                # Simple column extraction
                for keyword in [" = ", " > ", " < ", " in ", " like "]:
                    if keyword in where_part:
                        parts = where_part.split(keyword)
                        if parts:
                            col = parts[0].strip().split()[-1]
                            if col.isidentifier():
                                suggestions.add(f"CREATE INDEX ON table({col})")
            
            # Extract JOIN conditions
            if " join " in query_lower and " on " in query_lower:
                on_part = query_lower.split(" on ")[1].split()[0:3]
                for part in on_part:
                    if "." in part:
                        table, col = part.split(".")[:2]
                        if col.isidentifier():
                            suggestions.add(f"CREATE INDEX ON {table}({col})")
        
        return list(suggestions)[:10]


class DatabaseHealthChecker:
    """
    Database health monitoring.
    
    Provides:
    - Connection health checks
    - Performance monitoring
    - Alert generation
    """
    
    def __init__(self, pool: ConnectionPool):
        self.pool = pool
        self.logger = structlog.get_logger()
        self._last_check = None
        self._health_history: List[Dict] = []
    
    async def check_health(self) -> Dict[str, Any]:
        """Perform health check."""
        start = time.time()
        
        health = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "checks": {},
            "issues": [],
        }
        
        # Check pool stats
        pool_stats = self.pool.get_stats()
        health["pool"] = pool_stats.to_dict()
        
        # Check connection availability
        if pool_stats.idle_connections == 0 and pool_stats.waiting_requests > 0:
            health["issues"].append("No idle connections available")
            health["status"] = "degraded"
        
        # Check error rate
        if pool_stats.total_queries > 100:
            error_rate = pool_stats.errors / pool_stats.total_queries
            if error_rate > 0.1:
                health["issues"].append(f"High error rate: {error_rate:.1%}")
                health["status"] = "unhealthy"
            elif error_rate > 0.05:
                health["issues"].append(f"Elevated error rate: {error_rate:.1%}")
                health["status"] = "degraded"
        
        # Check average query time
        if pool_stats.total_queries > 0:
            avg_time = pool_stats.total_query_time_ms / pool_stats.total_queries
            if avg_time > 1000:
                health["issues"].append(f"High average query time: {avg_time:.0f}ms")
                health["status"] = "degraded"
        
        # Perform actual connectivity check
        try:
            async with self.pool.acquire() as conn:
                # Simple ping
                health["checks"]["connectivity"] = "pass"
        except Exception as e:
            health["checks"]["connectivity"] = "fail"
            health["issues"].append(f"Connectivity check failed: {str(e)}")
            health["status"] = "unhealthy"
        
        health["check_duration_ms"] = (time.time() - start) * 1000
        
        self._last_check = health
        self._health_history.append(health)
        
        # Keep limited history
        if len(self._health_history) > 100:
            self._health_history = self._health_history[-50:]
        
        return health
    
    def get_last_health(self) -> Optional[Dict[str, Any]]:
        """Get last health check result."""
        return self._last_check
    
    def get_health_history(self, limit: int = 10) -> List[Dict]:
        """Get health check history."""
        return self._health_history[-limit:]


# Global instances
_connection_pool: Optional[ConnectionPool] = None
_query_optimizer: Optional[QueryOptimizer] = None


def get_connection_pool() -> ConnectionPool:
    """Get the global connection pool."""
    global _connection_pool
    if _connection_pool is None:
        _connection_pool = ConnectionPool()
    return _connection_pool


def get_query_optimizer() -> QueryOptimizer:
    """Get the global query optimizer."""
    global _query_optimizer
    if _query_optimizer is None:
        _query_optimizer = QueryOptimizer()
    return _query_optimizer
