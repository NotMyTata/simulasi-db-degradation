# Neon PostgreSQL Monitoring Application

Independent Docker Compose monitoring stack for observing **Neon PostgreSQL** performance in near real time (UTC), detecting database degradation, generating read-only AI incident diagnostics, and sending SMTP email alerts (`INFO`, `WARNING`, `CRITICAL`, `RECOVERY`).

## Architecture

```text
Neon PostgreSQL (Target DB)
       │  (read-only polls every 10–15s, UTC)
       ▼
  collector/ ──▶ backend/ (FastAPI + SQLAlchemy + Detection Engine) ──▶ metrics-db (PostgreSQL)
                     │                        │
                     ▼                        ▼
                 ai-agent/              notifications/ (SMTP Email)
                     │
                     ▼
                 frontend/ (React + Vite Dashboard on :5174)
```

## Monitored Metrics (10 Core Indicators)

| Metric | Source View | Fallback / Notes |
|---|---|---|
| Active Connections | `pg_stat_activity` | Includes total, idle, idle-in-transaction, and `max_connections` |
| Transaction Commits | `pg_stat_database` | Cumulative `xact_commit` + interval `commits_per_sec` |
| Transaction Rollbacks | `pg_stat_database` | Cumulative `xact_rollback` + `rollbacks_per_sec` & `rollback_ratio_pct` |
| Query Execution Time | `pg_stat_statements` | Gracefully falls back to `pg_stat_activity` + probe RTT if unavailable |
| Cache Hit Ratio | `pg_stat_database` | `blks_hit / (blks_hit + blks_read) * 100` |
| Deadlocks | `pg_stat_database` | Cumulative `deadlocks` + interval `deadlocks_delta` |
| Lock Waits | `pg_locks` + `pg_stat_activity` | Ungranted locks & sessions waiting on `Lock` |
| Long-running Queries | `pg_stat_activity` | Active queries exceeding `LONG_RUNNING_QUERY_THRESHOLD_SECONDS` |
| Database Size | `pg_database_size()` | Stored in bytes and MB |
| Database Availability | `SELECT 1` probe | Connection failure marks availability `false` without crashing collector |

## Quick Start (Docker Compose)

1. Copy `.env.example` to `.env` inside `monitoring-app/` and fill in your credentials:
   ```bash
   cp .env.example .env
   ```
2. Build and start all 6 containers independently from `ticket-app`:
   ```bash
   cd monitoring-app
   docker compose up --build -d
   ```
3. Check service status and logs:
   ```bash
   docker compose ps
   docker compose logs -f collector backend
   ```

## Service Endpoints

| Service | URL | Notes |
|---|---|---|
| Monitoring Dashboard | http://localhost:5174 | React + Vite UI served via Nginx |
| Monitoring Backend API | http://localhost:8001 | Swagger docs at http://localhost:8001/docs |
| AI Analysis Agent | http://localhost:8002 | `POST /analyze` |
| Email Notifications | http://localhost:8003 | `POST /notify` |

> Ports `8001` and `5174` are intentionally separate from `ticket-app` (`8000` and `5173`) so both Docker Compose stacks can run simultaneously.

## Detection Engine & AI Safety

- **Configurable Thresholds & Baseline**: Update warning/critical thresholds, `alert_cooldown_seconds`, `baseline_window_size`, and `recovery_consecutive_samples` via the UI (**Thresholds & Alerts**) or `PUT /api/thresholds`.
- **Deduplication & Cooldown**: Open incidents deduplicate by category and suppress duplicate email alerts during the cooldown window unless severity escalates (e.g., `WARNING` → `CRITICAL`).
- **Recovery Detection**: After consecutive healthy polls (`recovery_consecutive_samples`), open incidents transition to `RESOLVED`, generate an AI recovery summary, and dispatch a `RECOVERY` email.
- **Read-Only AI Guarantee**: The AI agent strictly separates **Measured Facts** from **Potential Causes (Hypotheses)** and only recommends read-only SQL/observability checks.
