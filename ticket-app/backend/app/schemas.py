
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict, EmailStr


class EventCreate(BaseModel):
    name: str = Field(min_length=3, max_length=255)
    description: str | None = None
    location: str = Field(min_length=2, max_length=255)
    event_date: datetime
    capacity: int = Field(gt=0, le=1000000)


class EventUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = None
    location: str | None = Field(default=None, min_length=2, max_length=255)
    event_date: datetime | None = None
    capacity: int | None = Field(default=None, gt=0, le=1000000)
    status: str | None = None


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    location: str
    event_date: datetime
    capacity: int
    available_tickets: int
    status: str
    is_test_data: bool
    created_at: datetime


class ReservationCreate(BaseModel):
    event_id: int
    customer_name: str = Field(min_length=2, max_length=255)
    customer_email: EmailStr
    ticket_quantity: int = Field(gt=0, le=20)
    idempotency_key: str = Field(default="", max_length=64)


class ReservationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    customer_name: str
    customer_email: str
    ticket_quantity: int
    status: str
    created_at: datetime


class BulkEventRequest(BaseModel):
    count: int = Field(gt=0, le=1000)
    prefix: str = Field(default="TEST", min_length=1, max_length=100)
    capacity: int = Field(default=500, gt=0, le=1000000)
