from typing import Any, Literal

from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    category: str
    title: str
    severity: str
    detection_timestamp_utc: str
    abnormal_metrics: list[dict[str, Any]] = Field(default_factory=list)
    baseline_comparison: dict[str, Any] = Field(default_factory=dict)
    pg_stat_statements_available: bool = False
    is_recovery: bool = False
    duration_seconds: int | None = None


class StructuredAIReport(BaseModel):
    incident_summary: str = Field(
        description="Concise summary of the database incident or recovery event."
    )
    measured_facts: list[str] = Field(
        description="Strictly observed quantitative metrics, thresholds, and UTC timestamps from telemetry. No speculation."
    )
    potential_causes: list[str] = Field(
        description="Clearly framed hypotheses for why the anomaly or recovery occurred."
    )
    severity_level: Literal["INFO", "WARNING", "CRITICAL", "RECOVERY"] = Field(
        description="Assigned severity level."
    )
    investigation_steps: list[str] = Field(
        description="Read-only diagnostic steps for engineers. Never mutate or write to the database."
    )


class AnalyzeResponse(StructuredAIReport):
    abnormal_metrics: list[dict[str, Any]] = Field(default_factory=list)
    detection_timestamp: str
    analysis_source: str
