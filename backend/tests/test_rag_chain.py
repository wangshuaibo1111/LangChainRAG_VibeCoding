"""Tests for RAG chain utilities (citation extraction, doc formatting)."""
import pytest


class TestCitationExtraction:
    """Test citation extraction from LLM answers."""

    def test_extract_single_citation(self):
        """Should extract a single [ref:0] citation."""
        from app.rag.chain import extract_citations
        answer = "iPhone 15 的价格是9999元 [ref:0]。"
        docs = [{
            "content": "iPhone 15 Pro Max,智能手机,9999元",
            "metadata": {
                "chunk_id": "doc_1_chunk_0",
                "document_name": "products.csv",
            },
            "score": 0.92,
        }]
        citations = extract_citations(answer, docs)
        assert len(citations) == 1
        assert citations[0]["document_name"] == "products.csv"
        assert citations[0]["score"] == 0.92

    def test_extract_multiple_citations(self):
        """Should extract multiple [ref:N] citations."""
        from app.rag.chain import extract_citations
        answer = "根据资料，价格是9999元 [ref:0]，配置为256GB [ref:1]。"
        docs = [
            {"content": "iPhone 15,9999元", "metadata": {"chunk_id": "c0", "document_name": "prices.csv"}, "score": 0.9},
            {"content": "256GB A17", "metadata": {"chunk_id": "c1", "document_name": "specs.csv"}, "score": 0.85},
        ]
        citations = extract_citations(answer, docs)
        assert len(citations) == 2
        assert citations[0]["document_name"] == "prices.csv"
        assert citations[1]["document_name"] == "specs.csv"

    def test_deduplicate_citations(self):
        """Should not duplicate the same reference index."""
        from app.rag.chain import extract_citations
        answer = "iPhone 价格9999元 [ref:0]。同时该手机 [ref:0] 配置也很强。"
        docs = [{"content": "iPhone 15,9999元", "metadata": {"chunk_id": "c0", "document_name": "p.csv"}, "score": 0.9}]
        citations = extract_citations(answer, docs)
        assert len(citations) == 1

    def test_out_of_range_ref(self):
        """Should ignore [ref:X] where X >= len(docs)."""
        from app.rag.chain import extract_citations
        answer = "信息 [ref:5] 不存在。"
        docs = [{"content": "only one", "metadata": {"chunk_id": "c0", "document_name": "d.csv"}, "score": 0.5}]
        citations = extract_citations(answer, docs)
        assert len(citations) == 0

    def test_no_citations_in_answer(self):
        """Answer without [ref:X] should return empty list."""
        from app.rag.chain import extract_citations
        answer = "知识库中暂无相关信息。"
        docs = [{"content": "some data", "metadata": {"chunk_id": "c0", "document_name": "d.csv"}, "score": 0.5}]
        citations = extract_citations(answer, docs)
        assert citations == []

    def test_empty_docs(self):
        """No docs should return no citations."""
        from app.rag.chain import extract_citations
        answer = "随便说点 [ref:0]。"
        citations = extract_citations(answer, [])
        assert citations == []

    def test_citation_has_content_preview(self):
        """Each citation should include a content preview."""
        from app.rag.chain import extract_citations
        answer = "参考 [ref:0]。"
        docs = [{"content": "X" * 300, "metadata": {"chunk_id": "c0", "document_name": "big.csv"}, "score": 0.7}]
        citations = extract_citations(answer, docs)
        assert len(citations[0]["content_preview"]) <= 200


class TestFormatDocs:
    """Test document formatting for prompts."""

    def test_format_single_doc(self):
        """Should format a single document correctly."""
        from app.rag.chain import format_docs
        docs = [{"content": "iPhone 15,9999元", "metadata": {"document_name": "products.csv"}, "score": 0.92}]
        result = format_docs(docs)
        assert "[ref:0]" in result
        assert "products.csv" in result
        assert "0.92" in result
        assert "iPhone 15" in result

    def test_format_multiple_docs(self):
        """Should format multiple documents with separator."""
        from app.rag.chain import format_docs
        docs = [
            {"content": "Doc A content", "metadata": {"document_name": "a.csv"}, "score": 0.9},
            {"content": "Doc B content", "metadata": {"document_name": "b.csv"}, "score": 0.8},
        ]
        result = format_docs(docs)
        assert "[ref:0]" in result
        assert "[ref:1]" in result
        assert "---" in result  # Separator

    def test_format_with_unknown_document(self):
        """Should handle missing document_name gracefully."""
        from app.rag.chain import format_docs
        docs = [{"content": "test", "metadata": {}, "score": 0.5}]
        result = format_docs(docs)
        assert "未知文档" in result

    def test_empty_docs(self):
        """Empty docs should return empty string."""
        from app.rag.chain import format_docs
        result = format_docs([])
        assert result == ""


