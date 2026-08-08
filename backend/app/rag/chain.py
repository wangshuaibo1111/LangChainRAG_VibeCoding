"""RAG Chain using LCEL — query + retrieval + generation."""
import json
import re
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_community.chat_models.tongyi import ChatTongyi

from app.config import settings
from app.rag.retriever import retrieve_documents


# ── Prompt Template ────────────────────────────────────────────────

RAG_SYSTEM_PROMPT = """你是一个专业的电商商品知识库问答助手。请按以下规则回答：

1. 优先基于提供的【知识库参考内容】回答商品相关问题
2. 如果知识库中有相关信息，回答时在文中使用 [ref:X] 标注所引用的知识库片段（X 是引用编号）
3. 如果知识库中没有相关信息，直接用自己的知识回答，不要提及"知识库中没有"
4. 回答结构要清晰、条理分明，方便用户阅读
5. 对于非商品类问题（如询问你的能力、技术原理、自我介绍等），直接用自己的知识回答"""

RAG_USER_PROMPT = """## 知识库参考内容
{context}

## 历史对话
{history}

## 用户问题
{question}

请基于以上知识库内容回答问题，并在回答中使用 [ref:编号] 标注引用来源。"""

# Fallback prompt when no KB documents are retrieved
GENERAL_SYSTEM_PROMPT = """你是一个电商客服助手，同时也是一个通用AI助手。你可以：

1. 回答关于电商、商品、购物相关的问题
2. 回答用户关于你自身的问题（如你是什么模型、你的能力等）
3. 进行日常对话

请友好、简洁地回答用户的问题。"""

GENERAL_USER_PROMPT = """## 历史对话
{history}

## 用户问题
{question}

请直接回答用户的问题。"""


def format_docs(docs: list[dict]) -> str:
    """Format retrieved documents for the prompt context."""
    parts = []
    for i, doc in enumerate(docs):
        meta = doc.get("metadata", {})
        doc_name = meta.get("document_name", "未知文档")
        score = doc.get("score", 0)
        content = doc.get("content", "")
        parts.append(
            f"[ref:{i}] 【来源: {doc_name} | 相关度: {score:.2f}】\n{content}"
        )
    return "\n\n---\n\n".join(parts)


def extract_citations(answer: str, retrieved_docs: list[dict]) -> list[dict]:
    """Extract citation metadata from the answer.

    Searches for [ref:X] patterns and maps them back to retrieved documents.
    """
    used_indices: set[int] = set()
    matches = re.findall(r"\[ref:(\d+)\]", answer)
    citations = []
    for m in matches:
        idx = int(m)
        if idx in used_indices:
            continue
        used_indices.add(idx)
        if 0 <= idx < len(retrieved_docs):
            doc = retrieved_docs[idx]
            meta = doc.get("metadata", {})
            citations.append({
                "chunk_id": meta.get("chunk_id", f"ref_{idx}"),
                "document_name": meta.get("document_name", "未知"),
                "content_preview": doc.get("content", "")[:200],
                "score": round(doc.get("score", 0), 4),
            })
    return citations


# ── RAG Query ──────────────────────────────────────────────────────

async def query_rag(
    question: str,
    history_text: str = "",
) -> tuple[str, list[dict]]:
    """Run full RAG pipeline and return (answer, citations).

    When knowledge base documents are found, uses RAG prompt with citations.
    When no documents are retrieved, falls back to general chat mode.
    When MOCK_LLM=true env var is set, returns fake responses instantly (for stress testing).

    Args:
        question: User's question
        history_text: Formatted conversation history

    Returns:
        (answer_text, list_of_citations)
    """
    import os
    if os.environ.get("MOCK_LLM", "").lower() in ("true", "1", "yes"):
        answer = (
            f"根据知识库信息，关于「{question[:30]}」的问题，"
            f"相关商品信息如下：该商品在我们的知识库中有详细记录 [ref:0]。"
            f"价格和规格参数与知识库中记录一致，建议参考具体商品页面获取最新信息。"
        )
        citations = [{
            "chunk_id": "doc_1_chunk_0",
            "document_name": "products.csv",
            "content_preview": "商品数据（mock mode）...",
            "score": 0.85,
        }]
        return answer, citations

    # 1. Retrieve relevant documents
    docs = retrieve_documents(question)

    # 2. LLM
    llm = ChatTongyi(
        model=settings.llm_model,
        temperature=0.3,
        dashscope_api_key=settings.dashscope_api_key,
    )

    # 3. Only use RAG mode if top doc has decent relevance (score >= 0.5)
    has_relevant_docs = docs and docs[0]["score"] >= 0.5
    if has_relevant_docs:
        # RAG mode — knowledge base found relevant docs
        prompt = ChatPromptTemplate.from_messages([
            ("system", RAG_SYSTEM_PROMPT),
            ("user", RAG_USER_PROMPT),
        ])
        chain = prompt | llm | StrOutputParser()
        answer = await chain.ainvoke({
            "context": format_docs(docs),
            "question": question,
            "history": history_text or "（无历史对话）",
        })
        citations = extract_citations(answer, docs)
    else:
        # General fallback — no KB docs, let LLM answer freely
        prompt = ChatPromptTemplate.from_messages([
            ("system", GENERAL_SYSTEM_PROMPT),
            ("user", GENERAL_USER_PROMPT),
        ])
        chain = prompt | llm | StrOutputParser()
        answer = await chain.ainvoke({
            "question": question,
            "history": history_text or "（无历史对话）",
        })
        citations = []

    # Strip [ref:X] markers from user-facing text (citations already extracted)
    answer = re.sub(r"\[ref:\d+\]", "", answer).strip()
    answer = re.sub(r" {2,}", " ", answer)

    return answer, citations
