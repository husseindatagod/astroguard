from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # LLM
    groq_api_key: str
    groq_model: str = "llama-3.3-70b-versatile"

    # Database
    database_url: str
    database_url_sync: str

    # Redis
    redis_url: str = "redis://localhost:6379"

    # App
    app_env: str = "development"
    secret_key: str = "changeme"
    cors_origins: str = "http://localhost:3000"

    # External APIs
    noaa_base_url: str = "https://services.swpc.noaa.gov"
    nasa_donki_url: str = "https://api.nasa.gov/DONKI"
    nasa_api_key: str = "DEMO_KEY"

    # Embeddings
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dimension: int = 384

    # RAG
    rag_top_k: int = 8
    rag_hybrid_alpha: float = 0.6

    # Scheduler
    ingest_interval_minutes: int = 15

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
