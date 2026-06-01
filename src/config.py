from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "finops-agentic-chatbot-platform"
    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    database_url: str = "postgresql://finops:finops@localhost:5432/finops"

    llm_provider: str = "mock"
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    rag_top_k: int = 4
    chroma_persist_dir: str = "./chroma_data"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    rate_limit_per_minute: int = 60
    max_message_length: int = 4000

    enable_evaluation: bool = True
    public_api_url: str = "http://localhost:8000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
