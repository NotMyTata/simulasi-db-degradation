import html
import logging
import smtplib
from email.message import EmailMessage
from typing import Any

from app.config import settings
from app.schemas import NotifyRequest, NotifyResponse

logger = logging.getLogger("notification-mailer")

SEVERITY_COLORS = {
    "INFO": "#0284c7",
    "WARNING": "#d97706",
    "CRITICAL": "#dc2626",
    "RECOVERY": "#16a34a",
}


def _is_configured() -> tuple[bool, list[str]]:
    placeholders = (
        "your_smtp_host",
        "your_email",
        "your_email_password",
        "recipient_email",
        "example.com",
    )
    fields = [settings.smtp_host, settings.smtp_user, settings.smtp_password, settings.alert_email]
    if any(not f or not f.strip() for f in fields):
        return False, []
    if any(any(p in f.lower() for p in placeholders) for f in fields):
        return False, []
    recipients = [r.strip() for r in settings.alert_email.split(",") if r.strip()]
    return bool(recipients), recipients


def _format_plain_text(req: NotifyRequest) -> str:
    ai = req.ai_analysis or {}
    lines = [
        f"ALERT TITLE: {req.title}",
        f"SEVERITY: {req.severity}",
        f"HEALTH STATUS: {req.health_status}",
        f"DETECTION TIMESTAMP (UTC): {req.detection_timestamp_utc}",
        "",
        "=== ABNORMAL METRICS ===",
    ]
    if req.abnormal_metrics:
        for m in req.abnormal_metrics:
            lines.append(
                f"- {m.get('label', m.get('metric'))}: current={m.get('current_value')}{m.get('unit', '')} "
                f"| baseline={m.get('baseline_value')}{m.get('unit', '')} | threshold={m.get('threshold')}"
            )
    else:
        lines.append("- None (informational or recovered state)")

    lines.extend(["", "=== CURRENT VS BASELINE SNAPSHOT ==="])
    current = req.baseline_comparison.get("current", {})
    baselines = req.baseline_comparison.get("baselines", {})
    for key, cur_val in current.items():
        base_val = baselines.get(key, "N/A")
        lines.append(f"- {key}: current={cur_val} | baseline={base_val}")

    lines.extend(
        [
            "",
            "=== AI ANALYSIS ===",
            f"Summary: {ai.get('incident_summary', 'N/A')}",
            "",
            "Measured Facts:",
        ]
    )
    for fact in ai.get("measured_facts", []):
        lines.append(f"  * {fact}")

    lines.append("")
    lines.append("Potential Causes (Hypotheses):")
    for cause in ai.get("potential_causes", []):
        lines.append(f"  * {cause}")

    lines.append("")
    lines.append("Recommended Investigation Steps (Read-Only):")
    for idx, step in enumerate(ai.get("investigation_steps", []), start=1):
        lines.append(f"  {idx}. {step}")

    return "\n".join(lines)


