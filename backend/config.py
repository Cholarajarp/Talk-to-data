"""
Configuration management for Talk to Data application.
Loads environment variables and provides typed settings.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    # LLM Configuration
    openai_api_key: str = ""
    openai_model: str = "gpt-4"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-3-sonnet-20240229"
    gemini_api_key: str = ""
    # Gemini models (Dec 2024) - NOTE: Must use 'models/' prefix for API v1beta
    # - models/gemini-flash-latest: Latest stable flash (recommended)
    # - models/gemini-2.5-flash: Newest generation
    # - models/gemini-2.0-flash: Previous generation
    # - models/gemini-pro-latest: Latest pro model
    gemini_model: str = "models/gemini-flash-latest"  # Correct model name with models/ prefix
    llm_provider: Literal["openai", "anthropic", "gemini"] = "gemini"

    # Database Configuration
    database_type: Literal["sqlite", "postgresql"] = "sqlite"
    database_url: str = "sqlite:///./database/analytics.db"

    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    reload: bool = True

    # Security & Performance
    max_query_rows: int = 1000
    query_timeout_seconds: int = 30
    enable_query_cache: bool = True

    # Logging
    log_level: str = "INFO"
    enable_file_logging: bool = True

    # Authentication & Security
    api_key: str = ""
    enable_auth: bool = False
    rate_limit_per_minute: int = 60
    session_secret_key: str = "change-this-secret-key"
    allowed_origins: str = "http://localhost:8000,http://127.0.0.1:8000"

    # Cache & Sessions
    cache_ttl_seconds: int = 3600

    # Agent Configuration (NEW)
    enable_agents: bool = True
    agent_max_iterations: int = 10
    agent_verbose: bool = False

    # RAG Configuration (NEW)
    vector_store_type: Literal["faiss", "chroma"] = "faiss"
    embedding_model: str = "all-MiniLM-L6-v2"
    rag_top_k: int = 5
    vector_store_path: str = "./data/vector_store"

    # Memory Configuration (NEW)
    memory_persist_path: str = "./data/memory"
    max_conversation_history: int = 50


# Global settings instance
settings = Settings()

