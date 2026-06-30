"""Application configuration management.

This module defines application settings loaded from environment variables
and .env files using Pydantic v2 BaseSettings.
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application configuration settings.

    Attributes:
        PROJECT_NAME: Display name for the application.
        ENV: Environment mode (development, staging, production).
        DATABASE_URL: PostgreSQL async connection URL.
        REDIS_URL: Redis connection URL for caching.
        JWT_SECRET: Secret key for JWT token signing.
        JWT_ALGORITHM: Algorithm used for JWT encoding/decoding.
        JWT_EXPIRE_MINUTES: JWT token expiration time in minutes.
        FERNET_KEY: Base64-encoded key for Fernet symmetric encryption.
        GEMINI_API_KEY: Optional API key for external AI model calls.
        GEMINI_MODEL: Model identifier for AI API calls.
    """

    PROJECT_NAME: str = "Email Context & Summarization System"
    ENV: str = "development"

    # DB
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@db:5432/email_summaries"

    # Redis
    REDIS_URL: str = "redis://redis:6379/0"

    # JWT
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24

    # Fernet key
    FERNET_KEY: str

    # Gemini
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.5"  # placeholder

    class Config:
        """Pydantic configuration for settings."""

        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
