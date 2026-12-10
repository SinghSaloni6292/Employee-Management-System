# Employee Management System

A containerized RESTful Employee Management System built with **FastAPI**, **PostgreSQL**, **SQLAlchemy 2.0**, **Pydantic v2**, and **Docker Compose**.

## Features

- Full CRUD REST API for employee records (`POST`, `GET`, `PUT`, `DELETE`)
- Pagination (`page`, `page_size`) and case-insensitive filtering (`department`, `designation`)
- Unique email enforcement (application-level + PostgreSQL `UNIQUE` constraint)
- Strict request/response validation via Pydantic v2 (positive salary, valid email, non-blank strings)
- CSV export endpoint (`GET /employees/export`) with optional filtering
- Application & database health check (`GET /health`)
- Structured request/response & error logging with meaningful HTTP status codes
- Fully containerized multi-service setup with PostgreSQL health checks and persistent volume storage
- Automated `pytest` test suite covering CRUD, validation, duplicate emails, missing IDs, CSV export, and DB connection failures

## Technology Stack

- **Language:** Python 3.11
- **Web Framework:** FastAPI + Uvicorn
- **ORM & Validation:** SQLAlchemy 2.0 + Pydantic v2 / pydantic-settings
- **Database:** PostgreSQL 16
- **Containerization:** Docker & Docker Compose
- **Testing:** pytest + FastAPI TestClient

## Project Structure

```text
.
├── app/
│   ├── api/
│   │   ├── deps.py                 # FastAPI dependencies (DB session)
│   │   └── routes/
│   │       ├── employees.py        # Employee CRUD & CSV export endpoints
│   │       └── health.py           # /health endpoint
│   ├── core/
│   │   ├── config.py               # Environment-based settings
│   │   ├── exceptions.py           # Custom domain exceptions
│   │   └── logging_config.py       # Structured logging configuration
│   ├── db/
│   │   ├── base.py                 # SQLAlchemy DeclarativeBase
│   │   └── session.py              # Engine and SessionLocal factory
│   ├── models/
│   │   └── employee.py             # Employee ORM model ('employee' table)
│   ├── schemas/
│   │   └── employee.py             # Pydantic request/response schemas
│   ├── services/
│   │   └── employee_service.py     # Business logic and CSV generation
│   └── main.py                     # FastAPI app, lifespan, middleware & handlers
├── docs/
│   └── AI_CODING_LOG.md            # Step-by-step AI coding log & issues resolved
├── tests/
│   ├── conftest.py                 # Pytest fixtures & DB failure simulation
│   ├── test_employees.py           # Employee API & validation tests
│   └── test_health.py              # Health check tests
├── .env.example                    # Environment variable template (no real secrets)
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── pytest.ini
├── requirements.txt
└── README.md
```

## Database Schema (`employee` Table)

| Field          | Data Type      | Constraints                               |
| -------------- | -------------- | ----------------------------------------- |
| `id`           | Integer        | Primary Key, Auto Increment               |
| `name`         | String(255)    | Required (`NOT NULL`)                     |
| `email`        | String(255)    | Required (`NOT NULL`), `UNIQUE`           |
| `department`   | String(100)    | Required (`NOT NULL`)                     |
| `designation`  | String(100)    | Required (`NOT NULL`)                     |
| `salary`       | Numeric(12, 2) | Required (`NOT NULL`), `CHECK (salary > 0)` |
| `joining_date` | Date           | Required (`NOT NULL`)                     |
| `created_at`   | Timestamp (TZ) | Auto-generated (`NOW()`)                  |
| `updated_at`   | Timestamp (TZ) | Auto-updated on modification              |

## Setup & Execution (Docker)

### 1. Configure Environment Variables

Copy `.env.example` to `.env` (if not already present) and update the credentials if desired:

```bash
cp .env.example .env
```

Environment variables in `.env`:

- `POSTGRES_USER` — PostgreSQL username
- `POSTGRES_PASSWORD` — PostgreSQL password
- `POSTGRES_DB` — PostgreSQL database name
- `POSTGRES_HOST` — Service name in Docker Compose (`db`)
- `POSTGRES_PORT` — Internal PostgreSQL container port (`5432`)
- `POSTGRES_HOST_PORT` — Host port mapped to PostgreSQL (`5433`, avoids conflicts with local PostgreSQL on `5432`)
- `APP_NAME`, `APP_VERSION`, `APP_ENV`, `LOG_LEVEL`

### 2. Start the Application

Run both PostgreSQL and the FastAPI application with a single command:

```bash
docker compose up --build -d
```

