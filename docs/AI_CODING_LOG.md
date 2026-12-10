# AI Coding Agent Log

This document records the analysis, step-by-step implementation plan, key architectural decisions, and issues/edge cases identified while building the Employee Management System.

## 1. Requirements Analysis & Implementation Plan

The project was planned and implemented incrementally across six distinct steps rather than a single monolithic generation:

1. **Configuration & Database Layer (`app/core/`, `app/db/`)**
   - Externalize all PostgreSQL credentials and runtime configuration via `pydantic-settings` (`Settings` class reading environment variables / `.env`).
   - Configure structured stdout logging (`configure_logging`) for Docker log aggregation.
   - Set up SQLAlchemy 2.0 `DeclarativeBase` and `SessionLocal` factory with `pool_pre_ping=True`.

2. **Data Model, Validation Schemas & Business Service (`app/models/`, `app/schemas/`, `app/services/`)**
   - Define the `employee` table (`Employee` ORM model) matching all required fields, `UNIQUE` email constraint, `CHECK (salary > 0)` constraint, and server-side `created_at`/`updated_at` timestamps.
   - Define Pydantic v2 schemas (`EmployeeCreate`, `EmployeeUpdate`, `EmployeeResponse`, `PaginatedEmployeeResponse`, `DeleteEmployeeResponse`, `HealthResponse`).
   - Isolate database queries, email deduplication, pagination, filtering, and CSV generation inside `employee_service.py`.

3. **REST API Routes & Exception Handling (`app/api/`, `app/main.py`)**
   - Implement `/health` and `/employees` routes (`/employees`, `/employees/export`, `/employees/{employee_id}`).
   - Add HTTP request/response timing middleware and global exception handlers returning consistent JSON payloads and proper HTTP codes (`200`, `201`, `404`, `409`, `422`, `500`, `503`).

4. **Docker & Environment Setup (`Dockerfile`, `docker-compose.yml`, `.env.example`, `.gitignore`)**
   - Multi-container orchestration (`db` running `postgres:16-alpine` + `api` running `python:3.11-slim`).
   - Named volume `postgres_data` for persistence across container restarts/recreations.
   - `depends_on` with `condition: service_healthy` using `pg_isready` so the API container starts only after PostgreSQL is ready.

5. **Automated Testing (`tests/`)**
   - `pytest` suite using FastAPI `TestClient` with isolated in-memory SQLite (`StaticPool`) and a simulated `OperationalError` session fixture to test database outages.

6. **Documentation & Repository Setup (`README.md`, `docs/AI_CODING_LOG.md`)**
   - Full setup instructions, API reference, persistence verification guide, and Git commit plan.

## 2. Key Issues & Edge Cases Identified and Resolved

### Issue 1: FastAPI Route Ordering Collision (`/employees/export` vs `/employees/{employee_id}`)
- **Risk:** If `GET /employees/{employee_id}` is registered before `GET /employees/export`, FastAPI matches `"export"` as `employee_id` and returns a `422` integer parsing error.
- **Resolution:** Registered `@router.get("/export")` above `@router.get("/{employee_id}")` in `app/api/routes/employees.py`.

### Issue 2: Pydantic v2 `RequestValidationError` Serialization Crash
- **Risk:** When a custom `@model_validator` raises `ValueError` (e.g., empty JSON body `{}` on `PUT /employees/{id}`), FastAPI's `exc.errors()` includes the raw `ValueError` object inside `err["ctx"]["error"]`, which raises `TypeError: Object of type ValueError is not JSON serializable` in naive custom exception handlers.
- **Resolution:** Normalized `err["ctx"]` values to strings before passing the payload to `jsonable_encoder` in `validation_exception_handler` (`app/main.py`).

### Issue 3: Case-Sensitive Email Duplicates & Concurrency Races
- **Risk:** `Alice@company.com` and `alice@company.com` could bypass naive equality checks, or concurrent `POST` requests could pass an application pre-check before hitting the database `UNIQUE` constraint.
- **Resolution:** Normalized emails to lowercase in Pydantic validators, queried with `func.lower(Employee.email)`, and caught `sqlalchemy.exc.IntegrityError` to roll back and return `409 Conflict`.

### Issue 4: SQLAlchemy Engine Options Between PostgreSQL and SQLite Tests
- **Risk:** Passing `pool_size` and `max_overflow` to `create_engine` fails when `DATABASE_URL` points to SQLite in test runs.
- **Resolution:** Conditionally configured `engine_kwargs` in `app/db/session.py` based on whether the database URL starts with `sqlite`, and set `DATABASE_URL=sqlite:///:memory:` in `tests/conftest.py` before importing `app.main`.

### Issue 5: Explicit `null` Fields or Empty Payloads on `PUT /employees/{id}`
- **Risk:** An optional-field update schema could silently accept `{}` (no-op) or `{"name": null}` (causing a DB `NOT NULL` constraint failure at commit time instead of a `422` validation error).
- **Resolution:** Added a `mode="before"` validator in `EmployeeUpdate` to reject explicit `null` values for defined fields and a `mode="after"` validator requiring at least one field to be provided.

### Issue 6: Host Port `5432` Already Allocated During `docker compose up`
- **Observation:** Running `docker compose up --build -d` built the API image successfully, but `ems_postgres` failed to bind `0.0.0.0:5432` because another PostgreSQL service/container on the host already occupied port `5432`.
- **Resolution:** Separated `POSTGRES_HOST_PORT` (default `5433`) from `POSTGRES_PORT` (`5432`) in `docker-compose.yml`, `.env`, and `.env.example` so host port mapping does not collide with local PostgreSQL while container-to-container communication (`api` -> `db:5432`) remains unchanged.

### Issue 7: Module Shadowing in `tests/conftest.py`
- **Observation:** Running `docker compose exec api pytest` failed with `AttributeError: module 'app' has no attribute 'dependency_overrides'` because `import app.models` appeared after `from app.main import app`, overwriting `app` with the top-level package module.
- **Resolution:** Imported `app.models` before `app.main` and aliased `from app.main import app as fastapi_app` in `tests/conftest.py`.

### Issue 8: Developer-Only Swagger UI vs End-User Dashboard
- **Observation:** Swagger UI (`/docs`) is built for developers/API testing, whereas non-technical users and viewers benefit from a clean visual dashboard.
- **Resolution:** Added a responsive Web Dashboard (`app/static/index.html`, `styles.css`, `app.js`) served directly from FastAPI at `GET /`, supporting visual employee creation, editing, deletion, department/designation filtering, pagination, CSV export, and live database health status while keeping `/docs` intact.

### Issue 9: Local Environment Tooling Gap
- **Observation:** During implementation in the Windows workspace (`d:\New folder`), `git`, `docker`, and `python` were not installed natively in the host PATH/sandbox, so automated container build/startup and `pytest` execution could not be run directly from the host terminal.
- **Next Step:** Run `docker compose up --build -d` and `docker compose exec api pytest` in a Docker-enabled environment (or WSL with Docker Desktop integration enabled) to verify live container execution and test results.
