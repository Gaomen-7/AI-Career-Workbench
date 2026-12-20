"""Database engine construction and connectivity check.

P0 only needs a connectivity probe; ORM models arrive with P1 business modules.
"""

from sqlalchemy import Engine, create_engine, text


def build_engine(url: str, connect_timeout_seconds: int) -> Engine:
    """Create an engine with bounded connect/statement timeouts (no infinite waits)."""
    return create_engine(
        url,
        pool_pre_ping=True,
        connect_args={
            "connect_timeout": connect_timeout_seconds,
            "options": "-c statement_timeout=5000",
        },
    )


def check_database(engine: Engine) -> None:
    """Execute SELECT 1; raises sqlalchemy.exc.SQLAlchemyError on failure."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
