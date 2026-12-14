from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.clients import call_ai_agent, send_email_notification
from app.config import settings
from app.models import EngineSettings, Incident, MetricSnapshot, ThresholdConfig
from app.schemas import BaselineMetricSummary, MetricIngestRequest

logger = logging.getLogger("detection-engine")

SEVERITY_RANK = {"INFO": 1, "WARNING": 2, "CRITICAL": 3}

def get_default_thresholds() -> list[dict[str, Any]]:
    return [
        {
            "metric_name": "active_connections",
            "display_name": "Active Connections",
            "unit": "conns",
            "operator": "gte",
            "warning_threshold": settings.threshold_active_connections_warn,
            "critical_threshold": settings.threshold_active_connections_crit,
            "enabled": True,
            "description": "Active client queries in pg_stat_activity.",
        },
        {
            "metric_name": "query_exec_time_ms",
            "display_name": "Query Execution Time",
            "unit": "ms",
            "operator": "gte",
            "warning_threshold": settings.threshold_query_exec_time_warn_ms,
            "critical_threshold": settings.threshold_query_exec_time_crit_ms,
            "enabled": True,
            "description": "Mean query execution time from pg_stat_statements or active query fallback.",
        },
        {
            "metric_name": "probe_latency_ms",
            "display_name": "Probe Latency (SELECT 1)",
            "unit": "ms",
            "operator": "gte",
            "warning_threshold": settings.threshold_probe_latency_warn_ms,
            "critical_threshold": settings.threshold_probe_latency_crit_ms,
            "enabled": True,
            "description": "Round-trip health probe query latency to Neon PostgreSQL.",
        },
        {
            "metric_name": "rollback_ratio_pct",
            "display_name": "Transaction Rollback Ratio",
            "unit": "%",
            "operator": "gte",
            "warning_threshold": settings.threshold_rollback_ratio_warn_pct,
            "critical_threshold": settings.threshold_rollback_ratio_crit_pct,
            "enabled": True,
            "description": "Percentage of rolled-back transactions in the collection interval.",
        },
        {
            "metric_name": "cache_hit_ratio",
            "display_name": "Cache Hit Ratio",
            "unit": "%",
            "operator": "lte",
            "warning_threshold": settings.threshold_cache_hit_ratio_warn_pct,
            "critical_threshold": settings.threshold_cache_hit_ratio_crit_pct,
            "enabled": True,
            "description": "PostgreSQL buffer cache hit percentage from pg_stat_database.",
        },
        {
            "metric_name": "deadlocks_delta",
            "display_name": "Deadlocks (Interval)",
            "unit": "count",
            "operator": "gte",
            "warning_threshold": settings.threshold_deadlocks_warn,
            "critical_threshold": settings.threshold_deadlocks_crit,
            "enabled": True,
            "description": "New deadlocks detected since previous snapshot.",
        },
        {
            "metric_name": "lock_waits",
            "display_name": "Lock Waits",
            "unit": "locks",
            "operator": "gte",
            "warning_threshold": settings.threshold_lock_waits_warn,
            "critical_threshold": settings.threshold_lock_waits_crit,
            "enabled": True,
            "description": "Ungranted locks or sessions waiting on locks.",
        },
        {
            "metric_name": "long_running_queries",
            "display_name": "Long-running Queries",
            "unit": "queries",
            "operator": "gte",
            "warning_threshold": settings.threshold_long_running_queries_warn,
            "critical_threshold": settings.threshold_long_running_queries_crit,
            "enabled": True,
            "description": "Active queries exceeding the long-running duration threshold.",
        },
        {
            "metric_name": "database_size_mb",
            "display_name": "Database Size",
            "unit": "MB",
            "operator": "gte",
            "warning_threshold": settings.threshold_database_size_warn_mb,
            "critical_threshold": settings.threshold_database_size_crit_mb,
            "enabled": True,
            "description": "Total Neon PostgreSQL database storage size.",
        },
    ]


DEFAULT_THRESHOLDS: list[dict[str, Any]] = get_default_thresholds()

