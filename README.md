# Event Ticketing Intelligent Database Monitoring & AI Agent

An open-source database performance monitoring system with automated simulation, alerting, AI-powered diagnosis, and incident reporting for an online event ticketing platform.

## 1. Project Overview

Event Ticketing Intelligent Database Monitoring & AI Agent is a web-based application designed to simulate an online event ticketing platform while monitoring PostgreSQL database performance.

The application allows users to discover upcoming events, explore event details, select tickets, and complete ticket bookings through a website.

The system integrates database monitoring, traffic simulation, automated alerting, and AI-powered diagnosis into one Docker-based environment.

The main objective is to monitor database performance and identify potential problems that may occur in an event ticketing platform, especially during high-traffic situations such as ticket launches, popular event announcements, and simultaneous ticket purchases.

### Main Features

**Event Ticketing Application**
- Event discovery and browsing.
- Event categories and filtering.
- Event details and schedules.
- Venue and location information.
- Ticket category and pricing management.
- User registration and authentication.
- Ticket booking and purchasing.
- Booking history.
- E-ticket and booking confirmation.

**Database Monitoring**
- PostgreSQL database monitoring.
- Real-time performance metrics.
- Slow query detection.
- Database connection monitoring.
- Transaction monitoring.
- Lock contention detection.
- Database instability simulation.

**AI-Powered Monitoring**
- Automated performance alerting.
- AI-powered database diagnosis.
- Root cause analysis recommendations.
- Automated incident report generation.
- Telegram notifications.
- Load and stress testing.

## 2. System Architecture

```text
                  EVENT TICKETING WEB APPLICATION
                          React + FastAPI
                                |
                                v
                           PostgreSQL
                                |
                  +-------------+-------------+
                  |                           |
                  v                           v
             PostgreSQL                 Backend Metrics
              Exporter                    /metrics
                  |                           |
                  +-------------+-------------+
                                |
                                v
                           Prometheus
                                |
                       Performance Monitoring
                                |
                                v
                           Alertmanager
                                |
                             Webhook
                                |
                                v
                        PYTHON AI AGENT
                                |
                       Database Investigation
                                |
                                v
                             Ollama
                            Llama 3.2
                                |
                      AI Diagnosis & Analysis
                                |
                   +------------+------------+
                   |                         |
                   v                         v
               Telegram                Incident Reports
```

## 3. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React + Vite |
| Backend | Python FastAPI |
| Database | PostgreSQL 16 |
| Database Exporter | postgres_exporter |
| Monitoring | Prometheus |
| Visualization | Grafana |
| Alert Management | Alertmanager |
| AI Agent | Python |
| Language Model | Ollama + Llama 3.2 |
| Load Testing | Grafana k6 |
| Containerization | Docker |
| Deployment | Docker Compose |

## 4. Project Structure

```text
event-ticketing-ai-monitoring/
│
├── docker-compose.yml
├── .env
├── .env.example
├── .gitignore
├── README.md
│
├── database/
│   ├── init.sql
│   └── seed.sql
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py
│       ├── config.py
│       ├── database.py
│       ├── models.py
│       ├── routers/
│       │   ├── auth.py
│       │   ├── events.py
│       │   ├── tickets.py
│       │   ├── bookings.py
│       │   └── simulation.py
│       ├── services/
│       └── utils/
│
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── index.html
│   ├── nginx.conf
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── api.js
│       ├── style.css
│       ├── components/
│       └── pages/
│           ├── Home.jsx
│           ├── Events.jsx
│           ├── EventDetail.jsx
│           ├── Checkout.jsx
│           ├── MyTickets.jsx
│           └── Login.jsx
│
├── monitoring/
│   ├── prometheus.yml
│   ├── alerts.yml
│   └── alertmanager.yml
│
├── exporter/
│   └── queries.yaml
│
├── grafana/
│   └── provisioning/
│       ├── datasources/
│       └── dashboards/
│
├── testing/
│   ├── load-test.js
│   ├── stress-test.js
│   ├── spike-test.js
│   └── README.md
│
├── reports/
│
└── docs/
    ├── architecture.md
    ├── installation.md
    ├── testing-scenarios.md
    └── user-guide.md
```

