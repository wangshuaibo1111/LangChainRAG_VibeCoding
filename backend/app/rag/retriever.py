"""Hybrid retriever — dense (ChromaDB) + sparse (BM25) with RRF fusion."""
import jieba
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document

from app.config import settings
from app.rag.vector_store import search_similar, get_all_chunks

# RRF 融合常数：排名 r 的贡献为 1/(k+r)，k 越大各排名间差异越小
RRF_K = settings.rrf_k

# BM25 索引缓存（模块级单例；文档增删后由 invalidate_bm25_cache() 失效）
_bm25_retriever: BM25Retriever | None = None


def build_bm25_retriever() -> BM25Retriever | None:
    """用向量库全部 chunk 构建 BM25 稀疏检索器（jieba 中文分词）。

    返回 None 表示知识库为空。
    """
    chunks = get_all_chunks()
    if not chunks:
        return None
    documents = [
        Document(page_content=c["content"], metadata=c["metadata"])
        for c in chunks
    ]
    retriever = BM25Retriever.from_documents(
        documents,
        # 默认分词按空格切，对中文无效（整段当成一个 token）；
        # 改用 jieba 分词，索引和查询用同一个函数
        preprocess_func=lambda text: jieba.lcut(text),
    )
    retriever.k = settings.retrieval_top_k
    return retriever


def get_bm25_retriever() -> BM25Retriever | None:
    """获取 BM25 检索器（模块级缓存，避免每次查询都重建倒排索引）。"""
    global _bm25_retriever
    if _bm25_retriever is None:
        _bm25_retriever = build_bm25_retriever()
    return _bm25_retriever


def invalidate_bm25_cache() -> None:
    """文档新增/删除后调用：使 BM25 索引在下次查询时重建。"""
    global _bm25_retriever
    _bm25_retriever = None


def _max_rrf() -> float:
    """单个文档能拿到的最高 RRF 分数（稠密和 BM25 两路都排第 1）。"""
    return 2.0 / (RRF_K + 1)


def rrf_fusion(
    dense_items: list[tuple[str, dict, float]],
    bm25_docs: list[Document],
) -> dict[str, float]:
    """RRF（Reciprocal Rank Fusion，倒数排名融合）。

    score(doc) = Σ 1/(k + rank_i)，rank 从 1 开始，k=60。
    只依赖排名而非原始分数——稠密相似度是 0~1 的余弦值，BM25 分数
    无上界，直接加权求和会面临量纲不一致问题，RRF 天然规避。

    Returns:
        {content: rrf_score}，按分数从高到低排序（dict 保序）。
    """
    scores: dict[str, float] = {}
    for rank, (content, _meta, _sim) in enumerate(dense_items):
        scores[content] = scores.get(content, 0.0) + 1.0 / (RRF_K + rank + 1)
    for rank, doc in enumerate(bm25_docs):
        content = doc.page_content
        scores[content] = scores.get(content, 0.0) + 1.0 / (RRF_K + rank + 1)
    return dict(sorted(scores.items(), key=lambda kv: -kv[1]))


def retrieve_documents(query: str, top_k: int = 8) -> list[dict]:
    """混合检索：稠密（ChromaDB）+ 稀疏（BM25）+ RRF 融合。

    Returns:
        list of {"content", "metadata", "score", "rrf_score"}
        - score: 0~1 相关度。稠密命中的 chunk 取余弦相似度；纯 BM25
          命中的 chunk 取归一化 RRF 分数（最大 0.5，对应 BM25 第 1 名）
        - rrf_score: 原始 RRF 融合分数，用于最终排序
    """
    # 1. 稠密检索：不过滤阈值，全部候选交给融合阶段
    dense_items = search_similar(
        query,
        top_k=settings.retrieval_top_k,
        apply_threshold=False,
    )

    # 2. 稀疏检索：BM25（缓存索引，jieba 分词）
    bm25 = get_bm25_retriever()
    bm25_docs = bm25.invoke(query) if bm25 else []

    # 3. RRF 融合排序
    fused = rrf_fusion(dense_items, bm25_docs)

    dense_map = {content: (meta, sim) for content, meta, sim in dense_items}
    bm25_map = {doc.page_content: doc for doc in bm25_docs}

    results = []
    for content, rrf_score in fused.items():
        meta, sim = dense_map.get(content, (None, None))
        if meta is None:
            # 纯 BM25 命中的 chunk：metadata 取自 BM25 文档对象
            bm25_doc = bm25_map.get(content)
            meta = bm25_doc.metadata if bm25_doc else {}
            sim = None

        # 相关度：稠密相似度优先；纯关键词命中用归一化 RRF（0~1）
        if sim is None:
            sim = round(min(1.0, rrf_score / _max_rrf()), 4)

        results.append({
            "content": content,
            "metadata": meta,
            "score": sim,
            "rrf_score": round(rrf_score, 6),
        })
        if len(results) >= top_k:
            break
    return results
