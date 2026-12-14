from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update, select

from app.database import get_db
from app.models import Event, Reservation
from app.schemas import ReservationCreate, ReservationResponse

router = APIRouter(
    prefix="/api/reservations",
    tags=["Reservations"],
)


@router.get("", response_model=list[ReservationResponse])
async def get_reservations(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Reservation)
        .order_by(Reservation.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return result.scalars().all()


@router.post("", response_model=ReservationResponse, status_code=201)
async def create_reservation(
    payload: ReservationCreate,
    db: AsyncSession = Depends(get_db),
):
    try:
        # Idempotency check
        existing = await db.execute(
            select(Reservation).where(
                Reservation.idempotency_key == payload.idempotency_key
            )
        )
        if existing.scalar_one_or_none():
            return existing.scalar_one()

        # Atomic capacity reduction
        statement = (
            update(Event)
            .where(
                Event.id == payload.event_id,
                Event.status == "published",
                Event.available_tickets >= payload.ticket_quantity,
            )
            .values(
                available_tickets=(
                    Event.available_tickets - payload.ticket_quantity
                )
            )
            .returning(Event.id)
        )

        result = (await db.execute(statement)).scalar_one_or_none()

        if result is None:
            event_exists = await db.execute(
                select(Event.id).where(Event.id == payload.event_id)
            ).scalar_one_or_none()

            if event_exists is None:
                raise HTTPException(404, "Event not found")

            raise HTTPException(
                409, "Event unavailable or insufficient tickets"
            )

        reservation = Reservation(
            event_id=payload.event_id,
            customer_name=payload.customer_name,
            customer_email=str(payload.customer_email),
            ticket_quantity=payload.ticket_quantity,
            status="confirmed",
            is_test_data=False,
            idempotency_key=payload.idempotency_key,
        )

        db.add(reservation)
        await db.commit()
        await db.refresh(reservation)
        return reservation

    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        raise


@router.delete("/{reservation_id}")
async def cancel_reservation(
    reservation_id: int,
    db: AsyncSession = Depends(get_db),
):
    try:
        statement = (
            update(Reservation)
            .where(
                Reservation.id == reservation_id,
                Reservation.status == "confirmed",
            )
            .values(status="cancelled")
            .returning(Reservation.event_id, Reservation.ticket_quantity)
        )

        result = (await db.execute(statement)).first()

        if result is None:
            await db.rollback()
            raise HTTPException(404, "Active reservation not found")

        event_id, quantity = result

        await db.execute(
            update(Event)
            .where(Event.id == event_id)
            .values(
                available_tickets=Event.available_tickets + quantity
            )
        )

        await db.commit()
        return {
            "message": "Reservation cancelled",
            "reservation_id": reservation_id,
            "tickets_returned": quantity,
        }

    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        raise   