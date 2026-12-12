from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, EmailStr


class TicketTypeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price: Decimal
    quota: int
    available: int


class EventResponse(BaseModel):
    id: int
    name: str
    description: str | None
    location: str
    event_date: datetime
    status: str
    ticket_types: list[TicketTypeResponse]


class ReservationCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=150)
    customer_email: EmailStr
    ticket_type_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=10)


class ReservationResponse(BaseModel):
    reservation_code: str
    customer_name: str
    customer_email: str
    status: str
    quantity: int
    total_amount: Decimal
    created_at: datetime