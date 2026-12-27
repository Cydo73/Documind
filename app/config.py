from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    vector_size: int = 384
    qdrant_path: str = "qdrant_data"
    chunk_size: int = 1200
    chunk_overlap: int = 200
    top_k: int = 5
    min_score: float = 0.55
    max_upload_mb: int = 10
    rerank: bool = True
    rerank_candidates: int = 20
    rerank_model: str = "Xenova/ms-marco-MiniLM-L-6-v2"


settings = Settings()