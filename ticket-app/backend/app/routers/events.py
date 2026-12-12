
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import Event, Reservation
from app.schemas import EventCreate, EventUpdate, EventResponse

router = APIRouter(
    prefix="/api/events",
    tags=["Events"],
)


@router.get("", response_model=list[EventResponse])
def get_events(
    search: str | None = None,
    status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Event)

    if search:
        query = query.filter(
            Event.name.ilike(f"%{search}%")
        )

    if status:
        query = query.filter(Event.status == status)

    return (
        query.order_by(Event.event_date.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.get("/{event_id}", response_model=EventResponse)
def get_event(
    event_id: int,
    db: Session = Depends(get_db),
):
    event = db.get(Event, event_id)

    if not event:
        raise HTTPException(404, "Event not found")

    return event


@router.post(
    "",
    response_model=EventResponse,
    status_code=201,
)
def create_event(
    payload: EventCreate,
    db: Session = Depends(get_db),
):
    event = Event(
        **payload.model_dump(),
        available_tickets=payload.capacity,
        status="published",
        is_test_data=False,
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    return event


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    payload: EventUpdate,
    db: Session = Depends(get_db),
):
    event = (
        db.query(Event)
        .filter(Event.id == event_id)
        .with_for_update()
        .first()
    )

    if not event:
        raise HTTPException(404, "Event not found")

    updates = payload.model_dump(exclude_unset=True)

    if "status" in updates:
        if updates["status"] not in ("published", "archived"):
            raise HTTPException(400, "Invalid event status")

    if "capacity" in updates:
        reserved = event.capacity - event.available_tickets

        if updates["capacity"] < reserved:
            raise HTTPException(
                409,
                "Capacity cannot be lower than reserved tickets",
            )

        event.available_tickets = updates["capacity"] - reserved

    for key, value in updates.items():
        setattr(event, key, value)

    db.commit()
    db.refresh(event)

    return event


@router.delete("/{event_id}")
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
):
    event = (
        db.query(Event)
        .filter(Event.id == event_id)
        .with_for_update()
        .first()
    )

    if not event:
        raise HTTPException(404, "Event not found")

    reservation_count = (
        db.query(func.count(Reservation.id))
        .filter(Reservation.event_id == event_id)
        .scalar()
    )

    if reservation_count:
        event.status = "archived"
        db.commit()

        return {
            "message": "Event archived because reservation history exists",
            "event_id": event_id,
        }

    db.delete(event)
    db.commit()

    return {
        "message": "Event deleted successfully",
        "event_id": event_id,
    }
