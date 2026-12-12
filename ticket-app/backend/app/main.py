import os
import time
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from .routers import events, reservations

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ticket-api")

app = FastAPI(
    title="Event Ticket Reservation API",
    version="1.0.0"
)

origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)


@app.middleware("http")
async def request_metrics(request: Request, call_next):
    start = time.perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        duration_ms = (time.perf_counter() - start) * 1000

        logger.info(
            "request method=%s path=%s status=%s duration_ms=%.2f",
            request.method,
            request.url.path,
            status_code,
            duration_ms
        )


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "ticket-api"
    }


app.include_router(events.router)
app.include_router(reservations.router)