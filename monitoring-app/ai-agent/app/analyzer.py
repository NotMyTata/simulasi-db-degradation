import json
import logging
from typing import Any

import httpx

from app.config import settings
from app.schemas import AnalyzeRequest, AnalyzeResponse, StructuredAIReport

logger = logging.getLogger("ai-agent")

SYSTEM_INSTRUCTION = """You are a read-only PostgreSQL Site Reliability Engineering (SRE) analyst monitoring a Neon PostgreSQL database used by a Ticket Reservation application under Apache JMeter load testing.

STRICT RULES:
1. Distinguish MEASURED FACTS from HYPOTHESES:
   - "measured_facts" MUST contain ONLY directly observed numbers, thresholds, baseline values, and UTC timestamps provided in the telemetry JSON. Never extrapolate or invent unmeasured metrics.
   - "potential_causes" MUST be explicitly framed as hypotheses (e.g. "Hypothesis: ...").
2. READ-ONLY SAFETY:
   - Never suggest or output database-mutating commands (no UPDATE, DELETE, DROP, ALTER, pg_terminate_backend, or pg_cancel_backend).
   - "investigation_steps" must only contain safe, read-only observability checks (e.g. inspecting pg_stat_activity, pg_locks, EXPLAIN without ANALYZE on writes, or correlating UTC timestamps with JMeter reports).
3. Keep explanations concise, technical, and actionable."""


def _is_valid_key(key: str) -> bool:
    if not key or not key.strip():
        return False
    lowered = key.strip().lower()
    placeholders = ("your_ai_api_key", "changeme", "placeholder", "xxx")
    return not any(p in lowered for p in placeholders)


def _select_provider() -> str:
    pref = settings.ai_provider.strip().lower()
    if pref in ("gemini", "openai"):
        return pref
    if settings.ai_api_key.strip().startswith("sk-"):
        return "openai"
    return "gemini"


def _build_prompt(req: AnalyzeRequest) -> str:
    telemetry = {
        "event_type": "RECOVERY" if req.is_recovery else "ANOMALY",
        "category": req.category,
        "title": req.title,
        "severity": req.severity,
        "detection_timestamp_utc": req.detection_timestamp_utc,
        "duration_seconds": req.duration_seconds,
        "pg_stat_statements_available": req.pg_stat_statements_available,
        "abnormal_metrics": req.abnormal_metrics,
        "baseline_comparison": req.baseline_comparison,
    }
    return (
        "Analyze the following Neon PostgreSQL monitoring telemetry and produce the structured JSON report.\n\n"
        f"TELEMETRY JSON:\n{json.dumps(telemetry, indent=2)}"
    )


def _call_gemini(req: AnalyzeRequest) -> StructuredAIReport:
    from google import genai

    client = genai.Client(api_key=settings.ai_api_key.strip())
    interaction = client.interactions.create(
        model=settings.ai_model,
        system_instruction=SYSTEM_INSTRUCTION,
        input=_build_prompt(req),
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": StructuredAIReport.model_json_schema(),
        },
        store=False,
    )
    return StructuredAIReport.model_validate_json(interaction.output_text)


def _call_openai_compatible(req: AnalyzeRequest) -> StructuredAIReport:
    url = f"{settings.openai_base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.ai_api_key.strip()}",
        "Content-Type": "application/json",
    }
    body = {
        "model": settings.openai_model,
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_INSTRUCTION
                + "\nRespond strictly with JSON matching keys: incident_summary, measured_facts (list[str]), potential_causes (list[str]), severity_level (INFO|WARNING|CRITICAL|RECOVERY), investigation_steps (list[str]).",
            },
            {"role": "user", "content": _build_prompt(req)},
        ],
    }
    with httpx.Client(timeout=settings.request_timeout_seconds) as client:
        resp = client.post(url, headers=headers, json=body)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
    return StructuredAIReport.model_validate_json(content)


