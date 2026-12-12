
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base
from app import models

from app.routers import (
    events,
    reservations,
    testing,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Convenient for the initial demonstration version.
    # Use Alembic migrations for subsequent schema changes.
    Base.metadata.create_all(bind=engine)

    yield

    engine.dispose()


app = FastAPI(
    title="Ticket Reservation API",
    description="Ticket reservation demonstration application",
    version="1.1.0",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)


app.include_router(events.router)
app.include_router(reservations.router)
app.include_router(testing.router)


@app.get("/")
def root():
    return {
        "application": "Ticket Reservation API",
        "version": "1.1.0",
        "status": "running",
    }


@app.get("/api/health")
def health():
    from sqlalchemy import text

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected",
        }

    except Exception:
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "database": "unavailable",
            },
        )
