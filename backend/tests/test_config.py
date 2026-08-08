"""Tests for application configuration."""
import pytest


class TestSettings:
    """Test application settings / config."""

    def test_default_admin_username(self):
        """Admin username should default to 'admin'."""
        from app.config import settings
        assert settings.admin_username == "admin"

    def test_default_admin_password(self):
        """Admin password should default to '123456'."""
        from app.config import settings
        assert settings.admin_password == "123456"

    def test_jwt_algorithm(self):
        """JWT algorithm should be HS256."""
        from app.config import settings
        assert settings.jwt_algorithm == "HS256"

    def test_access_token_expire(self):
        """Access token should expire in 30 minutes."""
        from app.config import settings
        assert settings.access_token_expire_minutes == 30

    def test_refresh_token_expire(self):
        """Refresh token should expire in 7 days."""
        from app.config import settings
        assert settings.refresh_token_expire_days == 7

    def test_chunk_size(self):
        """Default chunk size should be 500."""
        from app.config import settings
        assert settings.chunk_size == 500

    def test_chunk_overlap(self):
        """Default chunk overlap should be 50."""
        from app.config import settings
        assert settings.chunk_overlap == 50

    def test_retrieval_top_k(self):
        """Default top_k for retrieval should be 10."""
        from app.config import settings
        assert settings.retrieval_top_k == 10

    def test_similarity_threshold(self):
        """Similarity threshold should be reasonable (0-1 range)."""
        from app.config import settings
        assert 0 < settings.similarity_threshold < 1

    def test_llm_model_set(self):
        """LLM model should be set to a qwen model."""
        from app.config import settings
        assert "qwen" in settings.llm_model

    def test_embedding_model_set(self):
        """Embedding model should be set."""
        from app.config import settings
        assert "embedding" in settings.embedding_model

    def test_data_dir_exists(self):
        """Data directory path should be a Path object."""
        from app.config import settings
        from pathlib import Path
        assert isinstance(settings.data_dir, Path)

    def test_database_url_is_sqlite(self):
        """Database URL should use SQLite."""
        from app.config import settings
        assert "sqlite" in settings.database_url
        assert "aiosqlite" in settings.database_url


class TestUserRole:
    """Test user role enum."""

    def test_roles_exist(self):
        """Should have admin and user roles."""
        from app.models.user import UserRole
        roles = [r.value for r in UserRole]
        assert "admin" in roles
        assert "user" in roles

    def test_role_equality(self):
        """Role comparison should work."""
        from app.models.user import UserRole
        assert UserRole.admin.value == "admin"
        assert UserRole.user.value == "user"


class TestDocumentStatus:
    """Test document status enum."""

    def test_statuses_exist(self):
        """All expected statuses should be defined."""
        from app.models.document import DocumentStatus
        statuses = [s.value for s in DocumentStatus]
        assert "pending" in statuses
        assert "parsing" in statuses
        assert "embedding" in statuses
        assert "ready" in statuses
        assert "failed" in statuses
