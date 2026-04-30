"""
Enterprise Security Configuration
Security headers, CORS, rate limiting, encryption, and session management for enterprise deployments.
"""
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import base64
import hashlib
import hmac
import secrets
import os
import structlog
from functools import wraps

logger = structlog.get_logger()


# Security Headers Configuration
@dataclass
class SecurityHeaders:
    """Security headers configuration."""
    
    # Content Security Policy
    csp: str = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self' data:; connect-src 'self' https:;"
    
    # HSTS (HTTP Strict Transport Security)
    hsts_max_age: int = 31536000  # 1 year
    hsts_include_subdomains: bool = True
    hsts_preload: bool = True
    
    # Other headers
    frame_options: str = "DENY"  # X-Frame-Options
    content_type_options: str = "nosniff"  # X-Content-Type-Options
    xss_protection: str = "1; mode=block"  # X-XSS-Protection
    referrer_policy: str = "strict-origin-when-cross-origin"
    permissions_policy: str = "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()"
    
    def get_headers(self) -> Dict[str, str]:
        """Get all security headers as a dictionary."""
        headers = {
            "Content-Security-Policy": self.csp,
            "X-Frame-Options": self.frame_options,
            "X-Content-Type-Options": self.content_type_options,
            "X-XSS-Protection": self.xss_protection,
            "Referrer-Policy": self.referrer_policy,
            "Permissions-Policy": self.permissions_policy,
        }
        
        # Add HSTS header
        hsts_value = f"max-age={self.hsts_max_age}"
        if self.hsts_include_subdomains:
            hsts_value += "; includeSubDomains"
        if self.hsts_preload:
            hsts_value += "; preload"
        headers["Strict-Transport-Security"] = hsts_value
        
        return headers


