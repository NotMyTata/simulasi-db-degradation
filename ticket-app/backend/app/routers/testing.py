from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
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
async def generate_events(
    payload: BulkEventRequest,
    db: AsyncSession = Depends(get_db),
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
        await db.commit()

        return {
            "message": "Sample events generated",
            "count": len(events),
        }

    except Exception:
        await db.rollback()
        raise


@router.delete("/cleanup")
async def cleanup_test_data(
    db: AsyncSession = Depends(get_db),
):
    ensure_testing_enabled()

    try:
        test_event_ids = select(Event.id).where(
            Event.is_test_data.is_(True)
        )

        deleted_reservations = await db.execute(
            delete(Reservation).where(
                Reservation.event_id.in_(test_event_ids)
            )
        )

        deleted_events = await db.execute(
            delete(Event).where(
                Event.is_test_data.is_(True)
            )
        )

        await db.commit()

        return {
            "message": "Test data cleaned successfully",
            "deleted_reservations": deleted_reservations.rowcount,
            "deleted_events": deleted_events.rowcount,
        }

    except Exception:
        await db.rollback()
        raise


@router.get("/summary")
async def testing_summary(
    db: AsyncSession = Depends(get_db),
):
    ensure_testing_enabled()

    events = (await db.execute(
        select(func.count(Event.id)).where(
            Event.is_test_data.is_(True)
        )
    )).scalar()

    reservations = (await db.execute(
        select(func.count(Reservation.id)).join(
            Event, Reservation.event_id == Event.id
        ).where(
            Event.is_test_data.is_(True)
        )
    )).scalar()

    return {
        "test_events": events,
        "test_reservations": reservations,
    }   