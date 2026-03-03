"""Pydantic settings for the ingestion service."""
from __future__ import annotations

import json
from typing import Dict, List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Server
    port: int = 4002
    python_env: str = "development"
    log_level: str = "info"

    # JWT (for verifying incoming requests from gateway headers)
    jwt_secret: str

    # Google Drive
    google_service_account_key_path: str = "/app/credentials/service_account.json"
    google_service_account_json_b64: str = ""
    drive_poll_interval_seconds: int = 30

    # Folder → role map: {"folderId": ["AGENT", "MANAGER"]}
    drive_folder_role_map: str = "{}"

    # Pinecone
    pinecone_api_key: str
    pinecone_index_name: str = "rbsai-index"
    pinecone_environment: str = "us-east-1-aws"

    # OpenAI (for embeddings)
    openai_api_key: str
    openai_embedding_model: str = "text-embedding-3-small"

    @property
    def folder_role_map(self) -> Dict[str, List[str]]:
        try:
            return json.loads(self.drive_folder_role_map)
        except Exception:
            return {}

    model_config = SettingsConfigDict(
        env_file="../../.env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()  # type: ignore[call-arg]