# CORS Configuration
@dataclass
class CORSConfig:
    """CORS configuration."""
    
    allowed_origins: List[str] = field(default_factory=lambda: ["*"])
    allowed_methods: List[str] = field(default_factory=lambda: ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
    allowed_headers: List[str] = field(default_factory=lambda: ["*"])
    exposed_headers: List[str] = field(default_factory=lambda: ["X-Request-ID", "X-Total-Count"])
    allow_credentials: bool = True
    max_age: int = 86400  # 24 hours
    
    def is_origin_allowed(self, origin: str) -> bool:
        """Check if an origin is allowed."""
        if "*" in self.allowed_origins:
            return True
        return origin in self.allowed_origins


# Rate Limiting
class RateLimitWindow(str, Enum):
    """Rate limit time windows."""
    SECOND = "second"
    MINUTE = "minute"
    HOUR = "hour"
    DAY = "day"


@dataclass
class RateLimitRule:
    """Rate limit rule."""
    name: str
    limit: int
    window: RateLimitWindow
    key_func: Optional[Callable] = None  # Function to extract key from request
    
    def get_window_seconds(self) -> int:
        """Get window duration in seconds."""
        windows = {
            RateLimitWindow.SECOND: 1,
            RateLimitWindow.MINUTE: 60,
            RateLimitWindow.HOUR: 3600,
            RateLimitWindow.DAY: 86400,
        }
        return windows[self.window]


@dataclass
class RateLimitResult:
    """Result of rate limit check."""
    allowed: bool
    limit: int
    remaining: int
    reset_at: datetime
    retry_after: Optional[int] = None


class RateLimiter:
    """
    Token bucket rate limiter.
    
    Provides:
    - Per-user rate limiting
    - Per-IP rate limiting
    - Per-endpoint rate limiting
    - Sliding window algorithm
    """
    
    def __init__(self):
        self._buckets: Dict[str, Dict[str, Any]] = {}
        self.logger = structlog.get_logger()
    
    def check(
        self,
        key: str,
        rule: RateLimitRule,
    ) -> RateLimitResult:
        """Check if request should be allowed."""
        now = datetime.utcnow()
        window_seconds = rule.get_window_seconds()
        
        # Get or create bucket
        bucket_key = f"{rule.name}:{key}"
        
        if bucket_key not in self._buckets:
            self._buckets[bucket_key] = {
                "tokens": rule.limit,
                "last_refill": now,
            }
        
        bucket = self._buckets[bucket_key]
        
        # Refill tokens based on time passed
        time_passed = (now - bucket["last_refill"]).total_seconds()
        tokens_to_add = int(time_passed * rule.limit / window_seconds)
        
        if tokens_to_add > 0:
            bucket["tokens"] = min(rule.limit, bucket["tokens"] + tokens_to_add)
            bucket["last_refill"] = now
        
        # Calculate reset time
        reset_at = now + timedelta(seconds=window_seconds)
        
        # Check if request is allowed
        if bucket["tokens"] > 0:
            bucket["tokens"] -= 1
            return RateLimitResult(
                allowed=True,
                limit=rule.limit,
                remaining=bucket["tokens"],
                reset_at=reset_at,
            )
        
        # Rate limited
        retry_after = int(window_seconds - time_passed) if time_passed < window_seconds else 1
        
        self.logger.warning(
            "rate_limited",
            key=key,
            rule=rule.name,
            retry_after=retry_after
        )
        
        return RateLimitResult(
            allowed=False,
            limit=rule.limit,
            remaining=0,
            reset_at=reset_at,
            retry_after=retry_after,
        )
    
    def get_headers(self, result: RateLimitResult) -> Dict[str, str]:
        """Get rate limit headers."""
        headers = {
            "X-RateLimit-Limit": str(result.limit),
            "X-RateLimit-Remaining": str(result.remaining),
            "X-RateLimit-Reset": str(int(result.reset_at.timestamp())),
        }
        
        if result.retry_after:
            headers["Retry-After"] = str(result.retry_after)
        
        return headers
    
    def reset(self, key: str, rule_name: Optional[str] = None):
        """Reset rate limit for a key."""
        if rule_name:
            bucket_key = f"{rule_name}:{key}"
            if bucket_key in self._buckets:
                del self._buckets[bucket_key]
        else:
            # Reset all rules for key
            to_delete = [k for k in self._buckets if k.endswith(f":{key}")]
            for k in to_delete:
                del self._buckets[k]


# Encryption Utilities
class EncryptionManager:
    """
    Encryption utilities for data at rest.
    
    Uses AES-256-GCM for authenticated encryption.
    """
    
    def __init__(self, key: Optional[bytes] = None):
        self._key = key or self._generate_key()
        self.logger = structlog.get_logger()
    
    @staticmethod
    def _generate_key() -> bytes:
        """Generate a new encryption key."""
        return secrets.token_bytes(32)  # 256 bits
    
    def encrypt(self, plaintext: str) -> str:
        """Encrypt plaintext using AES-256-GCM."""
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        except ImportError:
            # Fallback using base64 encoding (NOT SECURE - just for demo)
            self.logger.warning("cryptography not installed, using base64 encoding (NOT SECURE)")
            return base64.b64encode(plaintext.encode()).decode()
        
        nonce = secrets.token_bytes(12)  # 96 bits
        aesgcm = AESGCM(self._key)
        
        ciphertext = aesgcm.encrypt(nonce, plaintext.encode(), None)
        
        # Combine nonce and ciphertext
        combined = nonce + ciphertext
        return base64.b64encode(combined).decode()
    
    def decrypt(self, ciphertext: str) -> str:
        """Decrypt ciphertext."""
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        except ImportError:
            # Fallback
            self.logger.warning("cryptography not installed, using base64 decoding")
            return base64.b64decode(ciphertext.encode()).decode()
        
        combined = base64.b64decode(ciphertext.encode())
        nonce = combined[:12]
        encrypted = combined[12:]
        
        aesgcm = AESGCM(self._key)
        plaintext = aesgcm.decrypt(nonce, encrypted, None)
        
        return plaintext.decode()
    
    def generate_api_key(self) -> str:
        """Generate a secure API key."""
        return secrets.token_urlsafe(32)
    
    def hash_api_key(self, api_key: str) -> str:
        """Hash API key for storage."""
        return hashlib.sha256(api_key.encode()).hexdigest()


# Session Management
@dataclass
class Session:
    """User session."""
    id: str
    user_id: str
    tenant_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: datetime = field(default_factory=lambda: datetime.utcnow() + timedelta(hours=24))
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    last_activity: datetime = field(default_factory=datetime.utcnow)
    data: Dict[str, Any] = field(default_factory=dict)
    
    def is_expired(self) -> bool:
        """Check if session is expired."""
        return datetime.utcnow() > self.expires_at
    
    def refresh(self, extend_hours: int = 24):
        """Refresh session expiration."""
        self.expires_at = datetime.utcnow() + timedelta(hours=extend_hours)
        self.last_activity = datetime.utcnow()


class SessionManager:
    """Session manager for user sessions."""
    
    def __init__(
        self,
        session_duration_hours: int = 24,
        max_sessions_per_user: int = 5,
    ):
        self._sessions: Dict[str, Session] = {}
        self._user_sessions: Dict[str, List[str]] = {}
        self.session_duration_hours = session_duration_hours
        self.max_sessions_per_user = max_sessions_per_user
        self.logger = structlog.get_logger()
    
    def create_session(
        self,
        user_id: str,
        tenant_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Session:
        """Create a new session."""
        session_id = secrets.token_urlsafe(32)
        
        session = Session(
            id=session_id,
            user_id=user_id,
            tenant_id=tenant_id,
            expires_at=datetime.utcnow() + timedelta(hours=self.session_duration_hours),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        
        # Store session
        self._sessions[session_id] = session
        
        # Track user sessions
        if user_id not in self._user_sessions:
            self._user_sessions[user_id] = []
        
        self._user_sessions[user_id].append(session_id)
        
        # Enforce max sessions
        while len(self._user_sessions[user_id]) > self.max_sessions_per_user:
            oldest_id = self._user_sessions[user_id].pop(0)
            if oldest_id in self._sessions:
                del self._sessions[oldest_id]
        
        self.logger.info(
            "session_created",
            session_id=session_id,
            user_id=user_id
        )
        
        return session
    
    def get_session(self, session_id: str) -> Optional[Session]:
        """Get session by ID."""
        session = self._sessions.get(session_id)
        
        if session and session.is_expired():
            self.destroy_session(session_id)
            return None
        
        return session
    
    def validate_session(self, session_id: str) -> Optional[Session]:
        """Validate and refresh session."""
        session = self.get_session(session_id)
        
        if session:
            session.refresh()
        
        return session
    
    def destroy_session(self, session_id: str) -> bool:
        """Destroy a session."""
        session = self._sessions.get(session_id)
        
        if session:
            # Remove from user sessions
            if session.user_id in self._user_sessions:
                self._user_sessions[session.user_id] = [
                    s for s in self._user_sessions[session.user_id]
                    if s != session_id
                ]
            
            del self._sessions[session_id]
            
            self.logger.info(
                "session_destroyed",
                session_id=session_id,
                user_id=session.user_id
            )
            
            return True
        
        return False
    
    def destroy_user_sessions(self, user_id: str) -> int:
        """Destroy all sessions for a user."""
        session_ids = self._user_sessions.get(user_id, [])
        count = 0
        
        for session_id in list(session_ids):
            if self.destroy_session(session_id):
                count += 1
        
        return count
    
    def get_user_sessions(self, user_id: str) -> List[Session]:
        """Get all active sessions for a user."""
        session_ids = self._user_sessions.get(user_id, [])
        sessions = []
        
        for session_id in session_ids:
            session = self.get_session(session_id)
            if session:
                sessions.append(session)
        
        return sessions
    
    def cleanup_expired(self) -> int:
        """Clean up expired sessions."""
        now = datetime.utcnow()
        expired = [
            sid for sid, s in self._sessions.items()
            if s.expires_at < now
        ]
        
        for session_id in expired:
            self.destroy_session(session_id)
        
        return len(expired)


# Global instances
_security_headers: Optional[SecurityHeaders] = None
_cors_config: Optional[CORSConfig] = None
_rate_limiter: Optional[RateLimiter] = None
_encryption_manager: Optional[EncryptionManager] = None
_session_manager: Optional[SessionManager] = None


def get_security_headers() -> SecurityHeaders:
    """Get security headers configuration."""
    global _security_headers
    if _security_headers is None:
        _security_headers = SecurityHeaders()
    return _security_headers


def get_cors_config() -> CORSConfig:
    """Get CORS configuration."""
    global _cors_config
    if _cors_config is None:
        _cors_config = CORSConfig()
    return _cors_config


def get_rate_limiter() -> RateLimiter:
    """Get rate limiter instance."""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter


def get_encryption_manager() -> EncryptionManager:
    """Get encryption manager instance."""
    global _encryption_manager
    if _encryption_manager is None:
        key = os.getenv("ENCRYPTION_KEY")
        _encryption_manager = EncryptionManager(
            key=base64.b64decode(key) if key else None
        )
    return _encryption_manager


def get_session_manager() -> SessionManager:
    """Get session manager instance."""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager


# Default rate limit rules
DEFAULT_RATE_LIMITS = {
    "api_general": RateLimitRule("api_general", 1000, RateLimitWindow.HOUR),
    "api_auth": RateLimitRule("api_auth", 10, RateLimitWindow.MINUTE),
    "api_upload": RateLimitRule("api_upload", 100, RateLimitWindow.HOUR),
    "api_export": RateLimitRule("api_export", 20, RateLimitWindow.HOUR),
}


# FastAPI middleware for security headers
class SecurityHeadersMiddleware:
    """FastAPI middleware to add security headers."""
    
    def __init__(self, app):
        self.app = app
        self.headers = get_security_headers()
    
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                
                for name, value in self.headers.get_headers().items():
                    headers.append((name.lower().encode(), value.encode()))
                
                message["headers"] = headers
            
            await send(message)
        
        await self.app(scope, receive, send_wrapper)
