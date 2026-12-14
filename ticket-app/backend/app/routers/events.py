from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update, select, func

from app.database import get_db
from app.models import Event, Reservation
from app.schemas import EventCreate, EventUpdate, EventResponse

router = APIRouter(
    prefix="/api/events",
    tags=["Events"],
)


@router.get("", response_model=list[EventResponse])
async def get_events(
    search: str | None = None,
    status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Event)

    if search:
        stmt = stmt.where(Event.name.ilike(f"%{search}%"))

    if status:
        stmt = stmt.where(Event.status == status)

    stmt = stmt.order_by(Event.event_date.desc()).offset(offset).limit(limit)

    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: int,
    db: AsyncSession = Depends(get_db),
):
    event = await db.get(Event, event_id)

    if not event:
        raise HTTPException(404, "Event not found")

    return event


@router.post("", response_model=EventResponse, status_code=201)
async def create_event(
    payload: EventCreate,
    db: AsyncSession = Depends(get_db),
):
    event = Event(
        **payload.model_dump(),
        available_tickets=payload.capacity,
        status="published",
        is_test_data=False,
    )

    db.add(event)
    await db.commit()
    await db.refresh(event)

    return event


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: int,
    payload: EventUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Event).where(Event.id == event_id).with_for_update()
    )
    event = result.scalar_one_or_none()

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
                409, "Capacity cannot be lower than reserved tickets"
            )

        event.available_tickets = updates["capacity"] - reserved

    for key, value in updates.items():
        setattr(event, key, value)

    await db.commit()
    await db.refresh(event)

    return event


@router.delete("/{event_id}")
async def delete_event(
    event_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Event).where(Event.id == event_id).with_for_update()
    )
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(404, "Event not found")

    count_result = await db.execute(
        select(func.count(Reservation.id)).where(
            Reservation.event_id == event_id
        )
    )
    reservation_count = count_result.scalar()

    if reservation_count:
        event.status = "archived"
        await db.commit()

        return {
            "message": "Event archived because reservation history exists",
            "event_id": event_id,
        }

    await db.delete(event)
    await db.commit()

    return {
        "message": "Event deleted successfully",
        "event_id": event_id,
    }   