METRIC_TO_CATEGORY = {
    "active_connections": "CONNECTION_SATURATION",
    "query_exec_time_ms": "QUERY_DEGRADATION",
    "probe_latency_ms": "QUERY_DEGRADATION",
    "cache_hit_ratio": "QUERY_DEGRADATION",
    "long_running_queries": "LOCK_CONTENTION",
    "lock_waits": "LOCK_CONTENTION",
    "deadlocks_delta": "TRANSACTION_FAILURE",
    "rollback_ratio_pct": "TRANSACTION_FAILURE",
    "commits_per_sec": "THROUGHPUT_DEGRADATION",
    "database_size_mb": "STORAGE_CAPACITY",
    "database_availability": "AVAILABILITY_OUTAGE",
}


def ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def seed_defaults(db: Session) -> None:
    existing_rules = {
        r.metric_name: r
        for r in db.execute(select(ThresholdConfig)).scalars().all()
    }
    changed = False
    for item in get_default_thresholds():
        name = item["metric_name"]
        if name not in existing_rules:
            db.add(ThresholdConfig(**item))
            changed = True

    # Upgrade legacy latency defaults (250 ms / 300 ms) on existing volumes to 500 ms
    legacy_warn_upgrades = {
        "query_exec_time_ms": (250.0, settings.threshold_query_exec_time_warn_ms),
        "probe_latency_ms": (300.0, settings.threshold_probe_latency_warn_ms),
    }
    for metric_name, (old_warn, new_warn) in legacy_warn_upgrades.items():
        rule = existing_rules.get(metric_name)
        if rule is not None and rule.warning_threshold == old_warn and new_warn != old_warn:
            rule.warning_threshold = new_warn
            changed = True

    engine_row = db.execute(select(EngineSettings)).scalar_one_or_none()
    if engine_row is None:
        db.add(
            EngineSettings(
                alert_cooldown_seconds=settings.alert_cooldown_seconds,
                baseline_window_size=settings.baseline_window_size,
                recovery_consecutive_samples=settings.recovery_consecutive_samples,
            )
        )
        changed = True

    if changed:
        db.commit()


def get_engine_settings(db: Session) -> EngineSettings:
    row = db.execute(select(EngineSettings)).scalar_one_or_none()
    if row is None:
        seed_defaults(db)
        row = db.execute(select(EngineSettings)).scalar_one()
    return row


def compute_baselines(db: Session, window_size: int) -> tuple[int, dict[str, float]]:
    stmt = (
        select(MetricSnapshot)
        .where(
            MetricSnapshot.database_availability.is_(True),
            MetricSnapshot.is_healthy_baseline_candidate.is_(True),
        )
        .order_by(desc(MetricSnapshot.collected_at_utc))
        .limit(window_size)
    )
    rows = list(db.execute(stmt).scalars().all())
    if not rows:
        return 0, {}

    fields = [
        "active_connections",
        "commits_per_sec",
        "rollbacks_per_sec",
        "rollback_ratio_pct",
        "query_exec_time_ms",
        "probe_latency_ms",
        "cache_hit_ratio",
        "lock_waits",
        "long_running_queries",
        "database_size_mb",
    ]
    baselines: dict[str, float] = {}
    for field in fields:
        vals = [float(getattr(r, field)) for r in rows if getattr(r, field) is not None]
        if vals:
            baselines[field] = round(sum(vals) / len(vals), 3)
    return len(rows), baselines


def _evaluate_rule(value: float, operator: str, warn: float, crit: float) -> str | None:
    if operator == "gte":
        if value >= crit:
            return "CRITICAL"
        if value >= warn:
            return "WARNING"
    elif operator == "lte":
        if value <= crit:
            return "CRITICAL"
        if value <= warn:
            return "WARNING"
    return None


