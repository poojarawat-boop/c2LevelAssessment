"""Application wiring."""

from functools import lru_cache

from sk_assistant.agent import KnowledgeAgent
from sk_assistant.audit import AuditLogger
from sk_assistant.config import Settings, get_settings
from sk_assistant.index_store import ChunkIndex
from sk_assistant.keys import KeyRegistry
from sk_assistant.llm import OllamaClient
from sk_assistant.retrieval import RetrievalService


@lru_cache(maxsize=1)
def get_key_registry() -> KeyRegistry:
    settings = get_settings()
    return KeyRegistry.load(settings.keys_yaml_path)


def get_audit_logger() -> AuditLogger:
    settings = get_settings()
    return AuditLogger(settings.audit_log_path)


@lru_cache(maxsize=1)
def get_retrieval_service() -> RetrievalService:
    settings = get_settings()
    index = ChunkIndex(settings.index_dir)
    return RetrievalService(
        index=index,
        embedding_model=settings.embedding_model,
        rerank_model=settings.rerank_model,
    )


@lru_cache(maxsize=1)
def get_agent() -> KnowledgeAgent:
    settings = get_settings()
    llm = OllamaClient(settings.ollama_base_url, settings.ollama_model)
    return KnowledgeAgent(get_retrieval_service(), llm)


def clear_caches() -> None:
    get_key_registry.cache_clear()
    get_retrieval_service.cache_clear()
    get_agent.cache_clear()