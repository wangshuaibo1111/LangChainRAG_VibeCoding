"""SQLAlchemy async engine and session management."""
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event
from app.config import settings

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    connect_args={"check_same_thread": False},  # SQLite specific
    pool_pre_ping=True,    # verify connection is alive before use
)


# ── SQLite Performance: WAL mode + busy timeout ─────────────────

@event.listens_for(engine.sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Enable WAL mode for concurrent reads during writes."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")       # Write-Ahead Logging — read concurrency
    cursor.execute("PRAGMA busy_timeout=5000")       # Wait 5s instead of immediate lock error
    cursor.execute("PRAGMA synchronous=NORMAL")      # Faster writes (still safe with WAL)
    cursor.execute("PRAGMA cache_size=-8000")        # 8 MB cache
    cursor.execute("PRAGMA foreign_keys=ON")         # Enforce foreign keys
    cursor.close()


async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    """FastAPI dependency: yield an async DB session."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Create all tables on startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
