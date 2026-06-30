# Email Summary Project Documentation

## Project Overview

This project is a FastAPI application for email summarization and reporting. It stores firms, accountants, clients, emails, and generated email summaries. Authentication is JWT-based, and role-based access control limits what users can do.

Key areas:
- `app/main.py` — FastAPI app entrypoint
- `app/api/router.py` — API router aggregation
- `app/api/auth.py` — authentication and authorization
- `app/api/clients.py` — client and summary endpoints
- `app/api/reports.py` — reporting endpoints
- `app/services/summary_service.py` — email summary workflow
- `app/services/cache_service.py` — caching layer
- `app/services/encryption_service.py` — data encryption/decryption
- `app/services/gemini_service.py` — external AI summary generation
- `app/db/session.py` — database session dependency
- `app/models.py` — ORM models
- `app/schemas.py` — request/response schemas

---

## API Router and Application Startup

### `app/main.py`
- Creates the FastAPI instance with the project title.
- Includes the main API router under `/api`.
- Exposes a health check at `/healthz`.

### `app/api/router.py`
- Aggregates all sub-routers:
  - `auth.router` at `/api` for login
  - `clients.router` at `/api/clients`
  - `reports.router` at `/api/reports`

---

## Authentication and Authorization

### Key functions and classes
- `authenticate(db, email, password)`
  - Looks up an accountant by email.
  - Verifies the password using bcrypt.
- `login(payload, db)`
  - API endpoint: `POST /api/login`
  - Accepts `email` and `password`.
  - Returns a JWT token with `sub`, `exp`, and `role` claims.
- `get_current_accountant(credentials, db)`
  - Validates incoming bearer token.
  - Decodes JWT and loads the accountant from the DB.
- `require_role(min_role)`
  - Returns a dependency that enforces minimum role access.
  - Roles are ordered: `ACCOUNTANT < FIRM_ADMIN < SUPERUSER`.

### Flow

```mermaid
flowchart TD
    A[Client request] --> B[FastAPI dependency injection]
    B --> C[get_current_accountant]
    C --> D[JWT decode + validate]
    D --> E[DB lookup accountant]
    E --> F[return current user]
    F --> G[require_role (optional)]
    G --> H[endpoint logic executes]
```

### Role behavior
- `ACCOUNTANT` — basic user for firm-own data.
- `FIRM_ADMIN` — can access firm-level reports and same firm data.
- `SUPERUSER` — can access all data across firms.

---

## Client and Summary Endpoints

### `app/api/clients.py`

#### `GET /api/clients`
- Endpoint: `list_clients`
- Dependency: `get_current_accountant`
- Behavior:
  - If user is `SUPERUSER`, returns all clients.
  - Otherwise, returns clients filtered by `current.firm_id`.
- Response schema: `list[ClientRead]`.

#### `GET /api/clients/{client_id}/summary`
- Endpoint: `get_summary`
- Dependencies: `get_current_accountant`, `get_db`
- Behavior:
  1. Validate the client exists.
  2. Check access: `SUPERUSER` can access all, others only same firm.
  3. Use `SummaryService.get_summary(client_id)`.
  4. Read email count and last refreshed timestamp.
  5. Return `SummaryRead`.

#### `POST /api/clients/{client_id}/summary/refresh`
- Endpoint: `refresh_summary`
- Behavior:
  1. Validate client and access.
  2. Delete cache entry: `summary:{client_id}`.
  3. Call `SummaryService.generate_summary(client_id)`.
  4. Return the latest summary and metadata.

### Summary service flow

```mermaid
flowchart TD
    A[GET/POST summary endpoint] --> B[Validate client + permission]
    B --> C[SummaryService]
    C --> D[Cache lookup / regenerate]
    D --> E[Load emails from DB]
    E --> F[Build prompt from emails]
    F --> G[Call GeminiService or mock]
    G --> H[Validate JSON response]
    H --> I[Encrypt payload]
    I --> J[Store EmailSummary in DB]
    J --> K[Cache plaintext summary]
    K --> L[Return response]
```

---

## Reporting Endpoints

### `app/api/reports.py`

#### `GET /api/reports/firm`
- Endpoint: `firm_report`
- Dependency: `require_role(RoleEnum.FIRM_ADMIN)`
- Behavior:
  - Only `FIRM_ADMIN` and above can call this.
  - Counts email summaries for the firm of the current user.
  - Returns a dictionary with `firm_id` and `summary_count`.

#### `GET /api/reports/global`
- Endpoint: `global_report`
- Dependency: `require_role(RoleEnum.SUPERUSER)`
- Behavior:
  - Only `SUPERUSER` can call this.
  - Groups email summaries by firm and returns counts for each firm.

### Flow

```mermaid
flowchart TD
    A[Request /reports/firm or /reports/global] --> B[get_current_accountant]
    B --> C[require_role check]
    C --> D[run SQL aggregate query]
    D --> E[return report payload]
```

---

## Main Service Components

### `app/services/summary_service.py`

#### `SummaryService`
- `__init__(db)`
  - Saves the async DB session.
- `_load_emails_for_client(client_id)`
  - Loads emails ordered by `sent_at` for a client.
- `_build_prompt(emails)`
  - Converts email thread into a single prompt string for AI.
