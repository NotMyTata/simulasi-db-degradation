# Apache JMeter Load Testing
## Technical Handoff

### 1. Project Objective

Test the Ticket Reservation Application under different workloads using Apache JMeter.

The objective is to evaluate application performance, transaction handling, concurrency, and Neon PostgreSQL behavior.

Testing results will be shared with the Database Monitoring Team to validate performance degradation detection.

### 2. Application Architecture

| Component | Technology |
|---|---|
| Frontend | React + Vite |
| Backend | FastAPI |
| Database | Neon PostgreSQL |
| ORM | SQLAlchemy |
| Deployment | Docker Compose |
| Load Testing | Apache JMeter |

JMeter communicates with FastAPI through HTTP APIs, not directly with PostgreSQL.

### 3. API Information

Base URL:

http://localhost:8000

#### Event Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/events | Retrieve events |
| GET | /api/events/{id} | Event details |
| POST | /api/events | Create event |
| PUT | /api/events/{id} | Update event |
| DELETE | /api/events/{id} | Delete/archive event |

#### Reservation Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/reservations | Retrieve reservations |
| POST | /api/reservations | Create reservation |
| DELETE | /api/reservations/{id} | Cancel reservation |

#### Testing Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/testing/generate-events | Generate test events |
| GET | /api/testing/summary | Check test data |
| DELETE | /api/testing/cleanup | Clean test data |

API documentation:

http://localhost:8000/docs

Testing endpoints require:

```env
TESTING_MODE=true
```

### 4. Reservation Request

Use this JSON body for POST `/api/reservations`:

    {
      "event_id": 1,
      "customer_name": "JMeter User 001",
      "customer_email": "jmeter001@example.com",
      "ticket_quantity": 1
    }

Expected responses:

| HTTP Status | Meaning |
|---|---|
| 201 | Reservation successful |
| 404 | Event not found |
| 409 | Insufficient tickets or unavailable event |
| 422 | Invalid request |
| 500 | Internal server error |

HTTP 409 is a business-level rejection, not necessarily an application failure.

### 5. Test Scenarios

#### Scenario A: Baseline

Establish normal application performance.

| Parameter | Value |
|---|---|
| Virtual Users | 10 |
| Ramp-up | 30 seconds |
| Duration | 5 minutes |

#### Scenario B: Moderate Load

Evaluate performance under increased traffic.

| Parameter | Value |
|---|---|
| Virtual Users | 50 |
| Ramp-up | 60 seconds |
| Duration | 10 minutes |

#### Scenario C: High Concurrency

Evaluate transaction contention and performance degradation.

| Parameter | Value |
|---|---|
| Virtual Users | 100 |
| Ramp-up | 60 seconds |
| Duration | 10 minutes |

#### Scenario D: Recovery

Evaluate performance after reducing workload.

| Parameter | Value |
|---|---|
| Virtual Users | 10 |
| Ramp-up | 10 seconds |
| Duration | 5 minutes |

These are initial test configurations. Coordinate load limits with the project owner before execution against Neon.

### 6. JMeter Test Plan Structure

    Test Plan
    |
    +-- User Defined Variables
    |   +-- BASE_URL
    |   +-- EVENT_ID
    |
    +-- HTTP Request Defaults
    |
    +-- HTTP Header Manager
    |   +-- Content-Type: application/json
    |
    +-- Thread Group
        |
        +-- GET Events
        |
        +-- JSON Extractor
        |   +-- Extract event ID
        |
        +-- POST Reservation
        |   +-- Unique customer name
        |   +-- Unique email
        |   +-- Ticket quantity
        |
        +-- Response Assertions
        |
        +-- Listeners
            +-- Aggregate Report
            +-- Summary Report

Use unique customer names and email addresses for each virtual user.

### 7. Important Transaction Validation

The reservation API uses an atomic PostgreSQL update to prevent overselling.

The testing team must verify:

- Concurrent reservations.
- Correct ticket availability.
- Insufficient ticket rejection.
- No negative ticket availability.
- Correct ticket restoration after cancellation.
- No unintended duplicate reservations.

Use dedicated test events rather than demonstration events.

### 8. Performance Metrics

Record the following:

| Metric | Description |
|---|---|
| Average Response Time | Average request latency |
| Median Response Time | Typical request latency |
| P90 | 90th percentile latency |
| P95 | 95th percentile latency |
| P99 | 99th percentile latency |
| Throughput | HTTP requests per second |
| Error Rate | Failed requests percentage |
| Active Threads | Concurrent virtual users |
| Connect Time | Connection establishment time |

### 9. Monitoring Integration

The Monitoring Team will independently collect PostgreSQL metrics during JMeter execution.

For every test, record:

- Scenario name.
- Start and end timestamps (UTC).
- Virtual user count.
- Ramp-up duration.
- Test duration.
- Throughput.
- Average response time.
- P95 and P99 response times.
- Error rate.

These records allow comparison between application performance and database metrics.

### 10. Expected Deliverables

The JMeter team must provide:

1. JMeter test plans (.jmx).
2. Baseline test results.
3. Moderate-load test results.
4. High-concurrency test results.
5. Recovery test results.
6. Raw test results (.jtl).
7. HTML performance reports.
8. Summary of observed performance issues.

### 11. Acceptance Criteria

Testing is complete when:

- All test scenarios have been executed.
- Performance metrics are recorded.
- Raw JMeter results are preserved.
- Concurrent reservations are validated.
- No ticket overselling is observed.
- Results can be correlated with database monitoring data.
- Recovery behavior is documented.

### 12. Important Notes

- Do not run cleanup while a JMeter test is active.
- Do not use production customer data.
- Avoid excessive load without coordinating with the project owner.
- Preserve test results for comparison with monitoring reports.
- Synchronize timestamps with the Monitoring Team using UTC.