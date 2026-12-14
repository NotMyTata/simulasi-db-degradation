import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger("backend-clients")


def call_ai_agent(payload: dict[str, Any]) -> dict[str, Any]:
    """Request structured incident/recovery analysis from the AI Agent service with fallback."""
    url = f"{settings.ai_agent_url.rstrip('/')}/analyze"
    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(url, json=payload)
            if resp.status_code < 300:
                return resp.json()
            logger.warning("AI agent returned HTTP %s: %s", resp.status_code, resp.text[:300])
    except httpx.HTTPError as exc:
        logger.warning("AI agent unreachable (%s); using local fallback summary.", exc)

    abnormal = payload.get("abnormal_metrics", [])
    is_recovery = bool(payload.get("is_recovery", False))
    facts = [
        f"{m.get('label', m.get('metric'))}: current={m.get('current_value')}{m.get('unit', '')}, "
        f"baseline={m.get('baseline_value')}{m.get('unit', '')}, threshold={m.get('threshold')}"
        for m in abnormal
    ]
    if is_recovery:
        return {
            "incident_summary": f"Recovered: {payload.get('title', 'Database performance')} returned within healthy thresholds.",
            "measured_facts": facts or ["All monitored metrics returned within configured thresholds."],
            "abnormal_metrics": abnormal,
            "potential_causes": ["Workload pressure or contention subsided."],
            "severity_level": "RECOVERY",
            "investigation_steps": [
                "Verify post-recovery throughput and latency stability in UTC.",
                "Correlate recovery timestamp with load test completion logs.",
            ],
            "detection_timestamp": payload.get("detection_timestamp_utc"),
            "analysis_source": "backend_local_fallback",
        }
    return {
        "incident_summary": f"{payload.get('severity', 'WARNING')} incident detected for {payload.get('category', 'DATABASE')}.",
        "measured_facts": facts or ["Anomaly detected against configured thresholds or rolling baseline."],
        "abnormal_metrics": abnormal,
        "potential_causes": [
            "Hypothesis: Concurrent transaction contention or elevated query workload on Neon PostgreSQL."
        ],
        "severity_level": payload.get("severity", "WARNING"),
        "investigation_steps": [
            "Inspect pg_stat_activity for active, waiting, or long-running read/write queries.",
            "Check pg_locks for ungranted locks during the UTC detection window.",
            "Correlate UTC timestamp with JMeter load scenario logs.",
        ],
        "detection_timestamp": payload.get("detection_timestamp_utc"),
        "analysis_source": "backend_local_fallback",
    }


def send_email_notification(payload: dict[str, Any]) -> str:
    """Deliver alert payload to Notification service; returns delivery status string."""
    url = f"{settings.notification_service_url.rstrip('/')}/notify"
    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(url, json=payload)
            if resp.status_code < 300:
                data = resp.json()
                return str(data.get("status", "sent"))
            logger.warning(
                "Notification service returned HTTP %s: %s",
                resp.status_code,
                resp.text[:300],
            )
            return f"http_error_{resp.status_code}"
    except httpx.HTTPError as exc:
        logger.warning("Notification service unreachable: %s", exc)
        return "unreachable"
