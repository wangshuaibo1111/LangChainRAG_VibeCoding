"""Application configuration via pydantic-settings."""
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).parent.parent.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # DashScope
    dashscope_api_key: str = "sk-your-api-key-here"
    llm_model: str = "qwen-plus"
    embedding_model: str = "text-embedding-v4"

    # JWT
    jwt_secret_key: str = "langchain-rag-jwt-secret-key-2026"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # App
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    debug: bool = True

    # Paths
    data_dir: Path = Path(__file__).parent.parent.parent / "data"
    upload_dir: Path = Path(__file__).parent.parent.parent / "data" / "uploads"
    chroma_dir: Path = Path(__file__).parent.parent.parent / "data" / "chroma_db"
    export_dir: Path = Path(__file__).parent.parent.parent / "data" / "exports"

    # Database
    @property
    def database_url(self) -> str:
        db_path = self.data_dir / "app.db"
        return f"sqlite+aiosqlite:///{db_path}"

    @property
    def database_url_sync(self) -> str:
        db_path = self.data_dir / "app.db"
        return f"sqlite:///{db_path}"

    # RAG
    chunk_size: int = 500
    chunk_overlap: int = 50
    retrieval_top_k: int = 10  # 每条检索路的候选数（稠密/BM25 各取 top-N 再融合）
    final_top_k: int = 4
    semantic_cache_threshold: float = 0.95
    similarity_threshold: float = 0.5  # 相关度阈值：低于则不走 RAG，回退通用对话
    rrf_k: int = 60  # RRF 融合常数：score(doc) = Σ 1/(k + rank)

    # Admin
    admin_username: str = "admin"
    admin_password: str = "123456"
    admin_email: str = "admin@example.com"


settings = Settings()
