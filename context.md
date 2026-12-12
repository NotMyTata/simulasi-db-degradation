
# Project Context: Database Performance Degradation Monitoring Ecosystem

## 1. Project Overview

Build an ecosystem to monitor and detect Database Performance Degradation using Neon Cloud PostgreSQL.

### Problem Statement
An enterprise company experiences database instability:
- Application transactions become slower.
- Users experience request timeouts.
- Query execution latency increases.
- Database connections become congested.
- Transaction failures and rollbacks increase.
- Database performance is difficult to monitor in real time.

### Main Objective
Develop a real-time Database Performance Monitoring and Alerting ecosystem with AI-assisted incident analysis and automated email notifications.

---

## 2. System Architecture

The system consists of TWO independent applications deployed using Docker.

### Application 1: Ticket Reservation App

Purpose: Generate realistic database transactions and workloads.

Features:
- Display available events.
- View event details.
- View ticket availability.
- Reserve tickets.
- View reservation status.
- Cancel reservations.

Restrictions:
- No payment functionality.
- Users can only make ticket reservations.

Suggested technology:
- Frontend: React + Vite
- Backend: Python FastAPI
- Database: Neon PostgreSQL

Suggested database tables:
- events
- ticket_types
- reservations
- reservation_items

Important:
- Use PostgreSQL transactions.
- Prevent ticket overselling.
- Use atomic inventory updates or row-level locking.
- Instrument transaction execution time.
- Record successful and failed requests.

### Application 2: Database Monitoring App

Purpose: Monitor Neon PostgreSQL performance, detect degradation, analyze incidents, and send email alerts.

Core components:

1. Metrics Collector
   - Collect PostgreSQL statistics.
   - Monitor active connections.
   - Monitor transactions.
   - Collect query performance metrics.
   - Collect application telemetry.

2. Performance Analyzer
   - Calculate average latency.
   - Calculate P95 and P99 latency.
   - Calculate transactions per second (TPS).
   - Calculate transaction error rates.
   - Monitor connection utilization.
   - Detect performance degradation.

3. AI Agent
   - Analyze detected anomalies.
   - Identify possible root causes.
   - Correlate metrics and transaction behavior.
   - Generate incident reports.
   - Recommend investigation steps.

4. Monitoring Dashboard
   - Real-time database health.
   - Transaction performance.
   - Query performance.
   - Connection monitoring.
   - Historical performance.
   - Incident history.

5. Email Alert System
   - Send automatic notifications.
   - Include incident severity.
   - Include abnormal metrics.
   - Include AI-generated analysis.
   - Include recommended investigation steps.

Important:
AI must not independently modify the database.
AI analysis must distinguish evidence from suspected causes.

---

## 3. Infrastructure Architecture

### Docker Application 1
Ticket Reservation:
- ticket-web
- ticket-api

### Docker Application 2
Database Monitoring:
- monitor-collector
- monitor-analyzer
- monitor-ai-agent
- monitor-dashboard
- monitor-alert
- prometheus
- grafana

### Shared Infrastructure
- Neon Cloud PostgreSQL
- Separate database credentials and roles.
- Prometheus for metrics storage.
- Grafana for visualization.

Both applications must be independently deployable.

Preferred deployment:
Two separate Docker Compose configurations.

---

## 4. Monitoring Metrics

### Query Performance
- Average query latency.
- P95 latency.
- P99 latency.
- Slow queries.
- Query execution frequency.

### Transaction Performance
- Transactions per second.
- Successful transactions.
- Failed transactions.
- Commit rate.
- Rollback rate.
- Transaction duration.
- Request timeout rate.

### Connection Monitoring
- Active connections.
- Idle connections.
- Waiting connections.
- Connection utilization.

### Database Health
- Deadlocks.
- Lock waits.
- Cache hit ratio.
- Database reads and writes.

### Infrastructure
- CPU utilization.
- Memory utilization.
- Compute usage.
- Storage usage.

