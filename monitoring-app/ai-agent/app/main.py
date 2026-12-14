from fastapi import FastAPI

from app.analyzer import analyze_incident
from app.config import settings
from app.schemas import AnalyzeRequest, AnalyzeResponse

app = FastAPI(
    title="Database Monitoring AI Analysis Agent",
    description="Read-only LLM incident and recovery analyzer separating measured facts from hypotheses.",
    version="1.0.0",
)


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "provider": settings.ai_provider,
        "model": settings.ai_model,
    }


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(payload: AnalyzeRequest):
    return analyze_incident(payload)