def _rule_based_analysis(req: AnalyzeRequest) -> StructuredAIReport:
    facts: list[str] = [
        f"Detection timestamp (UTC): {req.detection_timestamp_utc}.",
        f"Incident category: {req.category} (severity={req.severity}).",
    ]
    if not req.pg_stat_statements_available:
        facts.append(
            "pg_stat_statements was unavailable on Neon; query execution time used pg_stat_activity / probe latency fallback."
        )

    for m in req.abnormal_metrics:
        label = m.get("label", m.get("metric", "metric"))
        cur = m.get("current_value")
        base = m.get("baseline_value")
        unit = m.get("unit", "")
        thresh = m.get("threshold", "N/A")
        unit_suffix = f" {unit}" if unit and unit != "status" else ""
        base_str = f"{base}{unit_suffix}" if base is not None else "unavailable"
        facts.append(
            f"Measured {label}: current={cur}{unit_suffix}, baseline={base_str}, threshold={thresh}."
        )

    current = req.baseline_comparison.get("current", {})
    baselines = req.baseline_comparison.get("baselines", {})
    if current:
        facts.append(
            f"Snapshot context: active_connections={current.get('active_connections')}, "
            f"commits_per_sec={current.get('commits_per_sec')}, "
            f"rollback_ratio_pct={current.get('rollback_ratio_pct')}%, "
            f"lock_waits={current.get('lock_waits')}, "
            f"cache_hit_ratio={current.get('cache_hit_ratio')}%."
        )

    if req.is_recovery:
        dur = req.duration_seconds
        dur_str = f" after {dur}s" if dur is not None else ""
        if baselines:
            facts.append(
                f"Post-recovery baseline window averages: query_exec_time_ms={baselines.get('query_exec_time_ms')}ms, "
                f"active_connections={baselines.get('active_connections')}."
            )
        return StructuredAIReport(
            incident_summary=(
                f"Database performance recovered{dur_str} at {req.detection_timestamp_utc} UTC. "
                f"All metrics previously flagged under '{req.title}' returned within configured thresholds."
            ),
            measured_facts=facts,
            potential_causes=[
                "Hypothesis: Concurrent JMeter virtual user traffic subsided or entered the recovery phase.",
                "Hypothesis: Row-level lock contention on the events table cleared after active reservation transactions completed.",
            ],
            severity_level="RECOVERY",
            investigation_steps=[
                "Compare the UTC recovery timestamp against JMeter test-log.csv start/end windows.",
                "Verify sustained stability of query_exec_time_ms, lock_waits, and commits_per_sec over the next 5 minutes.",
                "Preserve the incident timeline and JMeter .jtl report for post-test degradation comparison.",
            ],
        )

    cause_map: dict[str, list[str]] = {
        "AVAILABILITY_OUTAGE": [
            "Hypothesis: Neon PostgreSQL compute endpoint may be suspended, unreachable due to network/TLS interruption, or rejecting new connections.",
            "Hypothesis: Connection pool exhaustion or credential/DNS failure prevented the collector from establishing a session.",
        ],
        "LOCK_CONTENTION": [
            "Hypothesis: Concurrent ticket reservation updates on the same Event row caused row-level lock queuing in PostgreSQL.",
            "Hypothesis: Long-running or uncommitted transactions held locks while incoming requests waited.",
        ],
        "QUERY_DEGRADATION": [
            "Hypothesis: High query concurrency saturated Neon CPU/I/O compute capacity, inflating query execution and probe times.",
            "Hypothesis: Working-set pressure or sequential scans lowered buffer cache hit efficiency.",
        ],
        "CONNECTION_SATURATION": [
            "Hypothesis: Burst traffic from Ticket Reservation API pool exhausted available active connections on Neon.",
            "Hypothesis: Queries stalled behind locks or slow I/O, holding connections in active state longer than baseline.",
        ],
        "TRANSACTION_FAILURE": [
            "Hypothesis: High contention or depleted ticket inventory caused repeated application rollbacks (e.g., 409 conflict rollbacks or lock deadlocks).",
            "Hypothesis: Conflicting transaction update ordering triggered PostgreSQL deadlock detection.",
        ],
        "THROUGHPUT_DEGRADATION": [
            "Hypothesis: Lock contention or compute throttling slowed transaction commit rate despite active connections.",
        ],
        "STORAGE_CAPACITY": [
            "Hypothesis: Repeated test event/reservation inserts increased database size near Neon storage limits.",
        ],
    }

    causes = cause_map.get(
        req.category,
        [
            "Hypothesis: Elevated concurrent workload from JMeter/Ticket Reservation API exceeded normal database baseline.",
            "Hypothesis: Resource contention (CPU, connections, or row locks) degraded Neon PostgreSQL responsiveness.",
        ],
    )

    steps = [
        "Run read-only inspection on pg_stat_activity (state, wait_event_type, wait_event, query_start) for active/waiting queries.",
        "Inspect pg_locks WHERE NOT granted (read-only) to identify blocked vs blocking PIDs without terminating sessions.",
        "Correlate the UTC detection timestamp with Apache JMeter active virtual user count, P95 latency, and HTTP 409/500 error rate.",
        "Review Ticket Reservation API connection pool utilization and ensure test cleanup is not executed during active load.",
    ]

    sev = req.severity.upper() if req.severity.upper() in ("INFO", "WARNING", "CRITICAL") else "WARNING"
    return StructuredAIReport(
        incident_summary=(
            f"[{sev}] {req.title} detected at {req.detection_timestamp_utc} UTC "
            f"with {len(req.abnormal_metrics)} abnormal metric(s)."
        ),
        measured_facts=facts,
        potential_causes=causes,
        severity_level=sev,  # type: ignore[arg-type]
        investigation_steps=steps,
    )


def analyze_incident(req: AnalyzeRequest) -> AnalyzeResponse:
    report: StructuredAIReport | None = None
    source = "rule_based_fallback"

    if _is_valid_key(settings.ai_api_key):
        provider = _select_provider()
        try:
            if provider == "openai":
                report = _call_openai_compatible(req)
                source = f"llm_openai:{settings.openai_model}"
            else:
                report = _call_gemini(req)
                source = f"llm_gemini:{settings.ai_model}"
        except Exception as exc:
            logger.warning("LLM analysis failed (%s); falling back to rule-based engine.", exc)
            report = None

    if report is None:
        report = _rule_based_analysis(req)

    # Ensure severity reflects RECOVERY when is_recovery=True
    severity_level = "RECOVERY" if req.is_recovery else report.severity_level

    return AnalyzeResponse(
        incident_summary=report.incident_summary,
        measured_facts=report.measured_facts,
        potential_causes=report.potential_causes,
        severity_level=severity_level,  # type: ignore[arg-type]
        investigation_steps=report.investigation_steps,
        abnormal_metrics=req.abnormal_metrics,
        detection_timestamp=req.detection_timestamp_utc,
        analysis_source=source,
    )
