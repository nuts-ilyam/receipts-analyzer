from contextlib import contextmanager, AbstractContextManager
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from core.config import Settings

settings = Settings()
engine = create_engine(settings.db.database_url)
SessionLocal = sessionmaker(
    engine,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Iterator[Session]:
    """Yield a database session and close it after use.

    Yields:
        Session: An active SQLAlchemy session.

    Notes:
        The caller is responsible for committing transactions.
        Uncommitted changes are rolled back when the session closes.
    """
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


@contextmanager
def db_session() -> ContextManager[Session]:
    """Provide a database session within a context manager.

    Yields:
        Session: An active SQLAlchemy session.

    Notes:
        The session is closed when the context exits.
        Transaction commits are managed by the caller.
    """
    return get_db()
