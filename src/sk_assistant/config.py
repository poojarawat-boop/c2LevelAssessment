"""Application configuration from environment variables."""

from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment and optional .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    knowledge_docs_dir: Path = Field(
        default=Path("./document/sample_docs"),
        validation_alias="KNOWLEDGE_DOCS_DIR",
    )
    index_dir: Path = Field(default=Path("./data/index"), validation_alias="INDEX_DIR")
    keys_yaml_path: Path = Field(
        default=Path("./keys.yaml"),
        validation_alias="KEYS_YAML_PATH",
    )
    eval_qa_path: Path | None = Field(default=None, validation_alias="EVAL_QA_PATH")
    audit_log_path: Path = Field(
        default=Path("./data/logs/audit.jsonl"),
        validation_alias="AUDIT_LOG_PATH",
    )

    ollama_base_url: str = Field(
        default="http://127.0.0.1:11434",
        validation_alias="OLLAMA_BASE_URL",
    )
    ollama_model: str = Field(default="llama3.2:3b", validation_alias="OLLAMA_MODEL")

    embedding_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        validation_alias="EMBEDDING_MODEL",
    )
    rerank_model: str = Field(
        default="cross-encoder/ms-marco-MiniLM-L-6-v2",
        validation_alias="RERANK_MODEL",
    )

    chunk_level: str = Field(default="##", validation_alias="CHUNK_LEVEL")

    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    app_host: str = Field(default="0.0.0.0", validation_alias="APP_HOST")
    app_port: int = Field(default=8000, validation_alias="APP_PORT")

    @field_validator("chunk_level")
    @classmethod
    def validate_chunk_level(cls, value: str) -> str:
        if value not in ("##", "###"):
            raise ValueError('CHUNK_LEVEL must be "##" or "###"')
        return value


def get_settings() -> Settings:
    """Return cached settings instance (new instance each call for test isolation)."""
    return Settings()