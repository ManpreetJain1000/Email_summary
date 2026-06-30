# Email Summary Project

A production-ready FastAPI backend for email thread summarization with JWT authentication, encrypted storage, Redis caching, and optional Google Gemini AI integration.

## Features

- 🔐 **Secure JWT Authentication** — Role-based access control (ACCOUNTANT, FIRM_ADMIN, SUPERUSER)
- 📧 **Email Summarization** — AI-powered summaries with mock fallback
- 💾 **Encrypted Storage** — Fernet encryption for sensitive data
- ⚡ **Redis Caching** — High-performance cache layer with fallback
- 🗄️ **Async Database** — SQLAlchemy with PostgreSQL and async support
- 🐳 **Docker Support** — Full Docker & Docker Compose setup for development and production
- 📝 **Database Migrations** — Alembic for version control
- ✅ **Comprehensive Tests** — pytest with async support

## Technology Stack

- **Python 3.12+**
- **FastAPI** — Modern async web framework
- **SQLAlchemy 2.0** — ORM with async support
- **PostgreSQL** — Primary database (`asyncpg`)
- **Redis** — Cache layer
- **Alembic** — Database migrations
- **Pydantic** — Data validation & settings
- **Cryptography** — Fernet encryption
- **JWT** — Token-based authentication
- **Docker & Docker Compose** — Containerization

## Quick Start (Local Development)

### Prerequisites

- Python 3.12 or higher
- PostgreSQL 13+ (or use Docker)
- Redis (or use Docker)
- pip or poetry

### Option 1: Local Installation with Virtual Environment

#### 1. Clone and Setup

```bash
# Navigate to project directory
cd Email_summary_proj

# Create virtual environment
python -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

#### 2. Configure Environment

```bash
# Copy example configuration
cp .env.example .env

# Edit .env with your settings
# Minimum required edits:
# - DATABASE_URL (if not using Docker DB)
# - REDIS_URL (if not using Docker Redis)
# - JWT_SECRET
# - FERNET_KEY (generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
```

#### 3. Initialize Database

```bash
# Run migrations
alembic upgrade head

# Seed test data (optional)
python scripts/seed.py
```

#### 4. Start the Application

```bash
# Start the API server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Application is now running at:** http://localhost:8000

Health check: http://localhost:8000/healthz

---

### Option 2: Docker Installation (Recommended for Full Stack)

#### 1. Build Docker Image

```bash
docker compose build app
```

#### 2. Start Full Stack (PostgreSQL + Redis + App)

```bash
# Start all services
docker compose up -d

# Wait 10 seconds for services to be ready, then run migrations
sleep 10
docker compose exec app alembic upgrade head

# Seed test data (optional)
docker compose exec app python scripts/seed.py
```

**Application is now running at:** http://localhost:8000

#### 3. View Logs

```bash
# Follow app logs
docker compose logs -f app

# Stop services
docker compose down

# Stop and remove volumes
docker compose down -v
```

---

## Configuration

### Environment Variables

Create a `.env` file based on `.env.example`:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Yes | — | PostgreSQL async connection string |
| `REDIS_URL` | Yes | — | Redis connection URL |
| `JWT_SECRET` | Yes | — | Secret key for JWT tokens |
| `FERNET_KEY` | Yes | — | Base64-encoded 32-byte encryption key |
| `GEMINI_API_KEY` | No | Empty | Google Gemini API key (optional) |

### Generate Secure Keys

**Fernet Encryption Key:**
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

**JWT Secret:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Example `.env` (Local Development)

```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/email_summaries
REDIS_URL=redis://localhost:6379/0
JWT_SECRET=your-super-secret-jwt-key-change-in-production
FERNET_KEY=8K3hC-_VH-7tUmXV4nl1ONR0mGPNQTU7FaHGoS8vYmg=
GEMINI_API_KEY=
```

---

## Running the Project

### Locally (After Virtual Environment Setup)

```bash
# Activate venv
source .venv/bin/activate

# Start the app
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# API will be available at http://localhost:8000
# Swagger UI: http://localhost:8000/docs
# ReDoc: http://localhost:8000/redoc
```

### With Docker

```bash
# Start all services
docker compose up

# In another terminal, run migrations (first time only)
docker compose exec app alembic upgrade head

# Seed data (optional)
docker compose exec app python scripts/seed.py

# The API is available at http://localhost:8000
```

