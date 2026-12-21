from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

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
    llm_model_name: list[str]
    model_config = SettingsConfigDict(env_file=ENV_PATH, extra="ignore")


class Settings:
    db = DatabaseSettings()
    mail = IMAPSettings()
    llm = LLMSettings()
