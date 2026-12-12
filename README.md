
# Database Performance Degradation Project

## 1. Project Overview

This project demonstrates database performance monitoring and degradation detection using a Ticket Reservation Application, Neon PostgreSQL, Apache JMeter, and an independent Monitoring Application.

The main objective is to simulate transaction workloads, monitor database performance in near real time, detect performance degradation, and generate AI-assisted reports with email notifications.

## 2. Project Architecture

The project consists of three independent components:

1. Ticket Reservation Application
2. Database Monitoring Application
3. JMeter Load Testing

All components interact with the same Neon PostgreSQL database where appropriate.

### Architecture Diagram

    Apache JMeter
         |
         | HTTP Requests
         v
    Ticket Reservation App
         |
         | SQL Queries
         v
    Neon PostgreSQL
         ^
         |
         | PostgreSQL Metrics
         |
    Monitoring Application
         |
         +--> Metrics Collector
         |
         +--> Metrics Storage
         |
         +--> Monitoring Engine
         |
         +--> AI Analysis Agent
         |
         +--> Email Notifications

## 3. Project Directory Structure

    database-performance-project/
    |
    +-- ticket-reservation/
    |   +-- backend/
    |   |   +-- app/
    |   |   +-- sql/
    |   |   +-- Dockerfile
    |   |   +-- requirements.txt
    |   |
    |   +-- frontend/
    |   |   +-- src/
    |   |   +-- Dockerfile
    |   |   +-- package.json
    |   |
    |   +-- docker-compose.yml
    |   +-- .env
    |
    +-- monitoring-app/
    |   +-- collector/
    |   +-- backend/
    |   +-- frontend/
    |   +-- ai-agent/
    |   +-- notifications/
    |   +-- docker-compose.yml
    |   +-- .env
    |
    +-- jmeter-testing/
    |   +-- test-plans/
    |   +-- results/
    |   +-- README.md
    |
    +-- documentation/
        +-- MONITORING_TEAM.md
        +-- JMETER_TESTING_TEAM.md

## 4. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React + Vite |
| Backend | FastAPI |
| ORM | SQLAlchemy |
| Main Database | Neon PostgreSQL |
| Containerization | Docker |
| Container Orchestration | Docker Compose |
| Load Testing | Apache JMeter |
| AI Analysis | AI Agent / LLM |
| Notifications | Email / SMTP |

## 5. Component 1: Ticket Reservation Application

### Purpose

A simple event ticket reservation application used to generate database transactions and simulate real-world application workloads.

### Features

- Create new events.
- Edit existing events.
- Delete events.
- View available events.
- Reserve tickets using customer name and email.
- View reservations.
- Cancel reservations.
- Generate sample testing events.
- Clean up testing data.
- Display application/database connection status.

### Application Architecture

    React Frontend
         |
         | HTTP API
         v
    FastAPI Backend
         |
         | SQLAlchemy
         v
    Neon PostgreSQL

### Run the Application

Navigate to the ticket reservation directory:

    cd ticket-reservation

Build and start containers:

    docker compose up --build -d

Check container status:

    docker compose ps

View logs:

    docker compose logs -f

### Access

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://localhost:8000 |
| Swagger API Docs | http://localhost:8000/docs |

### Environment Configuration

Create a `.env` file in the ticket-reservation directory.

    DATABASE_URL=your_neon_connection_string

Keep database credentials private and never commit `.env` to Git.

## 6. Component 2: Database Monitoring Application

### Purpose

An independent application that monitors Neon PostgreSQL performance and detects database performance degradation.

### Main Responsibilities

- Collect PostgreSQL metrics.
- Store historical performance data.
- Display monitoring information in a dashboard.
- Detect abnormal database behavior.
- Analyze detected anomalies using AI.
- Generate incident reports.
- Send email notifications.
- Identify database recovery.

### Required Metrics

| Metric | Purpose |
|---|---|
| Active Connections | Monitor connection utilization |
| Transaction Commits | Monitor transaction throughput |
| Transaction Rollbacks | Identify failed transactions |
| Query Execution Time | Identify slow queries |
| Cache Hit Ratio | Evaluate cache efficiency |
| Deadlocks | Detect transaction conflicts |
| Lock Waits | Identify database contention |
| Long-running Queries | Identify slow transactions |
| Database Size | Monitor storage utilization |
| Database Availability | Monitor connection health |

### Monitoring Architecture

    Neon PostgreSQL
         |
         v
    Metrics Collector
         |
         v
    Metrics Storage
         |
         v
    Monitoring Engine
         |
         v
    AI Analysis Agent
         |
         v
    Email Notifications

### Run the Application

Navigate to the monitoring directory:

    cd monitoring-app

Build and start containers:

    docker compose up --build -d

Check container status:

    docker compose ps

View logs:

    docker compose logs -f

### Environment Configuration