## 5. Requirements

Before running the application, make sure the following software is installed:

- Docker Desktop or Docker Engine.
- Docker Compose.
- Git (optional).
- Minimum 8 GB RAM recommended.
- Internet connection for downloading Docker images and AI models.

For better performance when running Ollama, 12–16 GB RAM is recommended.

## 6. Installation

### Step 1: Clone Repository

```bash
git clone <repository-url>
cd event-ticketing-ai-monitoring
```

Alternatively, create the project directory manually and place the source files in their respective folders.

### Step 2: Configure Environment Variables

Copy the example environment file.

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Linux / macOS:

```bash
cp .env.example .env
```

Configure the following variables:

```env
TELEGRAM_TOKEN=
TELEGRAM_CHAT_ID=
```

Telegram configuration is optional.

### Step 3: Build Docker Images

```bash
docker compose build
```

### Step 4: Start All Services

```bash
docker compose up -d
```

### Step 5: Download AI Model

```bash
docker compose exec ollama ollama pull llama3.2
```

Wait until the model download is complete.

### Step 6: Verify Containers

```bash
docker compose ps
```

## 7. Application Access

Once all containers are running, access the services using the following URLs.

| Service | URL | Credentials |
|---|---|---|
| Event Ticketing Website | http://localhost:3000 | Application |
| Backend API | http://localhost:8000 | - |
| API Documentation | http://localhost:8000/docs | - |
| Grafana | http://localhost:3001 | admin / admin |
| Prometheus | http://localhost:9090 | - |
| Alertmanager | http://localhost:9093 | - |
| PostgreSQL | localhost:5432 | admin / admin123 |
| Ollama | http://localhost:11434 | - |

**Security note:** Default credentials are for local development only. Change passwords and restrict exposed ports before deployment.

## 8. Event Ticketing Application

The application simulates a real-world online event ticketing platform.

### 8.1 Event Discovery

Users can discover events through the website.

Available functionality:

- Browse upcoming events.
- Search events by name.
- Filter events by category.
- View event dates and locations.
- View available ticket categories.
- Explore event descriptions and details.

Example event categories:

| Category | Example |
|---|---|
| Music | Concerts and music festivals |
| Technology | Tech conferences and seminars |
| Sports | Sports competitions |
| Education | Workshops and webinars |
| Entertainment | Festivals and live performances |

### 8.2 Event Details

Each event contains information such as:

- Event name.
- Event description.
- Event category.
- Event date and time.
- Venue and location.
- Organizer information.
- Available ticket categories.
- Ticket prices.
- Remaining ticket quantities.

### 8.3 Ticket Booking

Users can purchase tickets through the following workflow:

1. Browse available events.
2. Select an event.
3. View event information.
4. Select a ticket category.
5. Choose the ticket quantity.
6. Proceed to checkout.
7. Confirm the booking.
8. Receive a booking confirmation.
9. View purchased tickets in the user's account.

For the simulation, payment can use a mock payment process instead of a real payment gateway.

### 8.4 Database Entities

The PostgreSQL database contains the following primary entities:

| Table | Description |
|---|---|
| users | Stores user account information |
| events | Stores event information |
| categories | Stores event categories |
| venues | Stores event venue information |
| ticket_types | Stores ticket categories and prices |
| bookings | Stores ticket booking transactions |
| booking_items | Stores tickets associated with each booking |
| payments | Stores simulated payment transactions |

The database should maintain ticket inventory consistency to prevent overselling when multiple users attempt to purchase tickets simultaneously.

## 9. Database Simulation

The system provides a simulation module for testing database performance under different event ticketing workloads.

Available scenarios include:

| Scenario | Description | Expected Impact |
|---|---|---|
| Slow Query | Simulates long-running event or booking queries | Increased query latency |
| High Concurrency | Simulates many users accessing the platform simultaneously | Increased database connections |
| Ticket Purchase Rush | Simulates simultaneous ticket booking requests | Increased transaction workload |
| Lock Contention | Simulates competing transactions updating ticket inventory | Increased lock waits |
| Connection Overload | Simulates excessive database connection demand | Connection pressure |
| Event Discovery Traffic | Simulates many users browsing event listings | Increased read workload |
| Load Testing | Simulates increasing application traffic | Increased database workload |

