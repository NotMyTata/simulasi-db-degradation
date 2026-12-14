import { useCallback, useEffect, useMemo, useState } from "react";
import IncidentDialog from "./components/IncidentDialog";
import MetricChart from "./components/MetricChart";
import ThresholdsDialog from "./components/ThresholdsDialog";
import { api } from "./services/api";
import { formatDuration, formatUtcTimestamp } from "./utils/time";

function getSystemDark() {
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false;
}

function getEffectiveTheme() {
  try {
    const stored = localStorage.getItem("color-scheme");
    if (stored === "light" || stored === "dark") return stored;
  } catch {
    // Ignore storage errors
  }
  return getSystemDark() ? "dark" : "light";
}

function applyMetaColorScheme(value) {
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta) {
    meta.content = value || "light dark";
  }
}

export default function App() {
  const [latest, setLatest] = useState(null);
  const [history, setHistory] = useState([]);
  const [incidents, setIncidents] = useState([]);
  const [thresholdsBundle, setThresholdsBundle] = useState(null);
  const [windowMinutes, setWindowMinutes] = useState(60);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");

  const [selectedIncident, setSelectedIncident] = useState(null);
  const [thresholdsOpen, setThresholdsOpen] = useState(false);
  const [severityFilter, setSeverityFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [utcClock, setUtcClock] = useState(() => formatUtcTimestamp(new Date().toISOString()));
  const [renderedTheme, setRenderedTheme] = useState(() => getEffectiveTheme());

  useEffect(() => {
    const timer = setInterval(() => {
      setUtcClock(formatUtcTimestamp(new Date().toISOString()));
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    const mql = window.matchMedia?.("(prefers-color-scheme: dark)");
    const syncTheme = () => setRenderedTheme(getEffectiveTheme());
    mql?.addEventListener?.("change", syncTheme);
    const onStorage = (e) => {
      if (e.key === "color-scheme") {
        applyMetaColorScheme(e.newValue || "light dark");
        syncTheme();
      }
    };
    window.addEventListener("storage", onStorage);
    return () => {
      mql?.removeEventListener?.("change", syncTheme);
      window.removeEventListener("storage", onStorage);
    };
  }, []);

  const toggleTheme = () => {
    const currentRendered = getEffectiveTheme();
    const target = currentRendered === "dark" ? "light" : "dark";
    const systemPref = getSystemDark() ? "dark" : "light";
    try {
      if (target === systemPref) {
        localStorage.removeItem("color-scheme");
        applyMetaColorScheme("light dark");
      } else {
        localStorage.setItem("color-scheme", target);
        applyMetaColorScheme(target);
      }
    } catch {
      applyMetaColorScheme(target);
    }
    setRenderedTheme(target);
  };

  const loadData = useCallback(async () => {
    try {
      const [latestData, historyData, incidentsData, threshData] = await Promise.all([
        api.getLatestMetrics(),
        api.getMetricsHistory(windowMinutes, 300),
        api.getIncidents(statusFilter, severityFilter),
        api.getThresholds(),
      ]);
      setLatest(latestData);
      setHistory(historyData);
      setIncidents(incidentsData);
      setThresholdsBundle(threshData);
      setErrorMsg("");
    } catch (err) {
      setErrorMsg(err.message || "Failed to fetch monitoring data.");
    } finally {
      setLoading(false);
    }
  }, [windowMinutes, statusFilter, severityFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    if (!autoRefresh) return undefined;
    const id = setInterval(loadData, 10000);
    return () => clearInterval(id);
  }, [autoRefresh, loadData]);

  const thresholdMap = useMemo(() => {
    const map = {};
    for (const r of thresholdsBundle?.thresholds || []) {
      map[r.metric_name] = r;
    }
    return map;
  }, [thresholdsBundle]);

  const comparisonMap = useMemo(() => {
    const map = {};
    for (const item of latest?.baseline_comparison || []) {
      map[item.metric] = item;
    }
    return map;
  }, [latest]);

  const snap = latest?.snapshot || null;
  const overallHealth = latest?.overall_health || "WAITING";

  const handleAcknowledge = async (id) => {
    const updated = await api.acknowledgeIncident(id);
    setSelectedIncident(updated);
    await loadData();
  };

  const handleSaveThresholds = async (payload) => {
    const updated = await api.updateThresholds(payload);
    setThresholdsBundle(updated);
    await loadData();
  };

  const kpiCards = [
    {
      key: "database_availability",
      label: "Database Availability",
      value: snap ? (snap.database_availability ? "UP" : "DOWN") : "—",
      sub: snap?.probe_latency_ms != null ? `Probe: ${snap.probe_latency_ms} ms` : snap?.collection_error || "Awaiting poll",
      status: snap ? (snap.database_availability ? "NORMAL" : "CRITICAL") : "NORMAL",
    },
    {
      key: "active_connections",
      label: "Active Connections",
      value: snap ? `${snap.active_connections}` : "—",
      sub: snap ? `Total: ${snap.total_connections} / Max: ${snap.max_connections}` : "",
      status: comparisonMap.active_connections?.status || "NORMAL",
      delta: comparisonMap.active_connections?.delta_pct,
    },
    {
      key: "commits_per_sec",
      label: "Transaction Commits",
      value: snap ? `${snap.commits_per_sec.toFixed(2)} /s` : "—",
      sub: snap ? `Total: ${snap.transaction_commits.toLocaleString()}` : "",
      status: comparisonMap.commits_per_sec?.status || "NORMAL",
      delta: comparisonMap.commits_per_sec?.delta_pct,
    },
    {
      key: "rollbacks_per_sec",
      label: "Transaction Rollbacks",
      value: snap ? `${snap.rollbacks_per_sec.toFixed(2)} /s` : "—",
      sub: snap ? `Ratio: ${snap.rollback_ratio_pct.toFixed(1)}% (Total: ${snap.transaction_rollbacks})` : "",
      status: comparisonMap.rollback_ratio_pct?.status || "NORMAL",
      delta: comparisonMap.rollback_ratio_pct?.delta_pct,
    },
    {
      key: "query_exec_time_ms",
      label: "Query Execution Time",
      value: snap ? `${snap.query_exec_time_ms.toFixed(1)} ms` : "—",
      sub: snap
        ? snap.pg_stat_statements_available
          ? `pg_stat_statements (Max: ${snap.max_query_exec_time_ms.toFixed(1)} ms)`
          : "Fallback: pg_stat_activity / probe"
        : "",
      status: comparisonMap.query_exec_time_ms?.status || "NORMAL",
      delta: comparisonMap.query_exec_time_ms?.delta_pct,
    },
    {
      key: "cache_hit_ratio",
      label: "Cache Hit Ratio",
      value: snap ? `${snap.cache_hit_ratio.toFixed(2)}%` : "—",
      sub: "Target >= 95%",
      status: comparisonMap.cache_hit_ratio?.status || "NORMAL",
      delta: comparisonMap.cache_hit_ratio?.delta_pct,
    },
    {
      key: "deadlocks_delta",
      label: "Deadlocks",
      value: snap ? `${snap.deadlocks_delta}` : "—",
      sub: snap ? `Cumulative: ${snap.deadlocks}` : "",
      status: comparisonMap.deadlocks_delta?.status || "NORMAL",
    },
    {
      key: "lock_waits",
      label: "Lock Waits",
      value: snap ? `${snap.lock_waits}` : "—",
      sub: "Ungranted locks / Lock waits",
      status: comparisonMap.lock_waits?.status || "NORMAL",
    },
    {
      key: "long_running_queries",
      label: "Long-running Queries",
      value: snap ? `${snap.long_running_queries}` : "—",
      sub: snap ? `Max active: ${snap.max_query_duration_seconds.toFixed(2)} s` : "",
      status: comparisonMap.long_running_queries?.status || "NORMAL",
    },
    {
      key: "database_size_mb",
      label: "Database Size",
      value: snap ? `${snap.database_size_mb.toFixed(2)} MB` : "—",
      sub: snap?.database_name ? `DB: ${snap.database_name}` : "",
      status: comparisonMap.database_size_mb?.status || "NORMAL",
    },
  ];

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-left">
          <div className={`health-pill health-${overallHealth.toLowerCase()}`}>
            <span className="pulse-dot" />
            {overallHealth}
          </div>
          <div>
            <h1>Neon PostgreSQL Monitor</h1>
            <div className="topbar-subtitle">
              <span>UTC Clock: <code>{utcClock}</code></span>
              {snap && (
                <span>
                  Last Poll: <code>{formatUtcTimestamp(snap.collected_at_utc)}</code>
                </span>
              )}
              <span>Open Incidents: <strong>{latest?.open_incidents_count ?? 0}</strong></span>
            </div>
          </div>
        </div>

        <div className="topbar-actions">
          <select
            aria-label="History time window"
            value={windowMinutes}
            onChange={(e) => setWindowMinutes(Number(e.target.value))}
          >
            <option value={15}>Last 15 min</option>
            <option value={60}>Last 1 hour</option>
            <option value={360}>Last 6 hours</option>
            <option value={1440}>Last 24 hours</option>
          </select>

          <button
            type="button"
            className={`btn ${autoRefresh ? "btn-secondary active-toggle" : "btn-ghost"}`}
            onClick={() => setAutoRefresh((v) => !v)}
          >
            {autoRefresh ? "Live: 10s" : "Paused"}
          </button>

          <button type="button" className="btn btn-secondary" onClick={loadData}>
            Refresh
          </button>

          <button
            type="button"
            className="btn btn-primary"
            onClick={() => setThresholdsOpen(true)}
          >
            Thresholds & Alerts
          </button>

          <button
            type="button"
            className="btn btn-ghost"
            onClick={toggleTheme}
            aria-label={`Switch to ${renderedTheme === "dark" ? "light" : "dark"} theme`}
          >
            {renderedTheme === "dark" ? "Light" : "Dark"}
          </button>
        </div>
      </header>

      {errorMsg && (
        <div className="banner banner-error" role="alert">
          Backend error: {errorMsg}
        </div>
      )}

      {snap && !snap.pg_stat_statements_available && (
        <div className="banner banner-info">
          <code>pg_stat_statements</code> is not enabled/accessible on the target Neon database; query execution time is using graceful fallback (<code>pg_stat_activity</code> + probe latency).
        </div>
      )}

      {snap?.collection_error && (
        <div className="banner banner-error" role="alert">
          Collector Notice: {snap.collection_error}
        </div>
      )}

      <main className="main-content">
        {/* 10 Mandatory Metrics KPI Grid */}
        <section aria-labelledby="kpi-heading">
          <div className="section-head">
            <h2 id="kpi-heading">Real-Time Database Metrics (10 Core Indicators)</h2>
            <span className="muted-mono">
              Baseline samples: {latest?.baseline_sample_count ?? 0}
            </span>
          </div>

          <div className="kpi-grid">
            {kpiCards.map((card) => (
              <article
                key={card.key}
                className={`kpi-card kpi-${card.status.toLowerCase()}`}
              >
                <div className="kpi-top">
                  <span className="kpi-label">{card.label}</span>
                  {card.delta != null && (
                    <span
                      className={`delta-chip ${
                        card.delta > 25 ? "delta-up" : card.delta < -25 ? "delta-down" : ""
                      }`}
                    >
                      {card.delta > 0 ? `+${card.delta}%` : `${card.delta}%`} vs base
                    </span>
                  )}
                </div>
                <div className="kpi-value">{loading && !snap ? "..." : card.value}</div>
                <div className="kpi-sub">{card.sub}</div>
              </article>
            ))}
          </div>
        </section>

        {/* Historical Time-Series Charts */}
        <section aria-labelledby="charts-heading">
          <div className="section-head">
            <h2 id="charts-heading">Historical Performance Trends (UTC)</h2>
            <span className="muted-mono">{history.length} snapshots plotted</span>
          </div>

          <div className="charts-grid">
            <MetricChart
              title="Query Execution Time & Probe Latency (ms)"
              unit=" ms"
              data={history}
              warningLine={thresholdMap.query_exec_time_ms?.warning_threshold}
              criticalLine={thresholdMap.query_exec_time_ms?.critical_threshold}
              series={[
                { key: "query_exec_time_ms", label: "Query Exec (ms)", color: "#2563eb" },
                { key: "probe_latency_ms", label: "Probe RTT (ms)", color: "#06b6d4" },
              ]}
            />
            <MetricChart
              title="Active Connections & Lock Waits"
              unit=""
              data={history}
              warningLine={thresholdMap.active_connections?.warning_threshold}
              criticalLine={thresholdMap.active_connections?.critical_threshold}
              series={[
                { key: "active_connections", label: "Active Conns", color: "#8b5cf6" },
                { key: "lock_waits", label: "Lock Waits", color: "#ef4444" },
                { key: "long_running_queries", label: "Long Queries", color: "#f59e0b" },
              ]}
            />
            <MetricChart
              title="Transaction Throughput: Commits vs Rollbacks (/sec)"
              unit=" /s"
              data={history}
              series={[
                { key: "commits_per_sec", label: "Commits/s", color: "#16a34a" },
                { key: "rollbacks_per_sec", label: "Rollbacks/s", color: "#dc2626" },
              ]}
            />
            <MetricChart
              title="Buffer Cache Hit Ratio (%)"
              unit="%"
              data={history}
              minZero={false}
              warningLine={thresholdMap.cache_hit_ratio?.warning_threshold}
              criticalLine={thresholdMap.cache_hit_ratio?.critical_threshold}
              series={[
                { key: "cache_hit_ratio", label: "Cache Hit %", color: "#0ea5e9" },
              ]}
            />
          </div>
        </section>

        {/* Current vs Baseline Comparison Table */}
        <section aria-labelledby="baseline-table-caption">
          <div className="section-head">
            <h2 id="baseline-table-caption">Current vs Historical Baseline Comparison</h2>
          </div>

          <div
            tabIndex={0}
            role="region"
            aria-labelledby="baseline-table-caption"
            className="table-wrapper"
          >
            <table className="data-table baseline-table">
              <thead>
                <tr>
                  <th>Metric</th>
                  <th>Current Value</th>
                  <th>Baseline Mean</th>
                  <th>Delta (%)</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {(latest?.baseline_comparison || []).length === 0 ? (
                  <tr>
                    <td colSpan={5} className="empty-cell">
                      No baseline comparison available yet.
                    </td>
                  </tr>
                ) : (
                  (latest?.baseline_comparison || []).map((row) => (
                    <tr key={row.metric}>
                      <th>{row.label}</th>
                      <td>
                        <strong>
                          {typeof row.current_value === "boolean"
                            ? row.current_value
                              ? "UP"
                              : "DOWN"
                            : row.current_value ?? "—"}
                        </strong>{" "}
                        {row.unit !== "bool" ? row.unit : ""}
                      </td>
                      <td>
                        {row.baseline_value != null
                          ? `${row.baseline_value} ${row.unit !== "bool" ? row.unit : ""}`
                          : "—"}
                      </td>
                      <td>
                        {row.delta_pct != null
                          ? `${row.delta_pct > 0 ? "+" : ""}${row.delta_pct}%`
                          : "—"}
                      </td>
                      <td>
                        <span className={`badge badge-${row.status.toLowerCase()}`}>
                          {row.status}
                        </span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>

        {/* Incidents & Alert History Table */}
        <section aria-labelledby="incidents-table-caption">
          <div className="section-head">
            <h2 id="incidents-table-caption">Incident & Alert History (AI Diagnostics)</h2>
            <div className="filter-row">
              <select
                aria-label="Filter incidents by status"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
              >
                <option value="">All Statuses</option>
                <option value="OPEN">OPEN</option>
                <option value="ACKNOWLEDGED">ACKNOWLEDGED</option>
                <option value="RESOLVED">RESOLVED</option>
              </select>
              <select
                aria-label="Filter incidents by severity"
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
              >
                <option value="">All Severities</option>
                <option value="CRITICAL">CRITICAL</option>
                <option value="WARNING">WARNING</option>
                <option value="INFO">INFO</option>
              </select>
            </div>
          </div>

          <div
            tabIndex={0}
            role="region"
            aria-labelledby="incidents-table-caption"
            className="table-wrapper"
          >
            <table className="data-table incidents-table">
              <thead>
                <tr>
                  <th>Incident</th>
                  <th>Severity</th>
                  <th>Status</th>
                  <th>Detected (UTC)</th>
                  <th>Duration / Resolved</th>
                  <th>Email Alert</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {incidents.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="empty-cell">
                      No incidents recorded matching the active filters.
                    </td>
                  </tr>
                ) : (
                  incidents.map((inc) => {
                    const dur =
                      inc.resolved_at_utc && inc.detected_at_utc
                        ? (new Date(inc.resolved_at_utc) - new Date(inc.detected_at_utc)) / 1000
                        : null;
                    return (
                      <tr key={inc.id}>
                        <th>
                          <div className="inc-title">{inc.title}</div>
                          <div className="inc-summary">
                            {inc.ai_analysis?.incident_summary || inc.category}
                          </div>
                        </th>
                        <td>
                          <span className={`badge badge-${inc.severity.toLowerCase()}`}>
                            {inc.severity}
                          </span>
                        </td>
                        <td>
                          <span
                            className={`badge badge-status-${inc.status.toLowerCase()}`}
                          >
                            {inc.status}
                          </span>
                        </td>
                        <td>
                          <code>{formatUtcTimestamp(inc.detected_at_utc)}</code>
                        </td>
                        <td>
                          {inc.resolved_at_utc
                            ? `${formatDuration(dur)} (${formatUtcTimestamp(inc.resolved_at_utc)})`
                            : "Ongoing"}
                        </td>
                        <td>
                          <span className="muted-mono">
                            {inc.notification_status} ({inc.notification_count}x)
                          </span>
                        </td>
                        <td>
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => setSelectedIncident(inc)}
                          >
                            Inspect AI Report
                          </button>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </section>
      </main>

      <IncidentDialog
        incident={selectedIncident}
        onClose={() => setSelectedIncident(null)}
        onAcknowledge={handleAcknowledge}
      />

      <ThresholdsDialog
        open={thresholdsOpen}
        thresholdsBundle={thresholdsBundle}
        onClose={() => setThresholdsOpen(false)}
        onSave={handleSaveThresholds}
        onSendTestEmail={api.sendTestNotification}
      />
    </div>
  );
}
