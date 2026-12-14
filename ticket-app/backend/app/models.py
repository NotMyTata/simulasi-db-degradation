
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Boolean,
    ForeignKey,
    CheckConstraint,
    Index,
    func,
)

from sqlalchemy.orm import relationship

from app.database import Base


class Event(Base):
    __tablename__ = "events"

    __table_args__ = (
        CheckConstraint(
            "capacity > 0",
            name="check_event_capacity_positive",
        ),
        CheckConstraint(
            "available_tickets >= 0",
            name="check_available_tickets_nonnegative",
        ),
        CheckConstraint(
            "available_tickets <= capacity",
            name="check_available_not_above_capacity",
        ),
        Index("ix_events_event_date", "event_date"),
        Index("ix_events_status", "status"),
    )

    id = Column(
        Integer,
        primary_key=True,
        # index=True,
    )

    name = Column(
        String(255),
        nullable=False,
    )

    description = Column(
        Text,
        nullable=True,
    )

    location = Column(
        String(255),
        nullable=False,
    )

    event_date = Column(
        DateTime(timezone=True),
        nullable=False,
    )

    capacity = Column(
        Integer,
        nullable=False,
    )

    available_tickets = Column(
        Integer,
        nullable=False,
    )

    status = Column(
        String(30),
        nullable=False,
        default="published",
    )

    is_test_data = Column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # reservations = relationship(
    #     "Reservation",
    #     back_populates="event",
    # )


class Reservation(Base):
    __tablename__ = "reservations"

    __table_args__ = (
        CheckConstraint(
            "ticket_quantity > 0",
            name="check_ticket_quantity_positive",
        ),
        CheckConstraint(
            "status IN ('confirmed', 'cancelled')",
            name="check_reservation_status",
        ),
        # Index("ix_reservations_event_id", "event_id"),
        # Index("ix_reservations_email", "customer_email"),
        # Index("ix_reservations_created_at", "created_at"),
    )

    id = Column(
        Integer,
        primary_key=True,
        # index=True,
    )

    event_id = Column(
        Integer,
        # ForeignKey(
        #     "events.id",
        #     ondelete="RESTRICT",
        # ),
        nullable=False,
    )

    customer_name = Column(
        String(255),
        nullable=False,
    )

    customer_email = Column(
        String(255),
        nullable=False,
    )

    ticket_quantity = Column(
        Integer,
        nullable=False,
    )

    status = Column(
        String(30),
        nullable=False,
        default="confirmed",
    )

    is_test_data = Column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    # event = relationship(
    #     "Event",
    #     back_populates="reservations",
    # )

    idempotency_key = Column(
        String(64),
        nullable=False,
        unique=True,
    )
