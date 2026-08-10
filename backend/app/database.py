"""SQLAlchemy async engine and session management."""
import asyncio
import random
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event
from sqlalchemy.exc import OperationalError
from app.config import settings

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    connect_args={"check_same_thread": False},  # SQLite specific
    pool_pre_ping=True,    # verify connection is alive before use
)


# ── SQLite Performance: WAL mode + write patience ─────────────

@event.listens_for(engine.sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Enable WAL mode for concurrent reads during writes."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")       # Write-Ahead Logging — read concurrency
    cursor.execute("PRAGMA busy_timeout=15000")      # Wait 15s instead of immediate lock error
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


# ── Write retry: handles "database is locked" under concurrency ──

MAX_WRITE_RETRIES = 3
RETRY_BASE_DELAY = 0.05   # 50ms
RETRY_MAX_DELAY = 0.3     # 300ms


async def get_db() -> AsyncSession:
    """FastAPI dependency: yield an async DB session.

    Retries on SQLite lock errors (up to 3 times with jitter).
    """
    last_error = None
    for attempt in range(MAX_WRITE_RETRIES):
        async with async_session_factory() as session:
            try:
                yield session
                await session.commit()
                return  # success — exit the retry loop
            except OperationalError as e:
                await session.rollback()
                last_error = e
                if "database is locked" in str(e).lower() and attempt < MAX_WRITE_RETRIES - 1:
                    delay = RETRY_BASE_DELAY + random.uniform(0, RETRY_MAX_DELAY)
                    await asyncio.sleep(delay)
                    continue
                raise
            except Exception:
                await session.rollback()
                raise

    # All retries exhausted
    if last_error:
        raise last_error


async def init_db():
    """Create all tables on startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
