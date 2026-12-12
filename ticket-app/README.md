
# Ticket Reservation Application

## 1. Project Overview

The Ticket Reservation Application is a simple web application developed to simulate real-world database transactions for a Database Performance Degradation Monitoring project.

It allows users to create events, manage ticket availability, and make ticket reservations.

The application also provides sample data management features to simplify Apache JMeter load testing.

### Main Objectives

- Generate realistic PostgreSQL transactions.
- Simulate concurrent ticket reservations.
- Provide a workload for database performance testing.
- Support database monitoring and performance degradation analysis.
- Simplify test data preparation and cleanup.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React + Vite |
| Backend | FastAPI |
| ORM | SQLAlchemy |
| Database | Neon PostgreSQL |
| Containerization | Docker |
| Orchestration | Docker Compose |
| Load Testing | Apache JMeter |

## 3. Application Architecture

    User
     |
     v
    React Frontend
     |
     | HTTP REST API
     v
    FastAPI Backend
     |
     | SQLAlchemy
     v
    Neon PostgreSQL
     ^
     |
    Apache JMeter

The application is deployed using Docker Compose.

The frontend communicates with FastAPI through HTTP requests. FastAPI handles business logic and database operations through SQLAlchemy.

Apache JMeter communicates directly with the backend API to simulate concurrent users.

## 4. Project Structure

    ticket-reservation/
    |
    +-- backend/
    |   |
    |   +-- app/
    |   |   +-- main.py
    |   |   +-- database.py
    |   |   +-- models.py
    |   |   +-- schemas.py
    |   |   +-- routes/
    |   |
    |   +-- sql/
    |   |   +-- schema.sql
    |   |
    |   +-- requirements.txt
    |   +-- Dockerfile
    |
    +-- frontend/
    |   |
    |   +-- src/
    |   |   +-- components/
    |   |   +-- services/
    |   |   +-- App.jsx
    |   |   +-- main.jsx
    |   |   +-- style.css
    |   |
    |   +-- package.json
    |   +-- vite.config.js
    |   +-- Dockerfile
    |
    +-- docker-compose.yml
    +-- .env
    +-- README.md

Note: The structure above describes the intended organization. Actual route and module filenames may differ depending on the implementation.

## 5. Application Features

### 5.1 Event Management

The frontend provides event management functionality on a single page.

Available operations:

- Create new events.
- View all events.
- Edit existing events.
- Delete events.
- View event details.
- Check ticket capacity and availability.

Event information includes:

| Field | Description |
|---|---|
| ID | Unique event identifier |
| Name | Event name |
| Description | Event description |
| Location | Event location |
| Event Date | Scheduled event date |
| Capacity | Total ticket capacity |
| Available Tickets | Remaining tickets |
| Status | Event publication status |

### 5.2 Ticket Reservation

Users can reserve tickets by providing:

- Customer name.
- Customer email.
- Selected event.
- Ticket quantity.

Reservation operations:

- Create a reservation.
- View reservations.
- Cancel a reservation.

The backend must validate ticket availability before confirming reservations.

Concurrent reservations must be handled safely to prevent ticket overselling.

### 5.3 Testing Data Management

The application includes testing utilities to simplify JMeter preparation.

Available operations:

- Generate sample events.
- Configure the number of generated events.
- Configure ticket capacity.
- View testing data summary.
- Clean up testing data.

These features are intended for demonstration and load-testing purposes.

Important: Cleanup must only affect designated testing data and must not run while JMeter tests are active.

## 6. Database Configuration

The application uses Neon PostgreSQL as its external database.

### Environment Variables

Create a `.env` file in the project root.

    DATABASE_URL=your_neon_connection_string

Do not commit database credentials to version control.

### Database Schema

The database primarily contains two entities:

#### Events

Stores event information and ticket availability.

#### Reservations

Stores customer reservation information and the associated event.

Relationship:

    Events
      |
      | One-to-Many
      |
    Reservations

Each reservation belongs to an event.

### Database Initialization

The SQL schema is located in:

    backend/sql/schema.sql

Execute the schema against your Neon PostgreSQL database if the database has not already been initialized.

Do not reinitialize an existing database without checking its current contents.

## 7. API Documentation

Base URL:

    http://localhost:8000

Interactive API documentation:

    http://localhost:8000/docs

### Event Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/events | Retrieve all events |
| GET | /api/events/{id} | Retrieve event details |
| POST | /api/events | Create an event |
| PUT | /api/events/{id} | Update an event |
| DELETE | /api/events/{id} | Delete an event |

### Reservation Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/reservations | Retrieve reservations |
| POST | /api/reservations | Create a reservation |
| DELETE | /api/reservations/{id} | Cancel a reservation |