Use PostgreSQL statistics, Neon monitoring, and application-level instrumentation.

Useful PostgreSQL sources:
- pg_stat_activity
- pg_stat_database
- pg_stat_statements

Use periodic snapshots and calculate counter deltas for TPS and other cumulative statistics.

---

## 5. Database Degradation Detection

Implement three approaches:

### A. Threshold-Based Detection
Detect when metrics exceed configured warning and critical thresholds.

### B. Baseline-Based Detection
Compare current performance with historical normal performance.

### C. Anomaly Detection
Detect unusual patterns in:
- Query latency.
- TPS.
- Transaction failures.
- Connection utilization.
- Rollbacks.
- Database resource usage.

Start with rolling averages and standard deviations.
Optionally implement Isolation Forest later.

---

## 6. AI Agent Workflow

Expected workflow:

Metrics Collector
    -> Metrics Aggregator
    -> Degradation Detection
    -> Incident Context Collection
    -> AI Agent Analysis
    -> Incident Report Generation
    -> Email Notification

AI incident report should contain:

- Incident title.
- Severity.
- Detection timestamp.
- Database status.
- Abnormal metrics.
- Possible causes.
- Affected transactions.
- Recommended investigation steps.

AI should be read-only and must not execute database modifications.

---

## 7. Dashboard Pages

1. Overview Dashboard
   - Database health.
   - Latency.
   - TPS.
   - Error rate.
   - CPU and memory.

2. Transaction Monitoring
   - Successful transactions.
   - Failed transactions.
   - Commit and rollback.
   - Transaction duration.
   - Timeouts.

3. Query Performance
   - Slow queries.
   - Execution duration.
   - Query frequency.
   - Top expensive queries.

4. Alert Center
   - Warning and critical alerts.
   - Incident history.
   - AI analysis.
   - Notification status.

5. Performance Analytics
   - Historical metrics.
   - Degradation trends.
   - Before/after optimization.
   - Anomaly history.

---

## 8. Suggested Technology Stack

- Frontend: React + Vite
- Backend: Python FastAPI
- Database: Neon PostgreSQL
- Containerization: Docker + Docker Compose
- Metrics Collection: Python
- Metrics Storage: Prometheus
- Visualization: Grafana
- AI Agent: OpenAI API
- Email: SMTP Gmail
- Anomaly Detection: Python / Scikit-learn

---

## 9. Project Implementation Phases

Phase 1:
Build Ticket Reservation App.

Phase 2:
Implement application-level database instrumentation.

Phase 3:
Build Database Monitoring Collector.

Phase 4:
Implement Performance Analyzer and Degradation Detection.

Phase 5:
Build Monitoring Dashboard.

Phase 6:
Implement AI Agent and automated email reports.

Phase 7:
Conduct database degradation experiments.

---

## 10. Degradation Experiments

Simulate:
- Increasing concurrent reservations.
- Increasing database size.
- Slow and inefficient queries.
- Connection pressure.
- Transaction contention.
- Long-running transactions.

Evaluate:
- Average latency.
- P95 and P99 latency.
- TPS.
- Error rate.
- Timeout rate.
- Connection utilization.
- Alert detection time.
- AI analysis accuracy.

Use a separate Neon test branch and synthetic data.

---

## 11. Current Project Decisions

The following architecture has been established:

- Two separate applications.
- Two independently deployable Docker environments.
- Shared Neon Cloud PostgreSQL infrastructure.
- Ticket reservation is the source of transaction workloads.
- Monitoring application independently collects and analyzes metrics.
- AI Agent generates incident analysis.
- Email delivers automated AI-generated incident reports.

Technology selections are still pending final confirmation.

---

## 12. Next Development Task

Start implementation with:

1. Finalize technology stack.
2. Design repository structure.
3. Create two Docker Compose configurations.
4. Design Neon PostgreSQL schema.
5. Implement Ticket Reservation App.
6. Implement database metrics instrumentation.

Continue from this architecture without redesigning the project from scratch.
