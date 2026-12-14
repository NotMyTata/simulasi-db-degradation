from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.engine import seed_defaults
from app.routers import incidents, metrics, settings as settings_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_defaults(db)
    yield
    engine.dispose()


app = FastAPI(
    title="Neon PostgreSQL Monitoring Backend",
    description="Metrics storage, baseline & threshold detection engine, and dashboard API",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.include_router(metrics.router)
app.include_router(incidents.router)
app.include_router(settings_router.router)


@app.get("/")
def root():
    return {
        "application": "Neon PostgreSQL Monitoring Backend",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/api/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "healthy", "storage": "connected"}
    except Exception as exc:
        return {"status": "unhealthy", "storage": str(exc)}
