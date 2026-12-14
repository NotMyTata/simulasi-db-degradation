from pydantic_settings import BaseSettings, SettingsConfigDict


def normalize_psycopg_dsn(url: str) -> str:
    """Convert SQLAlchemy-style postgresql+psycopg:// DSN to standard postgresql://."""
    if url.startswith("postgresql+psycopg://"):
        return "postgresql://" + url[len("postgresql+psycopg://") :]
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://") :]
    return url


class CollectorSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = ""
    backend_ingest_url: str = "http://backend:8000/api/metrics/ingest"
    collection_interval_seconds: float = 12.0
    long_running_query_threshold_seconds: float = 3.0
    db_connect_timeout_seconds: int = 10
    db_statement_timeout_ms: int = 5000
    backend_timeout_seconds: float = 10.0


settings = CollectorSettings()
