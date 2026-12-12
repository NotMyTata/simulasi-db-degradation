
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import delete, select, func

from app.database import get_db
from app.models import Event, Reservation
from app.schemas import BulkEventRequest

import os

router = APIRouter(
    prefix="/api/testing",
    tags=["Testing"],
)


def ensure_testing_enabled():
    if os.getenv("TESTING_MODE", "false").lower() != "true":
        raise HTTPException(
            403,
            "Testing endpoints are disabled",
        )


@router.post("/generate-events", status_code=201)
def generate_events(
    payload: BulkEventRequest,
    db: Session = Depends(get_db),
):
    ensure_testing_enabled()

    now = datetime.now(timezone.utc)

    events = []

    for i in range(payload.count):
        events.append(
            Event(
                name=f"{payload.prefix}-{i + 1}",
                description="Generated demonstration event",
                location="Testing Location",
                event_date=now + timedelta(days=i + 1),
                capacity=payload.capacity,
                available_tickets=payload.capacity,
                status="published",
                is_test_data=True,
            )
        )

    try:
        db.add_all(events)
        db.commit()

        return {
            "message": "Sample events generated",
            "count": len(events),
        }

    except Exception:
        db.rollback()
        raise


@router.delete("/cleanup")
def cleanup_test_data(
    db: Session = Depends(get_db),
):
    ensure_testing_enabled()

    try:
        test_event_ids = select(Event.id).where(
            Event.is_test_data.is_(True)
        )

        deleted_reservations = db.execute(
            delete(Reservation).where(
                Reservation.event_id.in_(test_event_ids)
            )
        )

        deleted_events = db.execute(
            delete(Event).where(
                Event.is_test_data.is_(True)
            )
        )

        db.commit()

        return {
            "message": "Test data cleaned successfully",
            "deleted_reservations": deleted_reservations.rowcount,
            "deleted_events": deleted_events.rowcount,
        }

    except Exception:
        db.rollback()
        raise


@router.get("/summary")
def testing_summary(
    db: Session = Depends(get_db),
):
    ensure_testing_enabled()

    events = (
        db.query(func.count(Event.id))
        .filter(Event.is_test_data.is_(True))
        .scalar()
    )

    reservations = (
        db.query(func.count(Reservation.id))
        .join(Event, Reservation.event_id == Event.id)
        .filter(Event.is_test_data.is_(True))
        .scalar()
    )

    return {
        "test_events": events,
        "test_reservations": reservations,
    }
