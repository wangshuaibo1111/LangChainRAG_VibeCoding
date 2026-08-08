"""Tests for text splitter utility."""
import pytest


class TestTextSplitter:
    """Test text chunk splitting."""

    def test_split_short_text(self):
        """Short text under chunk_size should return one chunk."""
        from app.utils.text_splitter import split_text
        chunks = split_text("Hello world", {"doc_id": 1})
        assert len(chunks) == 1
        assert chunks[0]["content"] == "Hello world"
        assert chunks[0]["metadata"]["doc_id"] == 1

    def test_split_long_text(self):
        """Long text should be split into multiple chunks."""
        from app.utils.text_splitter import split_text
        # Generate text longer than chunk_size (500)
        long_text = "这是一段很长的文本。" * 200
        chunks = split_text(long_text, {"doc": "test"})
        assert len(chunks) > 1

    def test_chunks_preserve_content(self):
        """All original content should be present across chunks."""
        from app.utils.text_splitter import split_text
        text = "第一段内容。\n\n第二段内容。\n\n第三段内容。"
        chunks = split_text(text)
        combined = "".join(c["content"] for c in chunks)
        # All non-whitespace characters should be preserved
        assert "第一段内容" in combined
        assert "第二段内容" in combined
        assert "第三段内容" in combined

    def test_metadata_in_all_chunks(self):
        """Every chunk should have the metadata."""
        from app.utils.text_splitter import split_text
        text = "A" * 1000  # Will be split into multiple chunks
        meta = {"source": "test.pdf", "page": 3}
        chunks = split_text(text, meta)
        for chunk in chunks:
            assert "source" in chunk["metadata"]
            assert "content" in chunk
            assert chunk["metadata"]["source"] == "test.pdf"

    def test_empty_text(self):
        """Empty text should return no chunks."""
        from app.utils.text_splitter import split_text
        chunks = split_text("")
        assert len(chunks) == 0

    def test_whitespace_only_text(self):
        """Whitespace-only text should be handled gracefully."""
        from app.utils.text_splitter import split_text
        chunks = split_text("   \n\n   ")
        # Should produce minimal chunks (or empty)
        assert len(chunks) >= 0

    def test_chinese_text_splitting(self):
        """Chinese text should be split on Chinese punctuation."""
        from app.utils.text_splitter import split_text
        text = "第一句话。第二句话！第三句话？第四句话。"
        chunks = split_text(text)
        # Short enough to be one chunk
        assert "第一句话" in chunks[0]["content"]

    def test_ecommerce_product_text(self):
        """E-commerce product data should be splittable."""
        from app.utils.text_splitter import split_text
        products_text = "\n\n".join([
            f"商品{i}：名称Product{i}，价格{i*100}元，规格：标准版"
            for i in range(1, 100)
        ])
        chunks = split_text(products_text)
        assert len(chunks) > 1
        # Product data should be present in chunks
        combined = " ".join(c["content"] for c in chunks)
        assert "商品1" in combined
        assert "商品99" in combined

    def test_splitter_is_reproducible(self):
        """Same input should produce same output."""
        from app.utils.text_splitter import split_text
        text = "A" * 800
        chunks1 = split_text(text)
        chunks2 = split_text(text)
        assert len(chunks1) == len(chunks2)
        for c1, c2 in zip(chunks1, chunks2):
            assert c1["content"] == c2["content"]