### Run Slow Query Simulation

```bash
curl -X POST http://localhost:8000/api/simulate/slow-query \
-H "Content-Type: application/json" \
-d '{"seconds":10}'
```

The simulation executes a PostgreSQL sleep query for the specified duration.

### Run Ticket Purchase Simulation

```bash
curl -X POST http://localhost:8000/api/simulate/ticket-purchase \
-H "Content-Type: application/json" \
-d '{"event_id":1,"quantity":1,"users":50}'
```

This endpoint represents a simulated ticket purchase workload. It should be implemented with controlled concurrency and transactional inventory validation.

## 10. Database Monitoring

Prometheus collects PostgreSQL and backend metrics.

Grafana visualizes the collected metrics through monitoring dashboards.

Recommended monitoring metrics:

| Metric | Description |
|---|---|
| pg_up | PostgreSQL availability |
| pg_stat_database_numbackends | Database connections |
| pg_stat_database_xact_commit | Committed transactions |
| pg_stat_activity_count | Active database activity |
| event_slow_query_active | Custom slow query metric |
| event_ticket_purchase_total | Total ticket purchase attempts |
| event_booking_active | Active booking operations |
| event_ticket_inventory | Available ticket inventory |
| event_booking_failed_total | Failed booking transactions |

Example Prometheus queries:

```promql
pg_up
```

```promql
pg_stat_database_numbackends
```

```promql
rate(pg_stat_database_xact_commit[1m])
```

```promql
rate(event_ticket_purchase_total[1m])
```

```promql
event_booking_active
```

Custom application metrics must be implemented and exposed by the backend before Prometheus can collect them.

## 11. AI Agent

The AI Agent is responsible for automated database investigation and diagnosis.

Its primary purpose is to identify database performance issues that may affect the event ticketing platform.

### Agent Workflow

1. Prometheus detects a database performance issue.
2. Alertmanager sends an alert through a webhook.
3. The Python AI Agent receives the alert.
4. The Agent retrieves PostgreSQL activity information.
5. The Agent investigates database connections, active queries, transaction activity, and lock waits.
6. Ollama analyzes the collected information.
7. The Agent generates a diagnosis and recommendations.
8. The incident report is saved.
9. Telegram receives a notification if configured.

### Example AI Diagnosis

**Scenario:** High ticket purchase traffic.

The system detects an increase in database connections and transaction activity during a popular event ticket launch.

The AI Agent investigates the available database information.

Possible diagnosis:

- Incident summary: Increased database workload during ticket purchasing.
- Detected condition: High transaction activity and database connection usage.
- Possible root cause: Simultaneous booking requests competing for ticket inventory.
- Performance impact: Increased booking response time and potential transaction delays.
- Recommendations:
  1. Review ticket inventory update queries.
  2. Inspect transaction locking behavior.
  3. Evaluate database connection pooling.
  4. Analyze SQL execution plans.
  5. Review database indexes.

The Agent provides recommendations only. It does not automatically modify database configurations or terminate queries.

## 12. Automated Incident Reports

Incident reports are stored in the following directory:

```text
reports/
```

Example report:

```text
DATABASE INCIDENT REPORT

Incident: High Ticket Purchase Traffic

Application: Event Ticketing Platform

Database: PostgreSQL

Detected Condition:
Increased database transaction activity
during simultaneous ticket purchases.

Investigation:
Active database queries, transaction activity,
database connections, and lock waits.

AI Diagnosis:
Possible database contention caused by
concurrent ticket inventory updates.

Performance Impact:
Potentially increased booking response times
and delayed transaction processing.

Recommendations:
1. Review ticket inventory update queries.
2. Inspect transaction locking behavior.
3. Evaluate connection pool configuration.
4. Review database indexing strategy.
5. Analyze SQL execution plans.

Priority: Warning
```

The actual diagnosis depends on the database information available during investigation.

## 13. Telegram Notification

To enable Telegram notifications:

1. Open Telegram.
2. Find @BotFather.
3. Create a Telegram bot.
4. Obtain the bot token.
5. Obtain your Telegram chat ID.
6. Add both values to `.env`.

