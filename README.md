# Telemetry Stream API

A production-ready, secure, and lightweight distributed log and telemetry ingestion pipeline built using **FastAPI**, **Pydantic v2**, and **SQLAlchemy** (with SQLite).

## Features

- **Robust Ingestion Pipeline**: Secure `/api/v1/telemetry` endpoint accepting telemetry payloads.
- **Dual Authentication**: Supports secure HTTP header validation (`X-API-Key`) as well as Bearer `JWT` token validation.
- **Strict Data Sanitization**: Built-in recursive validation to escape HTML/JS string inputs, protecting against Cross-Site Scripting (XSS) and code injection.
- **Asynchronous DB Engine**: Async database reads/writes with SQLite (`aiosqlite`) out of the box, easily extensible to PostgreSQL.
- **Production-ready Containerization**: Multi-stage Docker setup running as an unprivileged, non-root user.
- **Testing Suite**: Fully asynchronous unit tests targeting payload limits, sanitization, and invalid/valid authorization routes.

---

## Directory Structure

```text
telemetry-stream-api/
├── app/
│   ├── __init__.py
│   ├── main.py            # API initialization, lifespan, CORS configuration
│   ├── config.py          # Pydantic BaseSettings loading environment config
│   ├── database.py        # Async SQLite database configuration & engine
│   ├── models.py          # SQLAlchemy models representing stored telemetry
│   ├── schemas.py         # Pydantic validation schemas & sanitization logic
│   ├── auth.py            # Auth dependencies (X-API-Key and Bearer JWT)
│   └── routes/
│       ├── __init__.py
│       └── telemetry.py   # Telemetry ingestion endpoint
├── tests/
│   ├── __init__.py
│   ├── conftest.py        # DB session overrides and async client fixtures
│   └── test_telemetry.py  # Ingestion pipeline unit and validation tests
├── Dockerfile             # Production-grade multi-stage container file
├── docker-compose.yml     # Local orchestration and variable loading config
├── requirements.txt       # Hardened python application dependencies
└── README.md              # Technical documentation and guides
```

---

## Getting Started

### Prerequisites
- [Docker](https://www.docker.com/) and [Docker Compose](https://docs.docker.com/compose/) installed.

### Setup and Running with Docker Compose
Start the telemetry pipeline service inside a containerized setup:

```bash
docker compose up --build
```

The application will bind to port `8000`. You can access the automatic interactive API documentation at:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## How to Test the Endpoint (Examples)

### 1. Successful Ingestion using API Key
Pass the `X-API-Key` matching the environment setting (default in docker-compose: `secure-telemetry-api-key-from-compose`):

```bash
curl -X POST "http://localhost:8000/api/v1/telemetry" \
     -H "Content-Type: application/json" \
     -H "X-API-Key: secure-telemetry-api-key-from-compose" \
     -d '{
       "timestamp": "2026-07-15T12:00:00Z",
       "service_name": "checkout-service",
       "log_level": "INFO",
       "message": "Cart item count updated.",
       "metadata": {
         "user_id": "usr_443",
         "items_count": 3
       }
     }'
```

### 2. Failure: Missing or Incorrect Authentication
Sending a request without auth returns a `401 Unauthorized` response:

```bash
curl -X POST "http://localhost:8000/api/v1/telemetry" \
     -H "Content-Type: application/json" \
     -d '{
       "timestamp": "2026-07-15T12:00:00Z",
       "service_name": "checkout-service",
       "log_level": "INFO",
       "message": "Cart item count updated."
     }'
```

### 3. Failure: Malformed Payload (Invalid Schema)
If the payload violates structural rules (e.g. invalid `log_level` enum value), Pydantic returns a `422 Unprocessable Entity` detailed validation message:

```bash
curl -X POST "http://localhost:8000/api/v1/telemetry" \
     -H "Content-Type: application/json" \
     -H "X-API-Key: secure-telemetry-api-key-from-compose" \
     -d '{
       "timestamp": "2026-07-15T12:00:00Z",
       "service_name": "checkout-service",
       "log_level": "INVALID_LEVEL",
       "message": "This will fail"
     }'
```

---

## Running the Unit Tests

To run the unit tests locally (outside Docker), set up a virtual environment and run:

```bash
# 1. Create a python virtual environment
python -m venv venv
source venv/Scripts/activate  # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run Pytest suite
pytest -v
```