Create a `.env` file inside monitoring-app.

    DATABASE_URL=your_neon_connection_string

    SMTP_HOST=your_smtp_host
    SMTP_PORT=587
    SMTP_USER=your_email
    SMTP_PASSWORD=your_email_password
    ALERT_EMAIL=recipient_email

    AI_API_KEY=your_ai_api_key

Use a dedicated read-only PostgreSQL account for monitoring wherever possible.

### Important Notes

- Monitoring must operate independently from the ticket application.
- Initial metric collection interval: 10–15 seconds.
- Use configurable thresholds.
- Avoid expensive monitoring queries.
- Implement alert deduplication and cooldown periods.
- AI analysis must distinguish measured facts from hypotheses.

## 7. Component 3: Apache JMeter Testing

### Purpose

Generate concurrent HTTP requests against the Ticket Reservation API to evaluate application and database performance.

### Testing Scenarios

| Scenario | Virtual Users | Duration |
|---|---:|---|
| Baseline | 10 | 5 minutes |
| Moderate Load | 50 | 10 minutes |
| High Concurrency | 100 | 10 minutes |
| Recovery | 10 | 5 minutes |

These are initial test configurations. Coordinate load limits before execution against the shared Neon database.

### Metrics to Record

- Average response time.
- Median response time.
- P90 response time.
- P95 response time.
- P99 response time.
- HTTP throughput.
- Error rate.
- Active virtual users.
- Connection time.

### Expected Results

Store test results in the following directory:

    jmeter-testing/
    |
    +-- test-plans/
    |   +-- baseline.jmx
    |   +-- moderate-load.jmx
    |   +-- high-concurrency.jmx
    |   +-- recovery.jmx
    |
    +-- results/
        +-- baseline.jtl
        +-- moderate-load.jtl
        +-- high-concurrency.jtl
        +-- recovery.jtl

Generate HTML reports for each test scenario.

## 8. Docker Deployment Architecture

The project uses two independent Docker Compose deployments.

### Ticket Reservation

    ticket-reservation/
        |
        +-- docker-compose.yml
                |
                +-- Frontend Container
                |
                +-- Backend Container
                        |
                        v
                  Neon PostgreSQL

### Monitoring Application

    monitoring-app/
        |
        +-- docker-compose.yml
                |
                +-- Collector Container
                |
                +-- Monitoring Backend
                |
                +-- Metrics Storage
                |
                +-- Frontend Container
                |
                +-- AI Agent
                |
                +-- Notification Service

Both applications connect independently to Neon PostgreSQL.

JMeter communicates with the Ticket Reservation API through HTTP.

## 9. Running the Complete Project

### Step 1: Start Ticket Reservation

    cd ticket-reservation
    docker compose up --build -d

### Step 2: Start Monitoring

Open another terminal:

    cd monitoring-app
    docker compose up --build -d

### Step 3: Prepare Testing Data

Use the Ticket Reservation interface to generate sample events.

Verify that sufficient ticket capacity is available.

### Step 4: Start Monitoring

Confirm that:

- Neon PostgreSQL connection is successful.
- Metrics are being collected.
- Dashboard is receiving metrics.
- Email notification configuration is working.

### Step 5: Execute JMeter Tests

Run the baseline, moderate-load, and high-concurrency scenarios.

Record test start and end timestamps in UTC.

### Step 6: Analyze Results

Compare JMeter results with database monitoring metrics.

Evaluate:

- Response time changes.
- Transaction throughput.
- Connection utilization.
- Lock contention.
- Query performance.
- Error rates.
- Database recovery.

## 10. Team Responsibilities

| Team | Responsibilities |
|---|---|
| Ticket App Team | Maintain the reservation application and API |
| Monitoring Team | Develop metrics collector, dashboard, AI analysis, and email alerts |
| JMeter Team | Develop test plans, execute workloads, and report results |

### Integration Requirements

All teams must coordinate testing schedules.

The Monitoring Team must monitor the same Neon database used by the Ticket Reservation Application.

The JMeter Team must provide timestamps and performance reports.

Use UTC timestamps to correlate database metrics and load-testing results.

## 11. Project Success Criteria

The project is considered successful when:

1. The Ticket Reservation Application operates correctly.
2. JMeter can generate concurrent reservation transactions.
3. Neon PostgreSQL metrics are collected automatically.
4. Database performance anomalies can be detected.
5. The monitoring dashboard displays historical and current metrics.
6. AI generates useful incident analysis.
7. Email notifications are delivered.
8. Database recovery can be identified.
9. Monitoring operates independently from the ticket application.

## 12. Important Considerations

- Never expose database credentials in source code.
- Do not run cleanup while JMeter tests are active.
- Use dedicated testing data.
- Prefer read-only monitoring credentials.
- Avoid uncontrolled workloads against Neon.
- Preserve JMeter results for comparison.
- Keep Docker Compose deployments independent.
- Verify API schemas before changing frontend or backend integrations.

---

Project: Database Performance Degradation Monitoring

Database: Neon PostgreSQL

Application: Ticket Reservation

Monitoring: Independent Docker Compose Deployment

Load Testing: Apache JMeter