### Docker Individual Commands

```bash
# View logs
docker compose logs -f app

# Run specific command in container
docker compose exec app pytest

# Run migrations
docker compose exec app alembic upgrade head

# Seed database
docker compose exec app python scripts/seed.py

# Stop services
docker compose down

# Stop and remove volumes
docker compose down -v
```

---

## Database Operations

### Run Migrations

```bash
# Upgrade to latest schema
alembic upgrade head

# View migration history
alembic history

# Create new migration (after model changes)
alembic revision --autogenerate -m "Add new column"

# Downgrade (careful!)
alembic downgrade -1  # Go back one version
```

### Seed Test Data

Populate the database with example firms, users, clients, and emails:

```bash
python scripts/seed.py
```

**Seeded credentials will print to console for testing.**

---

## API Documentation

### Health Check

```bash
GET http://localhost:8000/healthz
```

### Authentication

**Login:**
```bash
POST http://localhost:8000/api/login
Content-Type: application/json

{
  "email": "accountant@acme.example.com",
  "password": "password123"
}
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

Use in subsequent requests:
```bash
Authorization: Bearer <access_token>
```

### API Endpoints

#### Clients

```bash
# Get all accessible clients
GET /api/clients
Authorization: Bearer <token>

# Get client summary
GET /api/clients/{client_id}/summary
Authorization: Bearer <token>

# Refresh client summary
POST /api/clients/{client_id}/summary/refresh
Authorization: Bearer <token>
```

#### Reports

```bash
# Firm-level reports (FIRM_ADMIN and above)
GET /api/reports/firm
Authorization: Bearer <token>

# Global reports (SUPERUSER only)
GET /api/reports/global
Authorization: Bearer <token>
```

### Auto-Generated API Docs

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## Testing

### Run Tests Locally

```bash
# Activate venv
source .venv/bin/activate

# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_clients.py

# Run with coverage
pytest --cov=app
```

### Run Tests in Docker

```bash
docker compose exec app pytest -v
```

---

## Project Structure

```
.
├── alembic/                    # Database migrations
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 0001_initial.py
├── app/
│   ├── main.py                 # FastAPI app factory
│   ├── models.py               # SQLAlchemy ORM models
│   ├── schemas.py              # Pydantic request/response schemas
│   ├── api/                    # API route handlers
│   │   ├── auth.py             # Authentication endpoints
│   │   ├── clients.py          # Client endpoints
│   │   ├── reports.py          # Reports endpoints
│   │   └── router.py           # Route aggregation
│   ├── services/               # Business logic
│   │   ├── gemini_service.py   # AI summarization service
│   │   ├── summary_service.py  # Summary orchestration
│   │   ├── cache_service.py    # Redis caching
│   │   └── encryption_service.py  # Fernet encryption
│   ├── core/
│   │   └── config.py           # Environment settings
│   ├── db/
│   │   ├── base.py             # SQLAlchemy base
│   │   └── session.py          # Database session
│   └── repositories/
│       └── accountant_repo.py   # Database queries
├── scripts/
│   └── seed.py                 # Database seeding script
├── tests/                      # Test files
│   ├── test_clients.py
│   ├── test_encryption.py
│   └── test_gemini.py
├── docker-compose.yml          # Multi-container setup
├── Dockerfile                  # App image definition
├── requirements.txt            # Python dependencies
├── alembic.ini                 # Alembic configuration
├── pytest.ini                  # pytest configuration
└── README.md                   # This file
```

---

## Optional AI Integration

By default, the app returns deterministic mock summaries. To enable real Google Gemini API calls:

### Install Optional Dependencies

```bash
# With pip
pip install google-generativeai==0.8.6 google-ai-generativelanguage==0.6.15 google-api-python-client==2.198.0

# Or from requirements (if uncommented)
pip install -r requirements.txt
```

### Set Gemini API Key

1. Get an API key from [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Add to `.env`:
   ```env
   GEMINI_API_KEY=your-api-key-here
   ```
3. Restart the app

The `GeminiService` will now call real Gemini APIs when generating summaries.

---

## Docker Compose Details

### Services

| Service | Image | Port | Purpose |
|---------|-------|------|---------|
| `app` | Python 3.12 | 8000 | FastAPI application |
| `db` | PostgreSQL 15 | 5432 | Primary database |
| `redis` | Redis 7 | 6379 | Cache layer |

### Environment Variables in Docker

Edit `docker-compose.yml` to customize:

```yaml
environment:
  - DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/email_summaries
  - REDIS_URL=redis://redis:6379/0
  - JWT_SECRET=change-me-in-prod
  - FERNET_KEY=CHANGE_THIS_TO_A_32_BYTE_BASE64_KEY==