### Testing Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/testing/generate-events | Generate sample events |
| GET | /api/testing/summary | Retrieve testing data summary |
| DELETE | /api/testing/cleanup | Clean up testing data |

Note: Verify endpoint availability and request schemas using `/docs`. Testing endpoints may require testing mode to be enabled.

## 8. Docker Deployment

The application uses Docker Compose to run the frontend and backend independently.

### Build and Start

Run from the project root:

    docker compose up --build -d

### Check Containers

    docker compose ps

### View Logs

    docker compose logs -f

Backend only:

    docker compose logs -f backend

Frontend only:

    docker compose logs -f frontend

### Stop Application

    docker compose down

Stopping containers does not delete the external Neon PostgreSQL database.

## 9. Application Access

| Service | URL |
|---|---|
| React Frontend | http://localhost:5173 |
| FastAPI Backend | http://localhost:8000 |
| Swagger Documentation | http://localhost:8000/docs |

## 10. JMeter Integration

Apache JMeter is used to generate HTTP traffic against the FastAPI backend.

JMeter must target the backend API rather than the React frontend.

Base URL:

    http://localhost:8000

Example reservation request:

    POST /api/reservations

    Content-Type: application/json

    {
      "event_id": 1,
      "customer_name": "JMeter User 001",
      "customer_email": "jmeter001@example.com",
      "ticket_quantity": 1
    }

Use unique customer names and email addresses for generated requests.

### Recommended Test Scenarios

| Scenario | Virtual Users | Duration |
|---|---:|---|
| Baseline | 10 | 5 minutes |
| Moderate Load | 50 | 10 minutes |
| High Concurrency | 100 | 10 minutes |
| Recovery | 10 | 5 minutes |

These are initial test configurations, not guaranteed safe limits for the Neon database.

### Important Validation

The testing team should verify:

- Reservation success.
- Ticket availability updates.
- Insufficient ticket rejection.
- Concurrent reservation handling.
- No ticket overselling.
- Correct ticket restoration after cancellation.

## 11. Monitoring Integration

The independent Monitoring Application connects directly to the same Neon PostgreSQL database.

It does not depend on the Ticket Reservation frontend or backend being involved in metric collection.

### Monitoring Relationship

    Ticket Reservation
           |
           v
    Neon PostgreSQL
           ^
           |
    Monitoring Collector

The monitoring team is responsible for collecting database performance metrics.

Relevant metrics include:

- Active connections.
- Transaction commits.
- Transaction rollbacks.
- Query execution time.
- Cache hit ratio.
- Deadlocks.
- Lock waits.
- Long-running queries.
- Database availability.

### Testing Correlation

During JMeter execution, the Monitoring Application should collect metrics independently.

Both teams should record test timestamps in UTC to correlate application response times with database performance.

## 12. Testing Workflow

Recommended testing sequence:

1. Start the Ticket Reservation Application.
2. Verify the backend and database connection.
3. Generate sample events.
4. Confirm ticket availability.
5. Start the Monitoring Application.
6. Verify metric collection.
7. Execute the JMeter baseline scenario.
8. Execute moderate-load testing.
9. Execute high-concurrency testing.
10. Execute recovery testing.
11. Compare JMeter reports with database metrics.
12. Preserve results for analysis.

## 13. Troubleshooting

### Frontend Cannot Connect to Backend

Check:

- Backend container status.
- FastAPI logs.
- Frontend API URL.
- FastAPI CORS configuration.

### Database Connection Failure

Check:

- Neon database availability.
- DATABASE_URL configuration.
- Database credentials.
- Network connectivity.
- PostgreSQL connection limits.

### Reservation Fails

Check:

- Event ID validity.
- Ticket availability.
- Request JSON format.
- Backend validation errors.

### Docker Container Fails

Check container logs:

    docker compose logs

Rebuild the application:

    docker compose up --build -d

## 14. Important Considerations

- This application is designed for demonstration and testing.
- No user authentication is implemented.
- Do not use production customer information.
- Avoid excessive workloads against Neon.
- Keep database credentials private.
- Use unique customer emails during JMeter tests.
- Do not clean testing data during active load tests.
- Preserve test results for monitoring analysis.
- Verify actual API schemas before changing the frontend.

## 15. Project Completion Criteria

The Ticket Reservation Application is considered ready for integration testing when:

- Frontend and backend operate correctly.
- Neon PostgreSQL connection is stable.
- Event management operations work.
- Reservations can be created and cancelled.
- Ticket availability is correctly maintained.
- Testing data can be generated and cleaned up.
- JMeter can execute concurrent API requests.
- Monitoring can observe database activity.

---

Project: Database Performance Degradation

Application: Ticket Reservation App

Version: Phase 1.1

Frontend: React + Vite

Backend: FastAPI + SQLAlchemy

Database: Neon PostgreSQL

Deployment: Docker Compose
