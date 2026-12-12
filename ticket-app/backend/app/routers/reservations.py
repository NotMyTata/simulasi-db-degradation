import uuid

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.orm import Session
from sqlalchemy import select, update, func

from ..db import get_db
from ..models import TicketType, Reservation, ReservationItem
from ..schemas import (
    ReservationCreate,
    ReservationResponse
)

router = APIRouter(
    prefix="/api/reservations",
    tags=["Reservations"]
)


@router.post(
    "",
    response_model=ReservationResponse,
    status_code=201
)
def create_reservation(
    payload: ReservationCreate,
    db: Session = Depends(get_db)
):
    try:
        with db.begin():

            # Atomic inventory update.
            # Only succeeds if sufficient tickets exist.
            statement = (
                update(TicketType)
                .where(
                    TicketType.id == payload.ticket_type_id,
                    TicketType.available >= payload.quantity
                )
                .values(
                    available=TicketType.available - payload.quantity
                )
                .returning(
                    TicketType.id,
                    TicketType.price
                )
            )

            ticket = db.execute(statement).first()

            if not ticket:
                raise HTTPException(
                    status_code=409,
                    detail="Ticket unavailable or insufficient quota"
                )

            total = ticket.price * payload.quantity

            code = (
                "EVT-" + uuid.uuid4().hex[:12].upper()
            )

            reservation = Reservation(
                reservation_code=code,
                customer_name=payload.customer_name,
                customer_email=str(payload.customer_email),
                status="confirmed",
                total_amount=total
            )

            db.add(reservation)
            db.flush()

            item = ReservationItem(
                reservation_id=reservation.id,
                ticket_type_id=ticket.id,
                quantity=payload.quantity,
                unit_price=ticket.price
            )

            db.add(item)
            db.flush()

            result = {
                "reservation_code": code,
                "customer_name": payload.customer_name,
                "customer_email": str(payload.customer_email),
                "status": "confirmed",
                "quantity": payload.quantity,
                "total_amount": total,
                "created_at": reservation.created_at
            }

        return result

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise


@router.post("/{reservation_code}/cancel")
def cancel_reservation(
    reservation_code: str = Path(min_length=5),
    db: Session = Depends(get_db)
):
    try:
        with db.begin():
            reservation = db.execute(
                select(Reservation)
                .where(
                    Reservation.reservation_code == reservation_code
                )
                .with_for_update()
            ).scalar_one_or_none()

            if not reservation:
                raise HTTPException(
                    status_code=404,
                    detail="Reservation not found"
                )

            if reservation.status != "confirmed":
                raise HTTPException(
                    status_code=409,
                    detail="Reservation already cancelled"
                )

            items = db.execute(
                select(ReservationItem)
                .where(
                    ReservationItem.reservation_id == reservation.id
                )
            ).scalars().all()

            for item in items:
                db.execute(
                    update(TicketType)
                    .where(TicketType.id == item.ticket_type_id)
                    .values(
                        available=TicketType.available + item.quantity
                    )
                )

            reservation.status = "cancelled"

        return {
            "reservation_code": reservation_code,
            "status": "cancelled",
            "message": "Reservation cancelled successfully"
        }

    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise