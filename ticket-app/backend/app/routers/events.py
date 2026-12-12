from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select

from ..db import get_db
from ..models import Event
from ..schemas import EventResponse

router = APIRouter(prefix="/api/events", tags=["Events"])


@router.get("", response_model=list[EventResponse])
def get_events(db: Session = Depends(get_db)):
    statement = (
        select(Event)
        .options(selectinload(Event.ticket_types))
        .where(Event.status == "published")
        .order_by(Event.event_date.asc())
    )

    return db.scalars(statement).all()


@router.get("/{event_id}", response_model=EventResponse)
def get_event(
    event_id: int,
    db: Session = Depends(get_db)
):
    statement = (
        select(Event)
        .options(selectinload(Event.ticket_types))
        .where(
            Event.id == event_id,
            Event.status == "published"
        )
    )

    event = db.scalars(statement).first()

    if not event:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    return event