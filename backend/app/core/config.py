"""
Enterprise Financial Multi-Agent System
Enhanced Configuration Settings for Stage 1
"""
from typing import Optional, List
from pydantic_settings import BaseSettings
from pydantic import Field, computed_field
from functools import lru_cache
from enum import Enum


class Environment(str, Enum):
    """Application environment types."""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class SubscriptionTier(str, Enum):
    """Subscription tiers for multi-tenancy."""
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class Settings(BaseSettings):
    """Application configuration settings."""
    
    # ===========================================
    # Application
    # ===========================================
    app_name: str = Field(default="Stoicism - Financial Multi-Agent Platform")
    app_version: str = Field(default="2.0.0")
    debug: bool = Field(default=True)
    environment: Environment = Field(default=Environment.DEVELOPMENT)
    API_V1_STR: str = Field(default="/api/v1")
    
    # ===========================================
    # Server
    # ===========================================
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    workers: int = Field(default=4)
    
    # ===========================================
    # Security
    # ===========================================
    secret_key: str = Field(default="your-super-secret-key-change-in-production")
    jwt_secret_key: str = Field(default="your-jwt-secret-key-change-in-production")
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=30)
    refresh_token_expire_days: int = Field(default=7)
    
    # Password hashing
    password_min_length: int = Field(default=8)
    bcrypt_rounds: int = Field(default=12)
    
    # ===========================================
    # Database - PostgreSQL (Primary)
    # ===========================================
    # PostgreSQL connection
    postgres_host: str = Field(default="localhost")
    postgres_port: int = Field(default=5432)
    postgres_user: str = Field(default="stoicism")
    postgres_password: str = Field(default="stoicism_password")
    postgres_db: str = Field(default="stoicism_db")
    
    # Connection pool settings
    db_pool_size: int = Field(default=20)
    db_max_overflow: int = Field(default=10)
    db_pool_timeout: int = Field(default=30)
    db_pool_recycle: int = Field(default=1800)
    
    # SQLite fallback for development
    use_sqlite: bool = Field(default=True)  # Set to False when PostgreSQL is ready
    sqlite_path: str = Field(default="./financial_agents.db")
    
    @computed_field
    @property
    def database_url(self) -> str:
        """Build database URL based on configuration."""
        if self.use_sqlite:
            return f"sqlite+aiosqlite:///{self.sqlite_path}"
        return f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
    
    @computed_field
    @property
    def sync_database_url(self) -> str:
        """Sync database URL for Alembic migrations."""
        if self.use_sqlite:
            return f"sqlite:///{self.sqlite_path}"
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
    
    # ===========================================
    # Redis
    # ===========================================
    redis_host: str = Field(default="localhost")
    redis_port: int = Field(default=6379)
    redis_db: int = Field(default=0)
    redis_password: Optional[str] = Field(default=None)
    cache_ttl: int = Field(default=300)
    
    @computed_field
    @property
    def redis_url(self) -> str:
        """Build Redis URL."""
        if self.redis_password:
            return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"
    
    # ===========================================
    # Celery
    # ===========================================
    celery_broker_url: Optional[str] = Field(default=None)
    celery_result_backend: Optional[str] = Field(default=None)
    
    @computed_field
    @property
    def celery_broker(self) -> str:
        """Get Celery broker URL."""
        return self.celery_broker_url or self.redis_url
    
    @computed_field
    @property
    def celery_backend(self) -> str:
        """Get Celery result backend URL."""
        return self.celery_result_backend or self.redis_url
    
    # ===========================================
    # LLM Configuration
    # ===========================================
    llm_provider: str = Field(default="openai")  # openai, anthropic
    openai_api_key: Optional[str] = Field(default=None)
    anthropic_api_key: Optional[str] = Field(default=None)
    llm_model: str = Field(default="gpt-4-turbo-preview")
    llm_temperature: float = Field(default=0.7)
    llm_max_tokens: int = Field(default=4096)
    
    # ===========================================
    # Vector Database (Pinecone)
    # ===========================================
    pinecone_api_key: Optional[str] = Field(default=None)
    pinecone_environment: str = Field(default="us-east-1")
    pinecone_index_name: str = Field(default="stoicism-documents")
    embedding_model: str = Field(default="text-embedding-3-large")
    embedding_dimension: int = Field(default=3072)
    
    # ===========================================
    # Document Processing
    # ===========================================
    max_document_size_mb: int = Field(default=50)
    ocr_enabled: bool = Field(default=True)
    ocr_provider: str = Field(default="tesseract")  # tesseract, aws_textract, azure_di
    supported_document_types: List[str] = Field(
        default=["pdf", "docx", "doc", "xlsx", "xls", "csv", "png", "jpg", "jpeg"]
    )
    
    # ===========================================
    # Financial APIs
    # ===========================================
    alpha_vantage_api_key: Optional[str] = Field(default=None)
    news_api_key: Optional[str] = Field(default=None)
    fmp_api_key: Optional[str] = Field(default=None)
    polygon_api_key: Optional[str] = Field(default=None)
    
    # ===========================================
    # Agent Configuration
    # ===========================================
    agent_timeout_seconds: int = Field(default=300)
    agent_max_retries: int = Field(default=3)
    agent_retry_delay: int = Field(default=5)
    max_concurrent_agents: int = Field(default=10)
    
    # Human review queue
    review_queue_enabled: bool = Field(default=True)
    auto_approve_threshold: float = Field(default=0.95)  # Confidence threshold
    
    # ===========================================
    # Rate Limiting
    # ===========================================
    rate_limit_enabled: bool = Field(default=True)
    rate_limit_per_minute: int = Field(default=60)
    rate_limit_per_hour: int = Field(default=1000)
    
    # ===========================================
    # Logging
    # ===========================================
    log_level: str = Field(default="INFO")
    log_format: str = Field(default="json")  # json, text
    log_file: Optional[str] = Field(default=None)
    
    # ===========================================
    # CORS
    # ===========================================
    cors_origins: List[str] = Field(
        default=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:3001",
            "http://127.0.0.1:3001",
        ]
    )
    cors_allow_credentials: bool = Field(default=True)
    cors_allow_methods: List[str] = Field(default=["*"])
    cors_allow_headers: List[str] = Field(default=["*"])
    frontend_url: str = Field(default="http://localhost:3000")
    
    # ===========================================
    # Multi-Tenancy
    # ===========================================
    multi_tenant_enabled: bool = Field(default=True)
    default_tenant_id: int = Field(default=1)
    
    # ===========================================
    # Storage
    # ===========================================
    storage_provider: str = Field(default="local")  # local, s3, azure, gcs
    storage_bucket: Optional[str] = Field(default=None)
    local_storage_path: str = Field(default="./storage")
    
    # AWS S3
    aws_access_key_id: Optional[str] = Field(default=None)
    aws_secret_access_key: Optional[str] = Field(default=None)
    aws_region: str = Field(default="us-east-1")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