- `generate_summary(client_id)`
  - Loads emails.
  - Builds the AI prompt.
  - Calls `gemini_service.call_gemini(prompt)`.
  - Validates the returned JSON contains required keys.
  - Encrypts JSON and stores/updates `EmailSummary`.
  - Caches plaintext summary.
- `get_summary(client_id)`
  - First attempts cache read.
  - If missing, loads `EmailSummary` from DB.
  - If missing, regenerates summary.
  - Decrypts stored summary and returns it.

#### Dependency helper
- `get_summary_service(db)` returns `SummaryService(db)`.

### `app/services/cache_service.py`
- `CacheService(settings.REDIS_URL)` is instantiated globally.
- Uses Redis async client by default.
- Falls back to in-memory cache if Redis fails.
- Methods:
  - `get(key)`: returns JSON-decoded value or fallback.
  - `set(key, value, ttl)`: caches JSON-serialized value.
  - `delete(key)`: removes cached key.

### `app/services/encryption_service.py`
- Uses Fernet symmetric encryption.
- Methods:
  - `encrypt(plaintext: bytes) -> str`
  - `decrypt(token: str) -> bytes`
- Used to protect email summary payloads at rest in `EmailSummary.encrypted_summary`.

### `app/services/gemini_service.py`
- `GeminiService(api_key, model)` creates AI request logic.
- If no `GEMINI_API_KEY`, returns a deterministic mock summary.
- In production, sends a request to OpenAI-compatible endpoint.
- If the returned content is not valid JSON, attempts to extract JSON from the response text.
- Falls back to mock response for request failures or unauthorized API access.

---

## Database and Models

### `app/db/session.py`
- `engine = create_async_engine(settings.DATABASE_URL, future=True, echo=False)`
- `AsyncSessionLocal = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)`
- `get_db()` yields an async session dependency for FastAPI.

### `app/db/base.py`
- Defines `Base = declarative_base()` used by ORM models.

### Important ORM models in `app/models.py`
- `RoleEnum` — user roles: `ACCOUNTANT`, `FIRM_ADMIN`, `SUPERUSER`
- `Firm` — contains firms and relationships to `Accountant` and `Client`
- `Accountant` — user accounts with `role` and links to `Firm`
- `Client` — firm client records, related to `Email` and `EmailSummary`
- `Email` — stored email messages in a client thread
- `EmailSummary` — stores encrypted summary data, email count, and `last_refreshed`

### Key fields
- `Accountant.firm_id` determines firm scoping.
- `Client.firm_id` restricts client access to firm users.
- `Email.client_id` and `EmailSummary.client_id` connect email threads to summaries.
- `EmailSummary.encrypted_summary` stores encrypted payload.

---

## Schemas

### `app/schemas.py`
- `Token` — response model for login tokens.
- `LoginIn` defined in auth.py for login request.
- `ClientRead` — client response schema.
- `SummaryPayload` — summary content structure.
- `SummaryRead` — full summary response including metadata.
- `AccountantRead`, `FirmRead`, `EmailRead` — data models for future usage.

---

## Typical Request Flow Examples

### 1. Login Flow

```mermaid
flowchart TB
    A[POST /api/login] --> B[auth.login]
    B --> C[authenticate(email,password)]
    C --> D[get_accountant_by_email]
    D --> E[verify password]
    E --> F[create JWT token]
    F --> G[return access_token]
```

### 2. Get Summary Flow

```mermaid
flowchart TD
    A[GET /api/clients/{client_id}/summary] --> B[get_current_accountant]
    B --> C[check client exists]
    C --> D[verify firm access]
    D --> E[SummaryService.get_summary]
    E --> F[cache lookup]
    F -- hit --> G[return cached summary]
    F -- miss --> H[load summary from DB]
    H -- found --> I[decrypt & return]
    H -- missing --> J[generate_summary]
    J --> K[load emails]
    K --> L[build AI prompt]
    L --> M[GeminiService.call_gemini]
    M --> N[encrypt + store + cache]
    N --> O[return summary]
```

### 3. Refresh Summary Flow

```mermaid
flowchart TD
    A[POST /api/clients/{client_id}/summary/refresh] --> B[get_current_accountant]
    B --> C[verify client and firm access]
    C --> D[delete cache entry]
    D --> E[SummaryService.generate_summary]
    E --> F[load emails]
    F --> G[build prompt]
    G --> H[call GeminiService]
    H --> I[store encrypted summary]
    I --> J[cache plaintext summary]
    J --> K[return latest summary]
```

---

## Testing and Seed Data

The seed script populates the database with:
- 2 firms (`Acme Accounting`, `Global Tax Services`)
- 7 accountants including:
  - accountants
  - firm admins
  - superusers
- 5 clients across both firms
- multiple email threads with different lengths and complexity
- edge cases such as a client with zero emails for summary generation testing

This is useful for verifying:
- role-based access
- firm isolation
- summary generation and refresh
- report filtering
- cache behavior

---

## Notes and Recommendations

- The app uses `AsyncSession` and `postgresql+asyncpg`.
- `GeminiService` uses a mock fallback when `GEMINI_API_KEY` is not configured.
- `SummaryService` stores encrypted summaries and caches plaintext results.
- `require_role` is the central access control helper for protected endpoints.

If you want, I can also add a second doc section showing:
- examples of requests/responses
- best tests to run for each role
- exact route names with payloads
