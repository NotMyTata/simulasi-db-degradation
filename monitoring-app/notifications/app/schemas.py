from typing import Any, Literal

from pydantic import BaseModel, Field


class NotifyRequest(BaseModel):
    alert_type: Literal["INFO", "WARNING", "CRITICAL", "RECOVERY"]
    title: str
    detection_timestamp_utc: str
    severity: str
    health_status: str
    abnormal_metrics: list[dict[str, Any]] = Field(default_factory=list)
    baseline_comparison: dict[str, Any] = Field(default_factory=dict)
    ai_analysis: dict[str, Any] = Field(default_factory=dict)


class NotifyResponse(BaseModel):
    status: str
    recipients: list[str]
    detail: str | None = None
