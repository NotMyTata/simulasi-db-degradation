import { useEffect, useRef } from "react";
import { formatDuration, formatUtcTimestamp } from "../utils/time";

export default function IncidentDialog({ incident, onClose, onAcknowledge }) {
  const dialogRef = useRef(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (incident && !dialog.open) {
      dialog.showModal();
    } else if (!incident && dialog.open) {
      dialog.close();
    }
  }, [incident]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    const handleClose = () => {
      dialog.returnValue = "";
      onClose();
    };

    dialog.addEventListener("close", handleClose);

    // Fallback for browsers lacking closedby="any"
    let pressedOutside = false;
    const isOutside = (e) => {
      const r = dialog.getBoundingClientRect();
      return (
        e.clientX < r.left ||
        e.clientX > r.right ||
        e.clientY < r.top ||
        e.clientY > r.bottom
      );
    };
    const onPointerDown = (e) => {
      pressedOutside = isOutside(e);
    };
    const onPointerUp = (e) => {
      if (pressedOutside && isOutside(e)) dialog.close();
    };

    if (!("closedBy" in HTMLDialogElement.prototype)) {
      dialog.addEventListener("pointerdown", onPointerDown);
      dialog.addEventListener("pointerup", onPointerUp);
    }

    return () => {
      dialog.removeEventListener("close", handleClose);
      dialog.removeEventListener("pointerdown", onPointerDown);
      dialog.removeEventListener("pointerup", onPointerUp);
    };
  }, [onClose]);

  const ai = incident?.ai_analysis || {};
  const rec = incident?.recovery_analysis || null;
  const durationSec =
    incident?.resolved_at_utc && incident?.detected_at_utc
      ? (new Date(incident.resolved_at_utc) - new Date(incident.detected_at_utc)) / 1000
      : null;

  return (
    <dialog
      ref={dialogRef}
      className="modal-dialog"
      aria-labelledby="incident-dialog-title"
      closedby="any"
    >
      {incident && (
        <div className="modal-content">
          <div className="modal-header">
            <div>
              <div className="modal-badges">
                <span className={`badge badge-${incident.severity.toLowerCase()}`}>
                  {incident.severity}
                </span>
                <span className={`badge badge-status-${incident.status.toLowerCase()}`}>
                  {incident.status}
                </span>
                <span className="muted-mono">{incident.category}</span>
              </div>
              <h1 id="incident-dialog-title">{incident.title}</h1>
            </div>
            <form method="dialog">
              <button type="submit" className="btn btn-ghost" autoFocus>
                Close
              </button>
            </form>
          </div>

          <div className="modal-meta-grid">
            <div>
              <span className="meta-label">Detected (UTC)</span>
              <div className="meta-val">{formatUtcTimestamp(incident.detected_at_utc)}</div>
            </div>
            <div>
              <span className="meta-label">Last Seen (UTC)</span>
              <div className="meta-val">{formatUtcTimestamp(incident.last_seen_at_utc)}</div>
            </div>
            <div>
              <span className="meta-label">Resolved (UTC)</span>
              <div className="meta-val">
                {incident.resolved_at_utc
                  ? `${formatUtcTimestamp(incident.resolved_at_utc)} (${formatDuration(durationSec)})`
                  : "Active"}
              </div>
            </div>
            <div>
              <span className="meta-label">Email Notification</span>
              <div className="meta-val">
                {incident.notification_status} ({incident.notification_count}x)
              </div>
            </div>
          </div>

          <section className="modal-section">
            <h2>AI Incident Summary</h2>
            <p className="summary-callout">
              {ai.incident_summary || "No AI summary available."}
            </p>
            {ai.analysis_source && (
              <div className="muted-mono">Source: {ai.analysis_source}</div>
            )}
          </section>

          <div className="two-col-section">
            <section className="modal-section">
              <h2>Measured Facts (Observed)</h2>
              <ul className="bullet-list">
                {(ai.measured_facts || []).map((fact, idx) => (
                  <li key={idx}>{fact}</li>
                ))}
              </ul>
            </section>

            <section className="modal-section">
              <h2>Potential Causes (Hypotheses)</h2>
              <ul className="bullet-list">
                {(ai.potential_causes || []).map((cause, idx) => (
                  <li key={idx}>{cause}</li>
                ))}
              </ul>
            </section>
          </div>

          <section className="modal-section">
            <h2>Abnormal Metrics vs Baseline</h2>
            <div className="mini-table-wrap">
              <table className="mini-table">
                <thead>
                  <tr>
                    <th>Metric</th>
                    <th>Current</th>
                    <th>Baseline</th>
                    <th>Threshold</th>
                    <th>Severity</th>
                  </tr>
                </thead>
                <tbody>
                  {(incident.abnormal_metrics || []).map((m, idx) => (
                    <tr key={idx}>
                      <td>{m.label || m.metric}</td>
                      <td>
                        <strong>{String(m.current_value)}</strong> {m.unit || ""}
                      </td>
                      <td>
                        {m.baseline_value != null ? `${m.baseline_value} ${m.unit || ""}` : "—"}
                      </td>
                      <td>{m.threshold}</td>
                      <td>
                        <span className={`badge badge-${(m.severity || "warning").toLowerCase()}`}>
                          {m.severity}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="modal-section">
            <h2>Recommended Investigation Steps (Read-Only)</h2>
            <ol className="ordered-list">
              {(ai.investigation_steps || []).map((step, idx) => (
                <li key={idx}>{step}</li>
              ))}
            </ol>
          </section>

          {rec && (
            <section className="modal-section recovery-box">
              <h2>Recovery Report</h2>
              <p>{rec.incident_summary}</p>
              <ul className="bullet-list">
                {(rec.measured_facts || []).map((fact, idx) => (
                  <li key={idx}>{fact}</li>
                ))}
              </ul>
            </section>
          )}

          <div className="modal-footer">
            {incident.status === "OPEN" && (
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => onAcknowledge(incident.id)}
              >
                Acknowledge Incident
              </button>
            )}
            <form method="dialog">
              <button type="submit" className="btn btn-secondary">
                Done
              </button>
            </form>
          </div>
        </div>
      )}
    </dialog>
  );
}
