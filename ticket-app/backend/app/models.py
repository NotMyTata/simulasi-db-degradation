from sqlalchemy import (
    BigInteger,
    String,
    Text,
    Integer,
    Numeric,
    ForeignKey,
    CheckConstraint,
    DateTime,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(200), nullable=False
    )

    description: Mapped[str | None] = mapped_column(Text)

    location: Mapped[str] = mapped_column(
        String(200), nullable=False
    )

    event_date: Mapped[object] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20), default="published"
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    ticket_types = relationship(
        "TicketType", back_populates="event"
    )


class TicketType(Base):
    __tablename__ = "ticket_types"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True
    )

    event_id: Mapped[int] = mapped_column(
        ForeignKey("events.id"), nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    price: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False
    )

    quota: Mapped[int] = mapped_column(Integer)

    available: Mapped[int] = mapped_column(Integer)

    event = relationship(
        "Event", back_populates="ticket_types"
    )


class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True
    )

    reservation_code: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False
    )

    customer_name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    customer_email: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20), default="confirmed"
    )

    total_amount: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class ReservationItem(Base):
    __tablename__ = "reservation_items"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True
    )

    reservation_id: Mapped[int] = mapped_column(
        ForeignKey("reservations.id"), nullable=False
    )

    ticket_type_id: Mapped[int] = mapped_column(
        ForeignKey("ticket_types.id"), nullable=False
    )

    quantity: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    unit_price: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False
    )