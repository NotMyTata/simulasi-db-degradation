from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clients import send_email_notification
from app.database import get_db
from app.engine import get_engine_settings, seed_defaults
from app.models import ThresholdConfig
from app.schemas import (
    EngineSettingsResponse,
    ThresholdConfigResponse,
    ThresholdsBundleResponse,
    ThresholdsBundleUpdate,
)

router = APIRouter(prefix="/api", tags=["Settings"])


@router.get("/thresholds", response_model=ThresholdsBundleResponse)
def get_thresholds(db: Session = Depends(get_db)):
    seed_defaults(db)
    thresholds = list(
        db.execute(select(ThresholdConfig).order_by(ThresholdConfig.id))
        .scalars()
        .all()
    )
    engine_cfg = get_engine_settings(db)
    return ThresholdsBundleResponse(
        thresholds=[ThresholdConfigResponse.model_validate(t) for t in thresholds],
        engine_settings=EngineSettingsResponse.model_validate(engine_cfg),
    )


@router.put("/thresholds", response_model=ThresholdsBundleResponse)
def update_thresholds(
    payload: ThresholdsBundleUpdate,
    db: Session = Depends(get_db),
):
    seed_defaults(db)
    rules = {
        r.metric_name: r
        for r in db.execute(select(ThresholdConfig)).scalars().all()
    }
    for item in payload.thresholds:
        rule = rules.get(item.metric_name)
        if rule is not None:
            rule.warning_threshold = item.warning_threshold
            rule.critical_threshold = item.critical_threshold
            rule.enabled = item.enabled

    if payload.engine_settings is not None:
        cfg = get_engine_settings(db)
        cfg.alert_cooldown_seconds = payload.engine_settings.alert_cooldown_seconds
        cfg.baseline_window_size = payload.engine_settings.baseline_window_size
        cfg.recovery_consecutive_samples = (
            payload.engine_settings.recovery_consecutive_samples
        )

    db.commit()
    return get_thresholds(db)


@router.post("/notifications/test")
def trigger_test_notification():
    now_utc = datetime.now(timezone.utc).isoformat()
    status = send_email_notification(
        {
            "alert_type": "INFO",
            "title": "[INFO] Monitoring System Test Alert",
            "detection_timestamp_utc": now_utc,
            "severity": "INFO",
            "health_status": "HEALTHY",
            "abnormal_metrics": [],
            "baseline_comparison": {
                "baseline_sample_count": 0,
                "baselines": {},
                "current": {},
            },
            "ai_analysis": {
                "incident_summary": "Manual SMTP connectivity verification triggered from Monitoring Dashboard.",
                "measured_facts": [
                    f"Test alert initiated at {now_utc} (UTC).",
                ],
                "potential_causes": [
                    "Operator-triggered notification verification.",
                ],
                "investigation_steps": [
                    "Confirm email delivery in ALERT_EMAIL inbox.",
                ],
            },
        }
    )
    return {"status": status, "timestamp_utc": now_utc}