Example:

```env
TELEGRAM_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

Restart the backend:

```bash
docker compose up -d --build backend
```

The Agent can now send incident notifications to the configured Telegram chat.
Check application logs:

```bash
docker compose logs -f
```

## 14. Load Testing with k6

The project includes k6 test scripts to simulate realistic event ticketing traffic.

Run the load testing profile:

```bash
docker compose --profile testing run --rm k6 \
run /scripts/load-test.js
```

Testing scenarios:

| Test | Objective |
|---|---|
| Event Discovery Load Test | Evaluate event browsing performance |
| Ticket Purchase Load Test | Evaluate simultaneous booking transactions |
| Stress Test | Evaluate behavior under increasing workload |
| Spike Test | Evaluate sudden traffic increases during ticket launches |
| Endurance Test | Evaluate performance stability over time |

Performance indicators:

- Average response time.
- P95 latency.
- Requests per second.
- HTTP error rate.
- Successful booking rate.
- Failed booking rate.
- Database connections.
- CPU utilization.
- Query execution time.
- Ticket inventory consistency.

### Example Realistic Testing Scenario

**Popular Concert Ticket Launch**

Simulate a situation where hundreds of users access the same event page and attempt to purchase tickets simultaneously.

Expected observations:

- Increased event page requests.
- Increased database read activity.
- Increased booking transactions.
- Increased database connection usage.
- Potential ticket inventory lock contention.
- Possible increase in response times.

The system should maintain correct ticket inventory and prevent overselling even under concurrent purchase requests.

## 15. Testing End-to-End Workflow

Use the following sequence to demonstrate the complete system.

1. Start the Docker environment.
2. Open the event ticketing website.
3. Register or log in as a user.
4. Browse available events.
5. Open an event details page.
6. Select a ticket category.
7. Complete a simulated ticket purchase.
8. Verify the booking confirmation.
9. Run the ticket purchase simulation.
10. Observe database metrics in Prometheus.
11. Verify alerts in Alertmanager.
12. Open Grafana and inspect database performance.
13. Verify that the AI Agent receives the alert.
14. Check the AI diagnosis.
15. Verify the generated incident report.
16. Check Telegram notifications if enabled.

## 16. Docker Management Commands

Start all services:

```bash
docker compose up -d
```

Stop all services:

```bash
docker compose down
```

Rebuild application:

```bash
docker compose up -d --build
```

View running containers:

```bash
docker compose ps
```

View logs:

```bash
docker compose logs -f
```

View backend logs:

```bash
docker compose logs -f backend
```

Restart a service:

```bash
docker compose restart backend
```

Remove containers and persistent volumes:

```bash
docker compose down -v
```

**Warning:** Removing volumes deletes persistent database, Grafana, Prometheus, and Ollama data.

## 17. Evaluation Criteria

This project is designed to address four main evaluation criteria.

| No. | Evaluation Criteria | Implementation |
|---|---|---|
| 1 | Database instability simulation | Event ticketing application and simulation engine |
| 2 | Database performance monitoring | Prometheus and Grafana |
| 3 | Performance testing using open-source tools | Grafana k6 |
| 4 | Automated Agent and reporting | Python Agent, Ollama, Telegram, and incident reports |

## 18. Future Improvements

Potential future enhancements include:

- Advanced anomaly detection.
- Automated root cause analysis.
- Query execution plan analysis.
- Database index recommendations.
- Deadlock detection.
- Connection pool monitoring.
- Real-time ticket availability monitoring.
- Payment gateway integration.
- QR-code-based e-tickets.
- PDF incident report generation.
- Incident history dashboard.
- AI-assisted performance optimization.
- Multi-database support.

## 19. Disclaimer

This project is intended for educational, research, and proof-of-concept purposes.

Database simulations and load tests should be performed in an isolated development environment.

Ticket purchase simulations should use mock payments and controlled test data.

Default passwords and exposed development ports must be secured before production deployment.

AI-generated diagnoses should be validated by a database administrator before implementing any database changes.

---

## License

MIT License (subject to the project's chosen licensing terms).

## Author

Developed as an academic and technical project for intelligent database performance monitoring and automated diagnosis in an online event ticketing platform.
