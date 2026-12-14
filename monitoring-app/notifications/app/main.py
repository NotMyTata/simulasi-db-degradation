from fastapi import FastAPI

from app.config import settings
from app.mailer import _is_configured, send_alert_email
from app.schemas import NotifyRequest, NotifyResponse

app = FastAPI(
    title="Database Monitoring Email Notification Service",
    description="Sends INFO, WARNING, CRITICAL, and RECOVERY alert emails via SMTP.",
    version="1.0.0",
)


@app.get("/health")
def health():
    configured, recipients = _is_configured()
    return {
        "status": "healthy",
        "smtp_configured": configured,
        "smtp_host": settings.smtp_host,
        "recipient_count": len(recipients),
    }


@app.post("/notify", response_model=NotifyResponse)
def notify(payload: NotifyRequest):
    return send_alert_email(payload)
