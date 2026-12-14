from pydantic_settings import BaseSettings, SettingsConfigDict


class BackendSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    metrics_database_url: str = "sqlite:///./monitoring.db"
    ai_agent_url: str = "http://ai-agent:8002"
    notification_service_url: str = "http://notifications:8003"

    alert_cooldown_seconds: int = 180
    baseline_window_size: int = 20
    recovery_consecutive_samples: int = 2

    # Configurable default thresholds
    threshold_active_connections_warn: float = 15.0
    threshold_active_connections_crit: float = 25.0
    threshold_query_exec_time_warn_ms: float = 500.0
    threshold_query_exec_time_crit_ms: float = 1000.0
    threshold_probe_latency_warn_ms: float = 500.0
    threshold_probe_latency_crit_ms: float = 1000.0
    threshold_rollback_ratio_warn_pct: float = 15.0
    threshold_rollback_ratio_crit_pct: float = 35.0
    threshold_cache_hit_ratio_warn_pct: float = 95.0
    threshold_cache_hit_ratio_crit_pct: float = 88.0
    threshold_deadlocks_warn: float = 1.0
    threshold_deadlocks_crit: float = 3.0
    threshold_lock_waits_warn: float = 3.0
    threshold_lock_waits_crit: float = 8.0
    threshold_long_running_queries_warn: float = 2.0
    threshold_long_running_queries_crit: float = 5.0
    threshold_database_size_warn_mb: float = 450.0
    threshold_database_size_crit_mb: float = 490.0

    cors_origins: str = "http://localhost:5174,http://localhost:5173,http://localhost:3001"


settings = BackendSettings()
