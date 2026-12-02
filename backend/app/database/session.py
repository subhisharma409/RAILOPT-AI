"""Database engine, session factory, and connection verification."""

import time
from typing import Generator, Dict, Any
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from backend.app.core.config import settings
from backend.app.core.logging import logger

# Configure connection parameters based on dialect
connect_args: Dict[str, Any] = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

# Create SQLAlchemy engine with connection pool pre-ping
engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides a transactional database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> Dict[str, Any]:
    """Verifies live database connectivity and measures query response latency."""
    start_time = time.time()
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            result.scalar()
            latency_ms = round((time.time() - start_time) * 1000, 2)
            return {
                "connected": True,
                "latency_ms": latency_ms,
                "dialect": engine.dialect.name,
                "error": None,
            }
    except Exception as e:
        latency_ms = round((time.time() - start_time) * 1000, 2)
        logger.warning("Database connectivity check failed: %s", str(e))
        return {
            "connected": False,
            "latency_ms": latency_ms,
            "dialect": engine.dialect.name if hasattr(engine, "dialect") else "unknown",
            "error": str(e),
        }
