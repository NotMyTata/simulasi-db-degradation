from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.engine import (
    build_baseline_comparison,
    compute_baselines,
    get_engine_settings,
    process_snapshot,
    seed_defaults,
)
from app.models import Incident, MetricSnapshot, ThresholdConfig
from app.schemas import (
    IngestResponse,
    LatestMetricsResponse,
    MetricIngestRequest,
    MetricSnapshotResponse,
)

router = APIRouter(prefix="/api/metrics", tags=["Metrics"])


@router.post("/ingest", response_model=IngestResponse, status_code=201)
def ingest_metric_snapshot(
    payload: MetricIngestRequest,
    db: Session = Depends(get_db),
):
    return process_snapshot(db, payload)


@router.get("/latest", response_model=LatestMetricsResponse)
def get_latest_metrics(db: Session = Depends(get_db)):
    seed_defaults(db)
    cfg = get_engine_settings(db)
    rules = {
        r.metric_name: r
        for r in db.execute(select(ThresholdConfig)).scalars().all()
    }
    latest = db.execute(
        select(MetricSnapshot).order_by(desc(MetricSnapshot.collected_at_utc)).limit(1)
    ).scalar_one_or_none()

    open_count = (
        db.execute(
            select(func.count(Incident.id)).where(
                Incident.status.in_(["OPEN", "ACKNOWLEDGED"])
            )
        ).scalar_one()
        or 0
    )

    baseline_count, baselines = compute_baselines(db, cfg.baseline_window_size)

    if latest is None:
        return LatestMetricsResponse(
            snapshot=None,
            overall_health="WAITING",
            open_incidents_count=int(open_count),
            baseline_sample_count=baseline_count,
            baseline_comparison=[],
        )

    comparison = build_baseline_comparison(latest, baselines, rules)
    return LatestMetricsResponse(
        snapshot=MetricSnapshotResponse.model_validate(latest),
        overall_health=latest.health_status,
        open_incidents_count=int(open_count),
        baseline_sample_count=baseline_count,
        baseline_comparison=comparison,
    )


@router.get("/history", response_model=list[MetricSnapshotResponse])
def get_metrics_history(
    minutes: int = Query(default=60, ge=1, le=10080),
    limit: int = Query(default=300, ge=1, le=2000),
    from_utc: datetime | None = Query(default=None),
    to_utc: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
):
    stmt = select(MetricSnapshot)
    if from_utc is not None:
        stmt = stmt.where(MetricSnapshot.collected_at_utc >= from_utc)
    else:
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=minutes)
        stmt = stmt.where(MetricSnapshot.collected_at_utc >= cutoff)

    if to_utc is not None:
        stmt = stmt.where(MetricSnapshot.collected_at_utc <= to_utc)

    rows = list(
        db.execute(
            stmt.order_by(desc(MetricSnapshot.collected_at_utc)).limit(limit)
        )
        .scalars()
        .all()
    )
    rows.reverse()
    return rows
