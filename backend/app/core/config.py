"""
Application configuration and settings
"""
from typing import List, Optional
from pydantic import validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""

    # Application
    APP_NAME: str = "AutoList AI"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # API
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    BACKEND_CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    @validator("BACKEND_CORS_ORIGINS", pre=True)
    def assemble_cors_origins(cls, v: str) -> List[str]:
        if isinstance(v, str):
            return [i.strip() for i in v.split(",")]
        return v

    # Database
    POSTGRES_SERVER: str = "db"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "autolist_ai"
    POSTGRES_USER: str = "autolist_user"
    POSTGRES_PASSWORD: str = "changeme_db_password_in_production"

    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    # Redis
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None

    @property
    def REDIS_URL(self) -> str:
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # MinIO / S3
    MINIO_ROOT_USER: str = "minioadmin"
    MINIO_ROOT_PASSWORD: str = "changeme_minio_password"
    MINIO_ENDPOINT: str = "minio:9000"
    MINIO_BUCKET: str = "autolist-ai"
    MINIO_USE_SSL: bool = False
    MINIO_REGION: str = "us-east-1"

    # AWS S3 (for production)
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_S3_BUCKET: Optional[str] = None
    AWS_REGION: str = "us-east-1"

    @property
    def S3_ENDPOINT(self) -> Optional[str]:
        if self.ENVIRONMENT == "development":
            return f"http://{self.MINIO_ENDPOINT}"
        return None

    @property
    def S3_ACCESS_KEY(self) -> str:
        return self.AWS_ACCESS_KEY_ID or self.MINIO_ROOT_USER

    @property
    def S3_SECRET_KEY(self) -> str:
        return self.AWS_SECRET_ACCESS_KEY or self.MINIO_ROOT_PASSWORD

    @property
    def S3_BUCKET(self) -> str:
        return self.AWS_S3_BUCKET or self.MINIO_BUCKET

    # JWT
    JWT_SECRET: str = "changeme_jwt_secret_minimum_32_characters_long_random_string"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Shopify
    SHOPIFY_CLIENT_ID: Optional[str] = None
    SHOPIFY_CLIENT_SECRET: Optional[str] = None
    SHOPIFY_REDIRECT_URI: str = "http://localhost:8000/api/v1/shops/callback"
    SHOPIFY_SCOPES: str = "read_products,read_inventory"

    # LLM
    LLM_PROVIDER: str = "local"  # local|openai|anthropic
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    LLM_MODEL: str = "gpt-4"
    LLM_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 2000
    LLM_TIMEOUT: int = 30

    # Celery
    CELERY_BROKER_URL: Optional[str] = None
    CELERY_RESULT_BACKEND: Optional[str] = None
    CELERY_TASK_ALWAYS_EAGER: bool = False
    CELERY_WORKER_CONCURRENCY: int = 4

    @property
    def CELERY_BROKER(self) -> str:
        return self.CELERY_BROKER_URL or self.REDIS_URL

    @property
    def CELERY_BACKEND(self) -> str:
        return self.CELERY_RESULT_BACKEND or self.REDIS_URL

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_BURST: int = 100

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    # Feature Flags
    ENABLE_CXO_AGENT: bool = True
    ENABLE_BULK_OPERATIONS: bool = True
    ENABLE_WEBSOCKETS: bool = True
    ENABLE_METRICS: bool = True
    ENABLE_TRACING: bool = False

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