```

### Building for Production

```bash
# Build with specific tag
docker build -t email-summary-api:1.0.0 .

# Push to registry
docker tag email-summary-api:1.0.0 your-registry/email-summary-api:1.0.0
docker push your-registry/email-summary-api:1.0.0
```

---

## Troubleshooting

### Common Issues

**1. "ModuleNotFoundError: No module named 'google'"**
- The `google-generativeai` package is not installed
- Run: `pip install -r requirements.txt`
- Or install individually: `pip install google-generativeai==0.8.6`
- The app falls back to mock responses if the package is unavailable

**2. "Connection refused" (Database/Redis)**
- Ensure PostgreSQL is running: `psql -U postgres`
- Ensure Redis is running: `redis-cli ping`
- With Docker: Run `docker compose up -d db redis`
- Check connections: `DATABASE_URL` and `REDIS_URL` in `.env`

**3. "Invalid Fernet key"**
- Generate a new key:
  ```bash
  python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
  ```
- Update `.env` and restart

**4. "Port already in use"**
- Change ports in `docker-compose.yml` or local app start:
  ```bash
  uvicorn app.main:app --port 8001
  ```

**5. "JWT token expired or invalid"**
- Generate a new `JWT_SECRET` and restart
- Ensure the same secret is used across all instances

**6. "Migrations not running"**
- Ensure `DATABASE_URL` points to accessible postgres
- Run manually: `alembic upgrade head`
- Check status: `alembic current`

### Debug Mode

```bash
# Run with debug logging
LOGLEVEL=DEBUG uvicorn app.main:app --reload

# Or in Docker
docker compose run -e PYTHONUNBUFFERED=1 app python -c "import app.main; app.main.app"
```

### Database Cleanup

```bash
# Drop all tables (careful!)
docker compose down -v

# Reset and start fresh
docker compose up -d db redis
docker compose exec app alembic upgrade head
docker compose exec app python scripts/seed.py
```

---

## Development Workflow

### Adding New Features

1. **Create database migration** (if schema changes):
   ```bash
   alembic revision --autogenerate -m "Add new feature"
   alembic upgrade head
   ```

2. **Add models** in `app/models.py`
3. **Add schemas** in `app/schemas.py`
4. **Create service** in `app/services/`
5. **Add API routes** in `app/api/`
6. **Write tests** in `tests/`
7. **Run tests**: `pytest -v`

### Code Standards

- Follow PEP 8
- Use type hints throughout
- Document with docstrings
- Run tests before commit
- Use async/await for I/O operations

---

## Production Deployment

### Pre-Deployment Checklist

- [ ] Set strong `JWT_SECRET` and `FERNET_KEY`
- [ ] Use production PostgreSQL instance
- [ ] Use production Redis instance
- [ ] Enable HTTPS/TLS
- [ ] Set `GEMINI_API_KEY` if using AI features
- [ ] Run database migrations
- [ ] Test with staging data
- [ ] Set up monitoring/logging
- [ ] Configure backup strategy for PostgreSQL

### Example Docker Deployment

```bash
# Build production image
docker build -t email-summary-api:latest .

# Run with prod environment
docker run -d \
  --name email-api \
  -p 8000:8000 \
  -e DATABASE_URL="postgresql+asyncpg://user:pass@prod-db:5432/db" \
  -e REDIS_URL="redis://prod-redis:6379/0" \
  -e JWT_SECRET="your-prod-secret" \
  -e FERNET_KEY="your-prod-key" \
  email-summary-api:latest
```

---

## Support & Contributing

For issues, questions, or contributions:

1. Check the [Troubleshooting](#troubleshooting) section
2. Review existing test cases in `tests/`
3. Check API docs at `/docs` endpoint
4. Review `doc.md` for architecture details

---

## License

This project is provided as-is for educational and commercial use.

---

## Changelog

### v0.1.0 (Initial Release)
- Email summarization with Gemini AI
- JWT authentication with role-based access
- PostgreSQL + Redis + FastAPI stack
- Docker & Docker Compose support
- Comprehensive test suite
