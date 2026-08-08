"""Embeddings factory using DashScope (Tongyi embeddings)."""
from langchain_community.embeddings import DashScopeEmbeddings
from app.config import settings

# Singleton embedding instance
_embeddings: DashScopeEmbeddings | None = None


def get_embeddings() -> DashScopeEmbeddings:
    """Get or create the DashScope embeddings instance."""
    global _embeddings
    if _embeddings is None:
        _embeddings = DashScopeEmbeddings(
            model=settings.embedding_model,
            dashscope_api_key=settings.dashscope_api_key,
        )
    return _embeddings


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for a list of texts."""
    emb = get_embeddings()
    return emb.embed_documents(texts)


def embed_query(text: str) -> list[float]:
    """Generate embedding for a single query."""
    emb = get_embeddings()
    return emb.embed_query(text)
