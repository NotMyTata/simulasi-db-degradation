# Database Monitoring Application
## Technical Handoff

### 1. Project Objective

Develop an independent monitoring application to monitor Neon PostgreSQL performance in near real time.

The system must detect database performance degradation, analyze potential problems using AI, and send email alerts containing monitoring reports.

### 2. Existing Application

| Component | Technology |
|---|---|
| Frontend | React + Vite |
| Backend | FastAPI |
| Database | Neon PostgreSQL |
| ORM | SQLAlchemy |
| Deployment | Docker Compose |

The monitoring application must run independently from the Ticket Reservation App.

### 3. Proposed Architecture

Neon PostgreSQL
       |
       v
Metrics Collector
       |
       v
Metrics Storage
       |
       v
Monitoring & Detection Engine
       |
       v
AI Analysis Agent
       |
       v
Email Notification

### 4. Required Database Metrics

The collector should monitor:

| Metric | Purpose |
|---|---|
| Active connections | Connection utilization |
| Transaction commits | Transaction throughput |
| Transaction rollbacks | Failed transactions |
| Query execution time | Query performance |
| Cache hit ratio | Cache efficiency |
| Deadlocks | Transaction contention |
| Lock waits | Database contention |
| Long-running queries | Slow transactions |
| Database size | Storage utilization |
| Database availability | Connection health |

Use PostgreSQL system views such as:
- pg_stat_activity
- pg_stat_database
- pg_locks
- pg_stat_statements (if available)

Verify metric availability and permissions on Neon.

### 5. Metrics Collection

Requirements:

- Connect directly to Neon PostgreSQL.
- Use a dedicated read-only monitoring account where possible.
- Initial collection interval: 10–15 seconds.
- Store timestamped metric snapshots.
- Handle database connection failures.
- Avoid expensive monitoring queries.

### 6. Performance Degradation Detection

The monitoring engine should identify:

- Increasing query execution time.
- Unusually high active connections.
- Increasing transaction rollbacks.
- Long-running transactions.
- Lock contention.
- Deadlocks.
- Database connection failures.
- Significant throughput reduction.

Use configurable thresholds and historical baselines.

Correlate multiple metrics before classifying an incident.

### 7. AI Agent

The AI agent should analyze detected anomalies and generate:

- Incident summary.
- Abnormal metrics.
- Potential causes.
- Severity level.
- Recommended investigation steps.
- Detection timestamp.

AI-generated explanations must distinguish measured facts from possible causes.

The AI must not automatically execute database modifications.

### 8. Email Notifications

Email reports should contain:

- Alert title.
- Detection timestamp.
- Severity.
- Database health status.
- Abnormal metrics.
- Current versus baseline values.
- AI analysis.
- Recommended actions.

Severity levels:

| Level | Description |
|---|---|
| INFO | Informational |
| WARNING | Performance anomaly |
| CRITICAL | Significant degradation |
| RECOVERY | Performance recovered |

Implement alert deduplication and cooldown periods.

### 9. Deployment Requirements

The monitoring application must have its own Docker Compose deployment.

Suggested components:

- Metrics Collector
- Monitoring Backend
- Metrics Database
- Monitoring Dashboard
- AI Agent
- Email Notification Service

Database configuration:

```env
DATABASE_URL=postgresql://MONITOR_USER:PASSWORD@HOST/DBNAME?sslmode=require
```

Never commit credentials to Git.

### 10. Expected Deliverables
- Independent Docker Compose environment.
- Neon PostgreSQL metrics collector.
- Metrics storage.
- Real-time monitoring dashboard.
- Performance degradation detection.
- AI-powered analysis.
- Email alert notifications.
- Installation and configuration documentation.

### 11. Acceptance Criteria
- The application must successfully:
- Connect to Neon PostgreSQL.
- Collect metrics automatically.
- Display real-time and historical metrics.
- Detect simulated performance degradation.
- Generate AI-assisted incident reports.
- Send email notifications.
- Detect recovery.
- Run independently through Docker Compose.

### 12. Team Integration
The JMeter team will generate application workloads through the Ticket Reservation API.

The monitoring team must observe the same Neon database during those tests.

Both teams must synchronize timestamps using UTC to correlate JMeter performance results with database metrics.

**Scope:** Focus on the independent collector, monitoring dashboard, AI analysis, and email alerts. JMeter implementation belongs to the separate testing team.