def build_baseline_comparison(
    snapshot: MetricSnapshot | MetricIngestRequest,
    baselines: dict[str, float],
    rules_by_metric: dict[str, ThresholdConfig],
) -> list[BaselineMetricSummary]:
    descriptors = [
        ("active_connections", "Active Connections", "conns"),
        ("commits_per_sec", "Transaction Commits", "tx/s"),
        ("rollbacks_per_sec", "Transaction Rollbacks", "tx/s"),
        ("rollback_ratio_pct", "Rollback Ratio", "%"),
        ("query_exec_time_ms", "Query Execution Time", "ms"),
        ("cache_hit_ratio", "Cache Hit Ratio", "%"),
        ("deadlocks_delta", "Deadlocks (Interval)", "count"),
        ("lock_waits", "Lock Waits", "locks"),
        ("long_running_queries", "Long-running Queries", "queries"),
        ("database_size_mb", "Database Size", "MB"),
        ("database_availability", "Database Availability", "bool"),
    ]
    items: list[BaselineMetricSummary] = []
    for metric, label, unit in descriptors:
        cur = getattr(snapshot, metric, None)
        base = baselines.get(metric)
        delta_pct: float | None = None
        if isinstance(cur, (int, float)) and not isinstance(cur, bool) and base is not None and base != 0:
            delta_pct = round(((float(cur) - base) / abs(base)) * 100.0, 2)

        status = "NORMAL"
        if metric == "database_availability":
            status = "NORMAL" if cur else "CRITICAL"
        elif not getattr(snapshot, "database_availability", True):
            status = "UNKNOWN"
        elif metric in rules_by_metric and rules_by_metric[metric].enabled and isinstance(cur, (int, float)):
            rule = rules_by_metric[metric]
            sev = _evaluate_rule(float(cur), rule.operator, rule.warning_threshold, rule.critical_threshold)
            if sev:
                status = sev
        items.append(
            BaselineMetricSummary(
                metric=metric,
                label=label,
                unit=unit,
                current_value=cur,
                baseline_value=base,
                delta_pct=delta_pct,
                status=status,
            )
        )
    return items


def _highest_severity(severities: list[str]) -> str:
    if not severities:
        return "INFO"
    return max(severities, key=lambda s: SEVERITY_RANK.get(s, 0))


def _classify_category(abnormal_metrics: list[dict[str, Any]], avail: bool) -> tuple[str, str]:
    if not avail:
        return "AVAILABILITY_OUTAGE", "Neon PostgreSQL Availability Outage"

    categories = {METRIC_TO_CATEGORY.get(m["metric"], "PERFORMANCE_ANOMALY") for m in abnormal_metrics}
    if len(categories) >= 2:
        if "LOCK_CONTENTION" in categories:
            return "LOCK_CONTENTION", "Correlated Lock Contention & Performance Degradation"
        if "CONNECTION_SATURATION" in categories:
            return "CONNECTION_SATURATION", "Correlated Connection & Latency Degradation"
        return "COMPOSITE_DEGRADATION", "Multi-Metric Database Performance Degradation"

    cat = next(iter(categories), "PERFORMANCE_ANOMALY")
    titles = {
        "LOCK_CONTENTION": "Database Lock Contention & Slow Queries",
        "QUERY_DEGRADATION": "Query Execution Latency / Cache Degradation",
        "CONNECTION_SATURATION": "Elevated Active Database Connections",
        "TRANSACTION_FAILURE": "Elevated Transaction Rollbacks / Deadlocks",
        "THROUGHPUT_DEGRADATION": "Significant Transaction Throughput Drop",
        "STORAGE_CAPACITY": "Database Storage Utilization Alert",
    }
    return cat, titles.get(cat, "Database Performance Anomaly")


