"""Pydantic settings for the RAG service."""
from __future__ import annotations
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    port: int = 4003
    python_env: str = "development"
    log_level: str = "info"

    jwt_secret: str

    pinecone_api_key: str
    pinecone_index_name: str = "rbsai-index"

    openai_api_key: str
    openai_embedding_model: str = "text-embedding-3-small"
    openai_chat_model: str = "gpt-4o-mini"

    gemini_api_key: str = ""
    gemini_chat_model: str = "gemini-1.5-flash"

    identity_service_url: str = "http://identity:4001"
    rag_top_k: int = 8
    rag_score_threshold: float = 0.3

    enable_debug_timing: bool = False

    model_config = SettingsConfigDict(
        env_file="../../.env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()  # type: ignore[call-arg]