Docker Compose waits for the PostgreSQL container (`ems_postgres`) to pass `pg_isready` before starting the API container (`ems_api`).

### 3. Access Web Dashboard, Swagger UI & Logs

- **Web Dashboard (User UI):** `http://localhost:8000/`
- **Swagger UI (Developer API Docs):** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
- **Health Check:** `http://localhost:8000/health`
- **View logs:**

```bash
docker compose logs -f api
```

### 4. Verify Data Persistence Across Container Restarts

```bash
# Recreate containers without deleting the named volume (postgres_data)
docker compose down
docker compose up -d
```

Employee records created before `docker compose down` remain stored in the `postgres_data` Docker volume. (To wipe data intentionally, run `docker compose down -v`.)

## API Documentation

### `GET /health`
Check application responsiveness and PostgreSQL connectivity.

- **200 OK**
```json
{
  "status": "healthy",
  "database": "connected",
  "detail": null
}
```
- **503 Service Unavailable** (when database is unreachable)
```json
{
  "status": "unhealthy",
  "database": "disconnected",
  "detail": "Database connection check failed."
}
```

### `POST /employees`
Create a new employee.

- **Request Body:**
```json
{
  "name": "Alice Johnson",
  "email": "alice.johnson@company.com",
  "department": "Engineering",
  "designation": "Backend Engineer",
  "salary": "85000.00",
  "joining_date": "2024-03-15"
}
```
- **Responses:**
  - `201 Created` — Returns created employee object
  - `409 Conflict` — Duplicate email address
  - `422 Unprocessable Entity` — Validation failure (e.g., invalid email, `salary <= 0`, missing/blank fields)

### `GET /employees`
Retrieve paginated employees with optional filtering.

- **Query Parameters:**
  - `page` (int, default `1`, min `1`)
  - `page_size` (int, default `10`, min `1`, max `100`)
  - `department` (string, optional, case-insensitive)
  - `designation` (string, optional, case-insensitive)
- **200 OK:**
```json
{
  "items": [
    {
      "id": 1,
      "name": "Alice Johnson",
      "email": "alice.johnson@company.com",
      "department": "Engineering",
      "designation": "Backend Engineer",
      "salary": "85000.00",
      "joining_date": "2024-03-15",
      "created_at": "2026-12-10T08:10:00Z",
      "updated_at": "2026-12-10T08:10:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 10,
  "total_pages": 1
}
```

### `GET /employees/{id}`
Retrieve a specific employee by ID.

- **Responses:**
  - `200 OK` — Employee object
  - `404 Not Found` — Employee ID does not exist
  - `422 Unprocessable Entity` — Invalid ID (`< 1` or non-integer)

### `PUT /employees/{id}`
Update an existing employee (accepts full or partial fields; rejects empty body or explicit `null` values).

- **Request Body Example:**
```json
{
  "designation": "Staff Engineer",
  "salary": "120000.00"
}
```
- **Responses:**
  - `200 OK` — Updated employee object
  - `404 Not Found` — Employee ID does not exist
  - `409 Conflict` — Updated email belongs to another employee
  - `422 Unprocessable Entity` — Invalid field values or empty body

### `DELETE /employees/{id}`
Delete an employee by ID.

- **Responses:**
  - `200 OK` — `{"message": "Employee with id 1 deleted successfully.", "id": 1}`
  - `404 Not Found` — Employee ID does not exist

### `GET /employees/export`
Export employee records as a downloadable CSV file (`employees.csv`).

- **Query Parameters:** `department` (optional), `designation` (optional)
- **200 OK:** `Content-Type: text/csv; charset=utf-8` with `Content-Disposition: attachment; filename="employees.csv"`

## Running Automated Tests (`pytest`)

Run inside the running API container:

```bash
docker compose exec api pytest
```

Or run locally in a Python virtual environment:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
pytest
```

## Git & GitHub Workflow

Initialize Git and push with meaningful commits:

```bash
git init
git add .gitignore .env.example requirements.txt pytest.ini
git commit -m "chore: initialize project configuration and gitignore"

git add app/
git commit -m "feat: implement FastAPI employee CRUD API, PostgreSQL model, and validation"

git add Dockerfile docker-compose.yml
git commit -m "build: add Dockerfile and Docker Compose with PostgreSQL healthcheck"

git add tests/
git commit -m "test: add pytest suite for employee APIs, validation, and DB failure handling"

git add README.md docs/
git commit -m "docs: add README API documentation and AI coding log"

git branch -M main
git remote add origin <your-github-repo-url>
git push -u origin main
```