def _format_html(req: NotifyRequest) -> str:
    esc = html.escape
    ai = req.ai_analysis or {}
    color = SEVERITY_COLORS.get(req.severity.upper(), "#334155")

    abnormal_rows = ""
    for m in req.abnormal_metrics:
        abnormal_rows += (
            "<tr>"
            f"<td style='padding:8px;border:1px solid #e2e8f0;'>{esc(str(m.get('label', m.get('metric'))))}</td>"
            f"<td style='padding:8px;border:1px solid #e2e8f0;font-weight:600;'>{esc(str(m.get('current_value')))}{esc(str(m.get('unit', '')))}</td>"
            f"<td style='padding:8px;border:1px solid #e2e8f0;'>{esc(str(m.get('baseline_value')))}{esc(str(m.get('unit', '')))}</td>"
            f"<td style='padding:8px;border:1px solid #e2e8f0;'>{esc(str(m.get('threshold', 'N/A')))}</td>"
            "</tr>"
        )
    if not abnormal_rows:
        abnormal_rows = "<tr><td colspan='4' style='padding:8px;border:1px solid #e2e8f0;color:#64748b;'>No active abnormal metrics.</td></tr>"

    current = req.baseline_comparison.get("current", {})
    baselines = req.baseline_comparison.get("baselines", {})
    baseline_rows = ""
    for key, cur_val in current.items():
        base_val = baselines.get(key, "N/A")
        baseline_rows += (
            "<tr>"
            f"<td style='padding:6px 8px;border:1px solid #e2e8f0;'>{esc(str(key))}</td>"
            f"<td style='padding:6px 8px;border:1px solid #e2e8f0;'>{esc(str(cur_val))}</td>"
            f"<td style='padding:6px 8px;border:1px solid #e2e8f0;'>{esc(str(base_val))}</td>"
            "</tr>"
        )

    def _render_list(items: list[Any], ordered: bool = False) -> str:
        if not items:
            return "<p style='color:#64748b;'>None reported.</p>"
        tag = "ol" if ordered else "ul"
        li = "".join(f"<li style='margin-bottom:4px;'>{esc(str(x))}</li>" for x in items)
        return f"<{tag} style='margin:6px 0 12px 20px;padding:0;'>{li}</{tag}>"

    return f"""<!DOCTYPE html>
<html>
<body style="font-family:Segoe UI,Arial,sans-serif;background:#f8fafc;color:#0f172a;padding:24px;">
  <div style="max-width:720px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:10px;overflow:hidden;">
    <div style="background:{color};color:#ffffff;padding:16px 24px;">
      <div style="font-size:12px;letter-spacing:0.08em;text-transform:uppercase;opacity:0.9;">Neon PostgreSQL Monitoring Alert</div>
      <h2 style="margin:4px 0 0 0;font-size:20px;">{esc(req.title)}</h2>
    </div>
    <div style="padding:20px 24px;">
      <table style="width:100%;border-collapse:collapse;margin-bottom:16px;font-size:14px;">
        <tr><td style="padding:4px 0;color:#475569;width:210px;">Severity</td><td style="font-weight:700;color:{color};">{esc(req.severity)}</td></tr>
        <tr><td style="padding:4px 0;color:#475569;">Database Health Status</td><td style="font-weight:600;">{esc(req.health_status)}</td></tr>
        <tr><td style="padding:4px 0;color:#475569;">Detection Timestamp (UTC)</td><td><code>{esc(req.detection_timestamp_utc)}</code></td></tr>
      </table>

      <h3 style="font-size:15px;margin:18px 0 8px;">Abnormal Metrics</h3>
      <table style="width:100%;border-collapse:collapse;font-size:13px;">
        <thead>
          <tr style="background:#f1f5f9;text-align:left;">
            <th style="padding:8px;border:1px solid #e2e8f0;">Metric</th>
            <th style="padding:8px;border:1px solid #e2e8f0;">Current</th>
            <th style="padding:8px;border:1px solid #e2e8f0;">Baseline</th>
            <th style="padding:8px;border:1px solid #e2e8f0;">Threshold</th>
          </tr>
        </thead>
        <tbody>{abnormal_rows}</tbody>
      </table>

      <h3 style="font-size:15px;margin:18px 0 8px;">AI Analysis Report</h3>
      <p style="background:#f8fafc;border-left:4px solid {color};padding:10px 12px;margin:0 0 12px 0;font-size:14px;">
        {esc(str(ai.get("incident_summary", "N/A")))}
      </p>
      <strong style="font-size:13px;">Measured Facts:</strong>
      {_render_list(ai.get("measured_facts", []))}
      <strong style="font-size:13px;">Potential Causes (Hypotheses):</strong>
      {_render_list(ai.get("potential_causes", []))}
      <strong style="font-size:13px;">Recommended Investigation Actions (Read-Only):</strong>
      {_render_list(ai.get("investigation_steps", []), ordered=True)}

      {("<h3 style='font-size:15px;margin:18px 0 8px;'>Current vs Baseline Snapshot</h3><table style='width:100%;border-collapse:collapse;font-size:12px;'><thead><tr style='background:#f1f5f9;text-align:left;'><th style='padding:6px 8px;border:1px solid #e2e8f0;'>Metric</th><th style='padding:6px 8px;border:1px solid #e2e8f0;'>Current</th><th style='padding:6px 8px;border:1px solid #e2e8f0;'>Baseline</th></tr></thead><tbody>" + baseline_rows + "</tbody></table>") if baseline_rows else ""}
    </div>
  </div>
</body>
</html>"""


def send_alert_email(req: NotifyRequest) -> NotifyResponse:
    configured, recipients = _is_configured()
    if not configured:
        logger.info(
            "SMTP not configured (placeholder or empty env); skipping email delivery for '%s'.",
            req.title,
        )
        return NotifyResponse(
            status="skipped_unconfigured",
            recipients=[],
            detail="SMTP credentials or ALERT_EMAIL not configured.",
        )

    msg = EmailMessage()
    msg["Subject"] = req.title
    msg["From"] = settings.smtp_from.strip() or settings.smtp_user.strip()
    msg["To"] = ", ".join(recipients)
    msg.set_content(_format_plain_text(req))
    msg.add_alternative(_format_html(req), subtype="html")

    try:
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(
                settings.smtp_host.strip(),
                settings.smtp_port,
                timeout=settings.smtp_timeout_seconds,
            ) as smtp:
                smtp.login(settings.smtp_user.strip(), settings.smtp_password)
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(
                settings.smtp_host.strip(),
                settings.smtp_port,
                timeout=settings.smtp_timeout_seconds,
            ) as smtp:
                if settings.smtp_use_tls:
                    smtp.starttls()
                smtp.login(settings.smtp_user.strip(), settings.smtp_password)
                smtp.send_message(msg)

        logger.info("Sent '%s' alert email to %s", req.title, recipients)
        return NotifyResponse(status="sent", recipients=recipients)
    except Exception as exc:
        logger.error("Failed to send SMTP alert email: %s", exc)
        return NotifyResponse(
            status="failed",
            recipients=recipients,
            detail=str(exc),
        )
