import { useEffect, useRef, useState } from "react";

export default function ThresholdsDialog({
  open,
  thresholdsBundle,
  onClose,
  onSave,
  onSendTestEmail,
}) {
  const dialogRef = useRef(null);
  const [rules, setRules] = useState([]);
  const [engineCfg, setEngineCfg] = useState({
    alert_cooldown_seconds: 180,
    baseline_window_size: 20,
    recovery_consecutive_samples: 2,
  });
  const [saving, setSaving] = useState(false);
  const [testStatus, setTestStatus] = useState("");

  useEffect(() => {
    if (thresholdsBundle) {
      setRules(thresholdsBundle.thresholds.map((t) => ({ ...t })));
      setEngineCfg({ ...thresholdsBundle.engine_settings });
    }
  }, [thresholdsBundle]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    const handleClose = () => {
      dialog.returnValue = "";
      onClose();
    };
    dialog.addEventListener("close", handleClose);
    return () => dialog.removeEventListener("close", handleClose);
  }, [onClose]);

  const handleRuleChange = (idx, field, value) => {
    setRules((prev) =>
      prev.map((r, i) => (i === idx ? { ...r, [field]: value } : r))
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await onSave({
        thresholds: rules.map((r) => ({
          metric_name: r.metric_name,
          warning_threshold: Number(r.warning_threshold),
          critical_threshold: Number(r.critical_threshold),
          enabled: Boolean(r.enabled),
        })),
        engine_settings: {
          alert_cooldown_seconds: Number(engineCfg.alert_cooldown_seconds),
          baseline_window_size: Number(engineCfg.baseline_window_size),
          recovery_consecutive_samples: Number(engineCfg.recovery_consecutive_samples),
        },
      });
      onClose();
    } finally {
      setSaving(false);
    }
  };

  const handleTestEmail = async () => {
    setTestStatus("Sending test alert...");
    try {
      const res = await onSendTestEmail();
      setTestStatus(`Result: ${res.status} (${res.timestamp_utc})`);
    } catch (err) {
      setTestStatus(`Error: ${err.message}`);
    }
  };

  return (
    <dialog
      ref={dialogRef}
      className="modal-dialog modal-wide"
      aria-labelledby="thresholds-dialog-title"
      closedby="any"
    >
      <div className="modal-content">
        <div className="modal-header">
          <div>
            <h1 id="thresholds-dialog-title">Detection Thresholds & Alert Policy</h1>
            <p className="muted-text">
              Configure warning/critical thresholds, rolling baseline window, cooldown, and recovery rules.
            </p>
          </div>
          <form method="dialog">
            <button type="submit" className="btn btn-ghost">
              Close
            </button>
          </form>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="engine-grid">
            <label className="field">
              <span>Alert Cooldown (seconds)</span>
              <input
                type="number"
                min={10}
                max={86400}
                value={engineCfg.alert_cooldown_seconds}
                onChange={(e) =>
                  setEngineCfg((c) => ({ ...c, alert_cooldown_seconds: e.target.value }))
                }
              />
            </label>
            <label className="field">
              <span>Baseline Window (samples)</span>
              <input
                type="number"
                min={5}
                max={200}
                value={engineCfg.baseline_window_size}
                onChange={(e) =>
                  setEngineCfg((c) => ({ ...c, baseline_window_size: e.target.value }))
                }
              />
            </label>
            <label className="field">
              <span>Recovery Streak (healthy polls)</span>
              <input
                type="number"
                min={1}
                max={20}
                value={engineCfg.recovery_consecutive_samples}
                onChange={(e) =>
                  setEngineCfg((c) => ({
                    ...c,
                    recovery_consecutive_samples: e.target.value,
                  }))
                }
              />
            </label>
          </div>

          <div className="mini-table-wrap">
            <table className="mini-table">
              <thead>
                <tr>
                  <th>Metric</th>
                  <th>Op</th>
                  <th>Warning</th>
                  <th>Critical</th>
                  <th>Enabled</th>
                </tr>
              </thead>
              <tbody>
                {rules.map((r, idx) => (
                  <tr key={r.metric_name}>
                    <td>
                      <strong>{r.display_name}</strong>
                      <div className="muted-mono">{r.unit}</div>
                    </td>
                    <td>
                      <code>{r.operator === "lte" ? "<=" : ">="}</code>
                    </td>
                    <td>
                      <input
                        type="number"
                        step="any"
                        className="input-compact"
                        value={r.warning_threshold}
                        onChange={(e) =>
                          handleRuleChange(idx, "warning_threshold", e.target.value)
                        }
                      />
                    </td>
                    <td>
                      <input
                        type="number"
                        step="any"
                        className="input-compact"
                        value={r.critical_threshold}
                        onChange={(e) =>
                          handleRuleChange(idx, "critical_threshold", e.target.value)
                        }
                      />
                    </td>
                    <td>
                      <input
                        type="checkbox"
                        checked={r.enabled}
                        onChange={(e) =>
                          handleRuleChange(idx, "enabled", e.target.checked)
                        }
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="modal-footer modal-footer-between">
            <div className="test-email-box">
              <button
                type="button"
                className="btn btn-secondary"
                onClick={handleTestEmail}
              >
                Send Test Email Alert
              </button>
              {testStatus && <span className="muted-mono">{testStatus}</span>}
            </div>
            <div className="footer-actions">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={onClose}
              >
                Cancel
              </button>
              <button type="submit" className="btn btn-primary" disabled={saving}>
                {saving ? "Saving..." : "Save Configuration"}
              </button>
            </div>
          </div>
        </form>
      </div>
    </dialog>
  );
}