def process_snapshot(db: Session, payload: MetricIngestRequest) -> dict[str, Any]:
    seed_defaults(db)
    cfg = get_engine_settings(db)
    rules = list(db.execute(select(ThresholdConfig)).scalars().all())
    rules_by_metric = {r.metric_name: r for r in rules}

    baseline_count, baselines = compute_baselines(db, cfg.baseline_window_size)
    collected_at = ensure_utc(payload.collected_at_utc) or datetime.now(timezone.utc)

    abnormal: list[dict[str, Any]] = []

    if not payload.database_availability:
        abnormal.append(
            {
                "metric": "database_availability",
                "label": "Database Availability",
                "unit": "status",
                "current_value": False,
                "baseline_value": True,
                "threshold": "True",
                "severity": "CRITICAL",
                "reason": payload.collection_error or "Neon PostgreSQL health check failed.",
            }
        )
    else:
        # 1. Configurable static thresholds
        for metric_name, rule in rules_by_metric.items():
            if not rule.enabled:
                continue
            val = getattr(payload, metric_name, None)
            if val is None or isinstance(val, bool):
                continue
            sev = _evaluate_rule(
                float(val), rule.operator, rule.warning_threshold, rule.critical_threshold
            )
            if sev:
                thresh_val = (
                    rule.critical_threshold if sev == "CRITICAL" else rule.warning_threshold
                )
                abnormal.append(
                    {
                        "metric": metric_name,
                        "label": rule.display_name,
                        "unit": rule.unit,
                        "current_value": round(float(val), 3),
                        "baseline_value": baselines.get(metric_name),
                        "threshold": f"{rule.operator} {thresh_val}{rule.unit}",
                        "severity": sev,
                        "reason": f"{rule.display_name} ({val} {rule.unit}) breached {sev} threshold ({thresh_val} {rule.unit}).",
                    }
                )

        # 2. Baseline drift correlation (if enough healthy samples exist)
        flagged_names = {m["metric"] for m in abnormal}
        if baseline_count >= 5:
            q_rule = rules_by_metric.get("query_exec_time_ms")
            base_exec = baselines.get("query_exec_time_ms", 0.0)
            if (
                (q_rule is None or q_rule.enabled)
                and "query_exec_time_ms" not in flagged_names
                and base_exec > 0
                and payload.query_exec_time_ms >= max(300.0, base_exec * 2.5)
            ):
                drift_thresh = round(max(300.0, base_exec * 2.5), 1)
                abnormal.append(
                    {
                        "metric": "query_exec_time_ms",
                        "label": "Query Execution Time",
                        "unit": "ms",
                        "current_value": round(payload.query_exec_time_ms, 3),
                        "baseline_value": base_exec,
                        "threshold": f">= 2.5x baseline ({drift_thresh}ms)",
                        "severity": "INFO",
                        "reason": f"Query execution time rose to {payload.query_exec_time_ms:.1f}ms vs baseline {base_exec:.1f}ms.",
                    }
                )

            base_tps = baselines.get("commits_per_sec", 0.0)
            if (
                base_tps >= 2.0
                and payload.commits_per_sec < base_tps * 0.4
                and (payload.active_connections >= 5 or payload.lock_waits > 0)
            ):
                abnormal.append(
                    {
                        "metric": "commits_per_sec",
                        "label": "Transaction Commits/s",
                        "unit": "tx/s",
                        "current_value": round(payload.commits_per_sec, 3),
                        "baseline_value": base_tps,
                        "threshold": f"< 40% baseline ({round(base_tps * 0.4, 2)} tx/s)",
                        "severity": "WARNING",
                        "reason": f"Throughput dropped to {payload.commits_per_sec:.2f} tx/s vs baseline {base_tps:.2f} tx/s under active load.",
                    }
                )

        # Escalate to CRITICAL if >= 2 independent WARNING metrics correlate simultaneously
        warning_or_crit = [m for m in abnormal if m["severity"] in ("WARNING", "CRITICAL")]
        overall_sev = _highest_severity([m["severity"] for m in abnormal]) if abnormal else None
        if overall_sev == "WARNING" and len(warning_or_crit) >= 2:
            # Correlated multi-metric degradation promotes severity to CRITICAL
            overall_sev = "CRITICAL"
    if not payload.database_availability:
        overall_sev = "CRITICAL"

    health_status = "HEALTHY"
    if abnormal:
        health_status = overall_sev or "WARNING"

    snapshot = MetricSnapshot(
        **payload.model_dump(),
        health_status=health_status,
        is_healthy_baseline_candidate=(health_status == "HEALTHY" and payload.database_availability),
    )
    db.add(snapshot)
    db.flush()

    triggered_ids: list[int] = []
    resolved_ids: list[int] = []

    active_incidents = list(
        db.execute(
            select(Incident).where(Incident.status.in_(["OPEN", "ACKNOWLEDGED"]))
        )
        .scalars()
        .all()
    )

    if abnormal:
        category, title = _classify_category(abnormal, payload.database_availability)
        dedup_key = category
        incident_sev = overall_sev or "WARNING"

        # If an availability outage happens, focus on it; otherwise match dedup_key
        existing = next((inc for inc in active_incidents if inc.dedup_key == dedup_key), None)

        baseline_dict = {
            "baseline_sample_count": baseline_count,
            "baselines": baselines,
            "current": {
                "active_connections": payload.active_connections,
                "commits_per_sec": payload.commits_per_sec,
                "rollbacks_per_sec": payload.rollbacks_per_sec,
                "rollback_ratio_pct": payload.rollback_ratio_pct,
                "query_exec_time_ms": payload.query_exec_time_ms,
                "cache_hit_ratio": payload.cache_hit_ratio,
                "deadlocks_delta": payload.deadlocks_delta,
                "lock_waits": payload.lock_waits,
                "long_running_queries": payload.long_running_queries,
                "database_size_mb": payload.database_size_mb,
                "database_availability": payload.database_availability,
            },
        }

        if existing is None:
            ai_result = call_ai_agent(
                {
                    "category": category,
                    "title": title,
                    "severity": incident_sev,
                    "detection_timestamp_utc": collected_at.isoformat(),
                    "abnormal_metrics": abnormal,
                    "baseline_comparison": baseline_dict,
                    "pg_stat_statements_available": payload.pg_stat_statements_available,
                    "is_recovery": False,
                }
            )
            inc = Incident(
                dedup_key=dedup_key,
                category=category,
                title=title,
                severity=incident_sev,
                status="OPEN",
                detected_at_utc=collected_at,
                last_seen_at_utc=collected_at,
                last_notified_at_utc=collected_at,
                cooldown_until_utc=collected_at + timedelta(seconds=cfg.alert_cooldown_seconds),
                notification_count=1,
                healthy_streak=0,
                abnormal_metrics=abnormal,
                baseline_comparison=baseline_dict,
                ai_analysis=ai_result,
                notification_status="pending",
            )
            db.add(inc)
            db.flush()

            notify_status = send_email_notification(
                {
                    "alert_type": incident_sev,
                    "title": f"[{incident_sev}] {title}",
                    "detection_timestamp_utc": collected_at.isoformat(),
                    "severity": incident_sev,
                    "health_status": health_status,
                    "abnormal_metrics": abnormal,
                    "baseline_comparison": baseline_dict,
                    "ai_analysis": ai_result,
                }
            )
            inc.notification_status = notify_status
            triggered_ids.append(inc.id)
        else:
            prev_rank = SEVERITY_RANK.get(existing.severity, 0)
            new_rank = SEVERITY_RANK.get(incident_sev, 0)
            escalated = new_rank > prev_rank

            existing.last_seen_at_utc = collected_at
            existing.healthy_streak = 0
            existing.abnormal_metrics = abnormal
            existing.baseline_comparison = baseline_dict
            if escalated:
                existing.severity = incident_sev
                existing.title = title

            cooldown_until = ensure_utc(existing.cooldown_until_utc)
            cooldown_expired = cooldown_until is None or collected_at >= cooldown_until

            if escalated or cooldown_expired:
                ai_result = call_ai_agent(
                    {
                        "category": category,
                        "title": existing.title,
                        "severity": existing.severity,
                        "detection_timestamp_utc": collected_at.isoformat(),
                        "abnormal_metrics": abnormal,
                        "baseline_comparison": baseline_dict,
                        "pg_stat_statements_available": payload.pg_stat_statements_available,
                        "is_recovery": False,
                    }
                )
                existing.ai_analysis = ai_result
                existing.last_notified_at_utc = collected_at
                existing.cooldown_until_utc = collected_at + timedelta(
                    seconds=cfg.alert_cooldown_seconds
                )
                existing.notification_count += 1
                existing.notification_status = send_email_notification(
                    {
                        "alert_type": existing.severity,
                        "title": f"[{existing.severity}] {existing.title}",
                        "detection_timestamp_utc": collected_at.isoformat(),
                        "severity": existing.severity,
                        "health_status": health_status,
                        "abnormal_metrics": abnormal,
                        "baseline_comparison": baseline_dict,
                        "ai_analysis": ai_result,
                    }
                )
            triggered_ids.append(existing.id)

        # Resolve other active incidents whose specific category is no longer firing
        current_categories = {
            METRIC_TO_CATEGORY.get(m["metric"], "PERFORMANCE_ANOMALY") for m in abnormal
        }
        for inc in active_incidents:
            if inc.dedup_key != dedup_key and inc.category not in current_categories:
                inc.healthy_streak += 1
                if inc.healthy_streak >= cfg.recovery_consecutive_samples:
                    _resolve_incident(db, inc, payload, collected_at, baseline_count, baselines)
                    resolved_ids.append(inc.id)
    else:
        # Everything is healthy -> progress recovery streak on all active incidents
        for inc in active_incidents:
            inc.healthy_streak += 1
            if inc.healthy_streak >= cfg.recovery_consecutive_samples:
                _resolve_incident(db, inc, payload, collected_at, baseline_count, baselines)
                resolved_ids.append(inc.id)

    db.commit()
    return {
        "snapshot_id": snapshot.id,
        "health_status": health_status,
        "triggered_incidents": triggered_ids,
        "resolved_incidents": resolved_ids,
    }


