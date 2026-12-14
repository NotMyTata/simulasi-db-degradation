from pydantic_settings import BaseSettings, SettingsConfigDict


class BackendSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    metrics_database_url: str = "sqlite:///./monitoring.db"
    ai_agent_url: str = "http://ai-agent:8002"
    notification_service_url: str = "http://notifications:8003"

    alert_cooldown_seconds: int = 180
    baseline_window_size: int = 20
    recovery_consecutive_samples: int = 2

    cors_origins: str = "http://localhost:5174,http://localhost:5173,http://localhost:3001"


settings = BackendSettings()
