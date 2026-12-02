"""Tests for database connectivity and session lifecycle."""

from backend.app.database.session import check_db_connection, get_db


def test_database_connection_check():
    result = check_db_connection()
    assert isinstance(result, dict)
    assert "connected" in result
    assert result["connected"] is True
    assert "latency_ms" in result
    assert result["latency_ms"] >= 0


def test_get_db_generator():
    db_gen = get_db()
    session = next(db_gen)
    assert session is not None
    # Verify cleanup on generator completion
    try:
        next(db_gen)
    except StopIteration:
        pass
