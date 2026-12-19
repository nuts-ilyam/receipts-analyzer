from typing import ContextManager, Iterator
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


class DatabaseSettings(BaseSettings):
    """PostgreSQL connection settings loaded from environment variables."""
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    model_config = SettingsConfigDict(env_file=ENV_PATH, extra="ignore")

    @property
    def database_url(self):
        """Build a PostgreSQL connection URL from database settings."""
        return (
            f"postgresql+psycopg://"
            f"{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/"
            f"{self.db_name}"
        )


class IMAPSettings(BaseSettings):
    """IMAP server settings and mailbox authentication credentials."""

    imap_host: str
    imap_user: str
    imap_password: str
    imap_folder: str = "INBOX"

    model_config = SettingsConfigDict(env_file=ENV_PATH, extra="ignore")


class LLMSettings(BaseSettings):
    """Connection settings for an OpenAI-compatible LLM provider."""

    llm_api_key: str
    llm_base_url: str
    llm_model_name: str
    model_config = SettingsConfigDict(env_file=ENV_PATH, extra="ignore")


class Settings:
    db = DatabaseSettings()
    mail = IMAPSettings()
    llm = LLMSettings()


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
