"""RAG Chain — text + multimodal (image) support."""
import os
import re
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.messages import HumanMessage, SystemMessage

from app.config import settings
from app.rag.retriever import retrieve_documents


# ── Prompt Templates ─────────────────────────────────

RAG_SYSTEM_PROMPT = """你是一个专业的电商商品知识库问答助手。请按以下规则回答：

1. 优先基于提供的【知识库参考内容】回答商品相关问题
2. 如果知识库中有相关信息，回答时在文中使用 [ref:X] 标注所引用的知识库片段（X 是引用编号）
3. 如果知识库中没有相关信息，直接用自己的知识回答，不要提及"知识库中没有"
4. 回答结构要清晰、条理分明，方便用户阅读
5. 对于非商品类问题（如询问你的能力、技术原理、自我介绍等），直接用自己的知识回答
6. 如果用户提供了图片，请仔细查看图片内容并结合问题进行回答"""

RAG_USER_PROMPT = """## 知识库参考内容
{context}

## 历史对话
{history}

## 用户问题
{question}

请基于以上知识库内容回答问题，并在回答中使用 [ref:编号] 标注引用来源。"""

GENERAL_SYSTEM_PROMPT = """你是一个电商客服助手，也是一个通用多模态AI助手。你可以：

1. 回答关于电商、商品、购物相关的问题
2. 查看和理解用户上传的图片（商品图、截图等）
3. 回答用户关于你自身的问题（如你是什么模型、你的能力等）
4. 进行日常对话

请友好、简洁、准确地回答用户的问题。"""

GENERAL_USER_PROMPT = """## 历史对话
{history}

## 用户问题
{question}

请直接回答用户的问题。"""


# ── Helpers ──────────────────────────────────────────

def format_docs(docs: list[dict]) -> str:
    parts = []
    for i, doc in enumerate(docs):
        meta = doc.get("metadata", {})
        doc_name = meta.get("document_name", "未知文档")
        score = doc.get("score", 0) or 0
        content = doc.get("content", "")
        parts.append(f"[ref:{i}] [source: {doc_name} | relevance: {score:.2f}]\n{content}")
    return "\n\n---\n\n".join(parts)


def extract_citations(answer: str, retrieved_docs: list[dict]) -> list[dict]:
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
                "document_name": meta.get("document_name", "?"),
                "content_preview": doc.get("content", "")[:200],
                "score": round(doc.get("score", 0), 4),
            })
    return citations


def _get_llm(multimodal: bool = False):
    """Create ChatTongyi LLM instance.

    Args:
        multimodal: If True, use vision model (qwen-vl-plus).
                    If False, use text model (qwen-plus).
    """
    from langchain_community.chat_models.tongyi import ChatTongyi
    model = settings.llm_model if multimodal else "qwen-plus"
    return ChatTongyi(
        model=model,
        temperature=0.3,
        dashscope_api_key=settings.dashscope_api_key,
    )


async def _generate_multimodal(
    system_prompt: str,
    user_text: str,
    images: list[str],
) -> str:
    """Generate answer with images using DashScope multimodal API directly."""
    import dashscope
    from http import HTTPStatus

    # Build multimodal content blocks
    contents = [{"text": user_text}]
    for img in images:
        if img.startswith("data:") or img.startswith("http"):
            contents.append({"image": img})
        else:
            contents.append({"image": f"data:image/jpeg;base64,{img}"})

    messages = [
        {"role": "system", "content": [{"text": system_prompt}]},
        {"role": "user", "content": contents},
    ]

    response = dashscope.Generation.call(
        model=settings.llm_model,
        messages=messages,
        api_key=settings.dashscope_api_key,
        result_format="message",
    )

    if response.status_code == HTTPStatus.OK:
        return response.output.choices[0].message.content
    else:
        raise RuntimeError(f"DashScope error: {response.code} {response.message}")


# ── Main Query ───────────────────────────────────────

async def query_rag(
    question: str,
    history_text: str = "",
    images: list[str] | None = None,
) -> tuple[str, list[dict]]:
    """Run RAG pipeline. Supports text + optional images."""

    # -- Mock mode --
    if os.environ.get("MOCK_LLM", "").lower() in ("true", "1", "yes"):
        answer = (
            f"According to the knowledge base, regarding '{question[:30]}', "
            f"the product info is documented [ref:0]. "
            + ("Image content analyzed. " if images else "")
            + "Please refer to the product page for latest details."
        )
        return answer, [{
            "chunk_id": "doc_1_chunk_0",
            "document_name": "products.csv",
            "content_preview": "Product data (mock mode)...",
            "score": 0.85,
        }]

    # 1. Retrieve
    docs = retrieve_documents(question)

    # 2. Choose prompt
    # 融合结果里任一 chunk 相关度达标即走 RAG（docs 已按 RRF 排序，
    # 取最高分而非仅看第一名，纯关键词命中的 chunk 分数来自归一化 RRF）
    best_score = max((d.get("score") or 0.0 for d in docs), default=0.0)
    has_relevant_docs = best_score >= settings.similarity_threshold
    if has_relevant_docs:
        system_prompt = RAG_SYSTEM_PROMPT
        user_text = RAG_USER_PROMPT.format(
            context=format_docs(docs),
            question=question,
            history=history_text or "(no history)",
        )
    else:
        system_prompt = GENERAL_SYSTEM_PROMPT
        user_text = GENERAL_USER_PROMPT.format(
            question=question,
            history=history_text or "(no history)",
        )

    # 3. Generate
    if images:
        # Multimodal: use DashScope SDK directly
        answer = await _generate_multimodal(system_prompt, user_text, images)
        citations = extract_citations(answer, docs) if has_relevant_docs else []
    else:
        # Text-only: use text model (qwen-plus) via ChatPromptTemplate
        llm = _get_llm(multimodal=False)
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("user", user_text),
        ])
        chain = prompt | llm | StrOutputParser()
        answer = await chain.ainvoke({
            "context": format_docs(docs) if has_relevant_docs else "(empty)",
            "question": question,
            "history": history_text or "(no history)",
        })
        citations = extract_citations(answer, docs) if has_relevant_docs else []

    # 4. Post-process
    answer = re.sub(r"\[ref:\d+\]", "", answer).strip()
    answer = re.sub(r" {2,}", " ", answer)

    return answer, citations
