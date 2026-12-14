from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class MetricIngestRequest(BaseModel):
    collected_at_utc: datetime
    database_name: str | None = None
    database_availability: bool
    probe_latency_ms: float | None = None

    active_connections: int = 0
    total_connections: int = 0
    idle_connections: int = 0
    idle_in_transaction_connections: int = 0
    max_connections: int = 100

    transaction_commits: int = 0
    transaction_rollbacks: int = 0
    commits_per_sec: float = 0.0
    rollbacks_per_sec: float = 0.0
    rollback_ratio_pct: float = 0.0

    query_exec_time_ms: float = 0.0
    max_query_exec_time_ms: float = 0.0
    cache_hit_ratio: float = 100.0

    deadlocks: int = 0
    deadlocks_delta: int = 0
    lock_waits: int = 0

    long_running_queries: int = 0
    max_query_duration_seconds: float = 0.0

    database_size_bytes: int = 0
    database_size_mb: float = 0.0

    pg_stat_statements_available: bool = False
    collection_error: str | None = None


class MetricSnapshotResponse(MetricIngestRequest):
    model_config = ConfigDict(from_attributes=True)

    id: int
    health_status: str
    is_healthy_baseline_candidate: bool


class BaselineMetricSummary(BaseModel):
    metric: str
    label: str
    unit: str
    current_value: float | bool | None
    baseline_value: float | None
    delta_pct: float | None
    status: str  # NORMAL | INFO | WARNING | CRITICAL


class LatestMetricsResponse(BaseModel):
    snapshot: MetricSnapshotResponse | None
    overall_health: str
    open_incidents_count: int
    baseline_sample_count: int
    baseline_comparison: list[BaselineMetricSummary]


class IngestResponse(BaseModel):
    snapshot_id: int
    health_status: str
    triggered_incidents: list[int]
    resolved_incidents: list[int]


class ThresholdConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    metric_name: str
    display_name: str
    unit: str
    operator: str
    warning_threshold: float
    critical_threshold: float
    enabled: bool
    description: str
    updated_at_utc: datetime


class ThresholdUpdateItem(BaseModel):
    metric_name: str
    warning_threshold: float
    critical_threshold: float
    enabled: bool = True


class EngineSettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    alert_cooldown_seconds: int
    baseline_window_size: int
    recovery_consecutive_samples: int
    updated_at_utc: datetime


class EngineSettingsUpdate(BaseModel):
    alert_cooldown_seconds: int = Field(ge=10, le=86400)
    baseline_window_size: int = Field(ge=5, le=200)
    recovery_consecutive_samples: int = Field(ge=1, le=20)


class ThresholdsBundleResponse(BaseModel):
    thresholds: list[ThresholdConfigResponse]
    engine_settings: EngineSettingsResponse


class ThresholdsBundleUpdate(BaseModel):
    thresholds: list[ThresholdUpdateItem] = Field(default_factory=list)
    engine_settings: EngineSettingsUpdate | None = None


class IncidentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dedup_key: str
    category: str
    title: str
    severity: str
    status: str
    detected_at_utc: datetime
    last_seen_at_utc: datetime
    resolved_at_utc: datetime | None
    last_notified_at_utc: datetime | None
    cooldown_until_utc: datetime | None
    notification_count: int
    healthy_streak: int
    abnormal_metrics: list[dict[str, Any]]
    baseline_comparison: dict[str, Any]
    ai_analysis: dict[str, Any] | None
    recovery_analysis: dict[str, Any] | None
    notification_status: str
