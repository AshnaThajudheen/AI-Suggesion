# AI Suggestion Engine - Phase 1: Foundation & Core Infrastructure

This repository contains the Generic AI Word & Sentence Suggestion Engine Platform, built according to Phase 1 specifications.

## Project Structure
- `docker/`: Docker configurations, initialization scripts, and Compose files.
- `app/`: FastAPI application source code.
  - `api/v1/`: Endpoint routing stubs (`/word`, `/sentence`, `/admin`).
  - `db/`: SQLAlchemy connections and model schemas.
  - `middleware/`: Middlewares for structured logging (`structlog`), API key authentication, and sliding-window rate limiting.
  - `models/`: Request and Response schemas (Pydantic).
- `tests/`: Pytest suite (unit and integration tests).

---

## Installation & Setup

### Prerequisites
- Python 3.11+
- Poetry (for local virtualenv package management)
- Docker & Docker Compose

### Environment Variables
Configure your `.env` file based on `.env.example`:
```ini
APP_NAME="AI Suggestion Engine"
ENV="development"
DEBUG=true
PORT=8000
HOST="0.0.0.0"
DATABASE_URL="mysql+aiomysql://root:rootpassword@db:3306/suggestion_engine"
MYSQL_ROOT_PASSWORD="rootpassword"
MYSQL_DATABASE="suggestion_engine"
ADMIN_API_KEY="admin_super_secret_key_123"
DEFAULT_RATE_LIMIT=1000
```

---

## Running the Application

### 1. Using Docker Compose (Recommended)
Start the MySQL database and the FastAPI application using:
```bash
docker compose -f docker/docker-compose.yml up --build
```
The application will be accessible at `http://localhost:8000`.

### 2. Running Locally
Initialize the database and table schema (e.g., in local MySQL), then start the dev server:
```bash
poetry install
poetry run uvicorn app.main:app --reload --port 8000
```

---

## Verification & Testing

### Running Tests
Ensure MySQL is running (locally or via Docker), then run:
```bash
poetry run pytest tests/
```

### Manual API Verification
1. **Health Check**:
   ```bash
   curl http://localhost:8000/health
   ```
2. **Word Autocomplete (Valid API Key)**:
   ```bash
   curl -H "X-API-Key: test_api_key_123" "http://localhost:8000/api/v1/suggestions/word?q=comp"
   ```
3. **Sentence Suggestions (Valid API Key)**:
   ```bash
   curl -X POST -H "X-API-Key: test_api_key_123" -H "Content-Type: application/json" \
     -d '{"text": "I want to raise", "limit": 5}' \
     http://localhost:8000/api/v1/suggestions/sentence
   ```
4. **Trigger Learning (Admin Route)**:
   ```bash
   curl -X POST -H "X-Admin-Key: admin_super_secret_key_123" \
     http://localhost:8000/api/v1/admin/pipeline/trigger
   ```
<img width="1855" height="888" alt="image" src="https://github.com/user-attachments/assets/dcf633f0-5044-46c4-b9c6-fd3c4ef93bbe" />
