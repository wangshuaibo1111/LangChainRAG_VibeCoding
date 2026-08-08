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
