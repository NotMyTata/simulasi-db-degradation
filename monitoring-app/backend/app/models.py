from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MetricSnapshot(Base):
    __tablename__ = "metric_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    collected_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True, default=utcnow
    )
    database_name: Mapped[str | None] = mapped_column(String(128), nullable=True)

    # 10 required metrics + supporting breakdowns
    database_availability: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    probe_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)

    active_connections: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_connections: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    idle_connections: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    idle_in_transaction_connections: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    max_connections: Mapped[int] = mapped_column(Integer, nullable=False, default=100)

    transaction_commits: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    transaction_rollbacks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    commits_per_sec: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    rollbacks_per_sec: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    rollback_ratio_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    query_exec_time_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    max_query_exec_time_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    cache_hit_ratio: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)

    deadlocks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    deadlocks_delta: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lock_waits: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    long_running_queries: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_query_duration_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    database_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    database_size_mb: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    pg_stat_statements_available: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    collection_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Computed engine state
    health_status: Mapped[str] = mapped_column(String(32), nullable=False, default="HEALTHY")
    is_healthy_baseline_candidate: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )


class ThresholdConfig(Base):
    __tablename__ = "threshold_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    metric_name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False, default="")
    operator: Mapped[str] = mapped_column(String(8), nullable=False, default="gte")  # gte | lte | eq
    warning_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    critical_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class EngineSettings(Base):
    __tablename__ = "engine_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    alert_cooldown_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=180)
    baseline_window_size: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    recovery_consecutive_samples: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    updated_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dedup_key: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # INFO | WARNING | CRITICAL
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # OPEN | ACKNOWLEDGED | RESOLVED

    detected_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )
    last_seen_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    resolved_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    last_notified_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cooldown_until_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    notification_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    healthy_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    abnormal_metrics: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    baseline_comparison: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    ai_analysis: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    recovery_analysis: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    notification_status: Mapped[str] = mapped_column(String(64), nullable=False, default="pending")
