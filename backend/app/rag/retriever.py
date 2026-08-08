"""Hybrid retriever combining dense (ChromaDB) and sparse (BM25) search."""
from langchain_community.retrievers import BM25Retriever
from app.rag.vector_store import search_similar, get_all_texts


def build_bm25_retriever() -> BM25Retriever | None:
    """Create BM25 retriever from all texts in vector store."""
    texts = get_all_texts()
    if not texts:
        return None
    retriever = BM25Retriever.from_texts(texts)
    retriever.k = 10
    return retriever


def retrieve_documents(query: str, top_k: int = 8) -> list[dict]:
    """Retrieve relevant documents using dense search with BM25 boost.

    Returns list of {"content": str, "metadata": dict, "score": float}
    """
    # Dense search — returns [(content, metadata, score), ...]
    dense_results = search_similar(query, top_k=top_k)

    # Convert to dict format
    results = []
    for content, metadata, score in dense_results:
        results.append({
            "content": content,
            "metadata": metadata,
            "score": score,
        })

    # Sparse search (BM25) — optional boost
    bm25 = build_bm25_retriever()
    if bm25 and results:
        bm25_docs = bm25.invoke(query)
        bm25_texts = {doc.page_content for doc in bm25_docs[:5]}

        # Give a slight boost to results that also appear in BM25 top-5
        for r in results:
            if r["content"] in bm25_texts:
                r["score"] = min(1.0, r["score"] + 0.05)

    return results