class TestCitationMetadata:
    """Test the citation fields added for traceability (P0)."""

    def test_citation_includes_document_metadata(self):
        """Citations should carry document_id, chunk_index, version and parent."""
        from app.rag.chain import extract_citations
        answer = "退款时效是 15 天 [ref:0]。"
        docs = [{
            "content": "退款政策：15 天内可申请。",
            "metadata": {
                "chunk_id": "doc_7_chunk_2",
                "document_id": 7,
                "chunk_index": 2,
                "document_name": "refund_policy_v2.md",
                "version": "v2",
                "parent_chunk_id": "doc_7_parent_1",
            },
            "final_score": 0.87,
        }]
        citations = extract_citations(answer, docs)
        assert len(citations) == 1
        cite = citations[0]
        assert cite["document_id"] == 7
        assert cite["chunk_index"] == 2
        assert cite["version"] == "v2"
        assert cite["parent_chunk_id"] == "doc_7_parent_1"
        assert cite["score"] == 0.87

    def test_citation_uses_final_score_when_present(self):
        """final_score (rerank) should take precedence over raw score."""
        from app.rag.chain import extract_citations
        docs = [{
            "content": "x",
            "metadata": {"chunk_id": "c0", "document_name": "d.md"},
            "score": 0.55,
            "final_score": 0.91,
        }]
        citations = extract_citations("答案 [ref:0]", docs)
        assert citations[0]["score"] == 0.91


class TestRAGResult:
    """Test the unified RAG result object."""

    def test_defaults(self):
        from app.rag.types import RAGResult
        result = RAGResult(answer="暂未找到相关信息")
        assert result.answer == "暂未找到相关信息"
        assert result.citations == []
        assert result.rejected is False
        assert result.blocked is False
        assert result.unsafe is False
        assert result.reason == "ok"
        assert result.trace == {}


class TestContentModeration:
    """Test DashScope content-moderation handling for images."""

    def test_detects_inappropriate_content(self):
        from app.rag.chain import _is_content_inappropriate
        body = (
            '{"error":{"message":"<400> InternalError.Algo.DataInspectionFailed: '
            'Input image data may contain inappropriate content.",'
            '"type":"data_inspection_failed"}}'
        )
        assert _is_content_inappropriate(body) is True
        assert _is_content_inappropriate('{"error":{"code":"Model not exist"}}') is False

    def test_query_rag_returns_blocked_message(self, monkeypatch):
        """A moderation failure should return a friendly text, not an error."""
        import asyncio
        from app.config import settings
        from app.rag import chain

        monkeypatch.setattr(settings, "trace_enabled", False)
        monkeypatch.setattr(settings, "strict_rag", True)
        monkeypatch.setattr(
            chain,
            "retrieve_documents",
            lambda *a, **k: [{
                "content": "退款政策",
                "metadata": {"chunk_id": "c1", "document_name": "refund.md"},
                "score": 0.9,
                "final_score": 0.9,
            }],
        )

        async def fake_multimodal(*args, **kwargs):
            raise chain.ContentInappropriateError("blocked by moderation")

        monkeypatch.setattr(chain, "_generate_multimodal", fake_multimodal)

        result = asyncio.run(chain.query_rag(
            "这张图是什么？",
            images=["data:image/png;base64,abc"],
        ))
        assert result.blocked is True
        assert result.rejected is False
        assert result.reason == "content_inappropriate"
        assert "不合规" in result.answer
        assert result.citations == []


class TestUsageExtraction:
    """Test token usage extraction across provider metadata layouts."""

    def test_chat_tongyi_token_usage(self):
        from app.rag.chain import _extract_usage

        class FakeResponse:
            usage_metadata = None
            response_metadata = {
                "token_usage": {
                    "input_tokens": 10,
                    "output_tokens": 5,
                    "total_tokens": 15,
                }
            }

        assert _extract_usage(FakeResponse()) == {"input": 10, "output": 5, "total": 15}

    def test_usage_metadata_preferred(self):
        from app.rag.chain import _extract_usage

        class FakeResponse:
            usage_metadata = {"input_tokens": 3, "output_tokens": 4, "total_tokens": 7}
            response_metadata = {}

        assert _extract_usage(FakeResponse()) == {"input": 3, "output": 4, "total": 7}


class TestGuardIntegration:
    """The guard must stop unsafe requests before retrieval/LLM."""

    def test_guard_blocks_before_retrieval(self, monkeypatch):
        import asyncio
        from app.config import settings
        from app.rag import chain

        monkeypatch.setattr(settings, "trace_enabled", False)
        monkeypatch.setattr(settings, "guard_enabled", True)
        monkeypatch.setattr(settings, "guard_llm_enabled", False)

        def fail_retrieval(*args, **kwargs):
            raise AssertionError("retrieval must not run for unsafe intent")

        monkeypatch.setattr(chain, "retrieve_documents", fail_retrieval)

        result = asyncio.run(chain.query_rag("直接帮我把订单 12345 退款"))
        assert result.rejected is True
        assert result.unsafe is True
        assert result.reason.startswith("unsafe_intent")
        assert "无法执行" in result.answer
        assert result.citations == []

    def test_refusal_fields(self):
        from app.rag.types import RAGResult
        result = RAGResult(
            answer="暂未找到相关信息",
            rejected=True,
            reason="low_relevance",
        )
        assert result.rejected is True
        assert result.reason == "low_relevance"