def _resolve_incident(
    db: Session,
    inc: Incident,
    payload: MetricIngestRequest,
    resolved_at: datetime,
    baseline_count: int,
    baselines: dict[str, float],
) -> None:
    detected_at = ensure_utc(inc.detected_at_utc) or resolved_at
    duration_sec = max(0, int((resolved_at - detected_at).total_seconds()))

    recovery_baseline = {
        "baseline_sample_count": baseline_count,
        "baselines": baselines,
        "duration_seconds": duration_sec,
        "current": {
            "active_connections": payload.active_connections,
            "commits_per_sec": payload.commits_per_sec,
            "rollbacks_per_sec": payload.rollbacks_per_sec,
            "rollback_ratio_pct": payload.rollback_ratio_pct,
            "query_exec_time_ms": payload.query_exec_time_ms,
            "cache_hit_ratio": payload.cache_hit_ratio,
            "deadlocks_delta": payload.deadlocks_delta,
            "lock_waits": payload.lock_waits,
            "long_running_queries": payload.long_running_queries,
            "database_size_mb": payload.database_size_mb,
            "database_availability": payload.database_availability,
        },
    }

    recovery_ai = call_ai_agent(
        {
            "category": inc.category,
            "title": inc.title,
            "severity": "RECOVERY",
            "detection_timestamp_utc": resolved_at.isoformat(),
            "abnormal_metrics": inc.abnormal_metrics,
            "baseline_comparison": recovery_baseline,
            "pg_stat_statements_available": payload.pg_stat_statements_available,
            "is_recovery": True,
            "duration_seconds": duration_sec,
        }
    )

    inc.status = "RESOLVED"
    inc.resolved_at_utc = resolved_at
    inc.recovery_analysis = recovery_ai
    inc.notification_count += 1
    inc.notification_status = send_email_notification(
        {
            "alert_type": "RECOVERY",
            "title": f"[RECOVERY] {inc.title}",
            "detection_timestamp_utc": resolved_at.isoformat(),
            "severity": "RECOVERY",
            "health_status": "HEALTHY",
            "abnormal_metrics": inc.abnormal_metrics,
            "baseline_comparison": recovery_baseline,
            "ai_analysis": recovery_ai,
        }
    )
