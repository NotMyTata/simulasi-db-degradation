
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import update, select, func

from app.database import get_db
from app.models import Event, Reservation
from app.schemas import ReservationCreate, ReservationResponse

router = APIRouter(
    prefix="/api/reservations",
    tags=["Reservations"],
)


@router.get("", response_model=list[ReservationResponse])
def get_reservations(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return (
        db.query(Reservation)
        .order_by(Reservation.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.post(
    "",
    response_model=ReservationResponse,
    status_code=201,
)
def create_reservation(
    payload: ReservationCreate,
    db: Session = Depends(get_db),
):
    try:
        # Atomic capacity reduction.
        # Only one request can claim the same remaining ticket.
        statement = (
            update(Event)
            .where(
                Event.id == payload.event_id,
                Event.status == "published",
                Event.available_tickets >= payload.ticket_quantity,
            )
            .values(
                available_tickets=(
                    Event.available_tickets
                    - payload.ticket_quantity
                )
            )
            .returning(Event.id)
        )

        result = db.execute(statement).scalar_one_or_none()

        if result is None:
            event_exists = db.execute(
                select(Event.id).where(
                    Event.id == payload.event_id
                )
            ).scalar_one_or_none()

            if event_exists is None:
                raise HTTPException(404, "Event not found")

            raise HTTPException(
                409,
                "Event unavailable or insufficient tickets",
            )

        reservation = Reservation(
            event_id=payload.event_id,
            customer_name=payload.customer_name,
            customer_email=str(payload.customer_email),
            ticket_quantity=payload.ticket_quantity,
            status="confirmed",
            is_test_data=False,
        )

        db.add(reservation)
        db.commit()
        db.refresh(reservation)

        return reservation

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise


@router.delete("/{reservation_id}")
def cancel_reservation(
    reservation_id: int,
    db: Session = Depends(get_db),
):
    try:
        # Atomically transition confirmed -> cancelled.
        statement = (
            update(Reservation)
            .where(
                Reservation.id == reservation_id,
                Reservation.status == "confirmed",
            )
            .values(status="cancelled")
            .returning(
                Reservation.event_id,
                Reservation.ticket_quantity,
            )
        )

        result = db.execute(statement).first()

        if result is None:
            db.rollback()

            raise HTTPException(
                404,
                "Active reservation not found",
            )

        event_id, quantity = result

        db.execute(
            update(Event)
            .where(Event.id == event_id)
            .values(
                available_tickets=(
                    Event.available_tickets + quantity
                )
            )
        )

        db.commit()

        return {
            "message": "Reservation cancelled",
            "reservation_id": reservation_id,
            "tickets_returned": quantity,
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise
