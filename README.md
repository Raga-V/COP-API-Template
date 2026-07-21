# COP API Template

> **Production-grade FastAPI skeleton** — MySQL · SQLAlchemy (async) · JWT auth · Full security hardening

---

## Features

| Layer | Technology | Notes |
|---|---|---|
| Web framework | FastAPI 0.111 | Async, OpenAPI auto-docs |
| Database | MySQL 8 + SQLAlchemy 2 (asyncmy) | Async ORM, parameterised queries only |
| Authentication | JWT (access + refresh tokens) | HS256, bcrypt passwords |
| Transport security | HTTPS redirect + HSTS + TLS 1.2/1.3 | Nginx stub included |
| Input validation | Pydantic v2 strict schemas | Password complexity enforced |
| Rate limiting | slowapi (token bucket) | Per-IP, configurable |
| CORS | Strict allowlist | Deny-all by default |
| Security headers | HSTS, CSP, X-Frame-Options, etc. | Applied on every response |
| Containerisation | Multi-stage Docker + Compose | Non-root user, no secrets baked in |
| Tests | pytest-asyncio + SQLite in-memory | No live MySQL required |

---

## Project Structure

```
COP-API-Template/
├── app/
│   ├── main.py            # FastAPI app factory + middleware wiring
│   ├── config.py          # Pydantic BaseSettings (reads .env)
│   ├── dependencies.py    # get_db, get_current_user, get_current_active_user, get_current_superuser
│   ├── core/
│   │   ├── security.py    # JWT create/decode, bcrypt hash/verify
│   │   ├── middleware.py  # HTTPS redirect, security headers, request logging
│   │   └── exceptions.py  # Global exception handlers
│   ├── db/
│   │   ├── base.py        # SQLAlchemy DeclarativeBase + naming conventions
│   │   ├── session.py     # Async engine + session factory (TLS to MySQL)
│   │   └── init_db.py     # create_tables() called at startup
│   ├── models/user.py     # User ORM model
│   ├── schemas/user.py    # Pydantic request/response schemas
│   ├── crud/user.py       # ORM-only CRUD helpers
│   └── api/v1/
│       ├── auth.py        # POST /auth/register, /auth/login, /auth/refresh
│       └── users.py       # GET/PATCH /users/me, GET/DELETE /users/{id}
├── nginx/nginx.conf       # TLS reverse-proxy config (HTTP→HTTPS, TLS 1.2/1.3)
├── tests/
│   ├── conftest.py        # Fixtures: test DB + HTTPX client
│   └── test_health.py     # Smoke tests for all auth + user flows
├── Dockerfile             # Multi-stage, non-root runtime image
├── docker-compose.yml     # App + MySQL 8 services
├── .env.example           # Template — copy to .env and fill in values
├── pyproject.toml         # PEP 621 project metadata + pytest config
├── requirements.txt       # Pinned production dependencies
└── requirements-dev.txt   # Dev/test dependencies
```

---

## Quick Start

### 1. Clone & configure

```bash
git clone https://github.com/Raga-V/COP-API-Template.git
cd COP-API-Template
cp .env.example .env
```

Edit `.env` — at minimum:
- `SECRET_KEY` — generate with `python -c "import secrets; print(secrets.token_hex(32))"`
- `DATABASE_URL` — `mysql+asyncmy://user:pass@host:3306/db`
- `MYSQL_ROOT_PASSWORD`, `MYSQL_USER`, `MYSQL_PASSWORD`

### 2. Run with Docker Compose (recommended)

```bash
docker-compose up --build
```

The API will be available at `http://localhost:8000`.

> **Note:** In production, set `DEBUG=false` and put Nginx in front for TLS (see `nginx/nginx.conf`).

### 3. Run locally (development)

```bash
python -m venv .venv
.venv\Scripts\activate      # Windows
pip install -r requirements-dev.txt

# Set DEBUG=true in .env to enable /docs
uvicorn app.main:app --reload --port 8000
```

Visit `http://localhost:8000/docs` for interactive API docs (DEBUG mode only).

---

## API Endpoints

### Health
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | None | Liveness probe |

### Authentication
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/v1/auth/register` | None | Create account |
| POST | `/api/v1/auth/login` | None | Login → JWT tokens |
| POST | `/api/v1/auth/refresh` | Refresh token | Rotate tokens |

### Users
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/v1/users/me` | Bearer token | Own profile |
| PATCH | `/api/v1/users/me` | Bearer token | Update own profile |
| GET | `/api/v1/users/{id}` | Superuser | Any user profile |
| DELETE | `/api/v1/users/{id}` | Superuser | Delete user |

---

## Security Architecture

### Transport
- All HTTP requests are **redirected to HTTPS** (301) via middleware
- **HSTS** enforced: `max-age=31536000; includeSubDomains; preload`
- Nginx configured for **TLS 1.2/1.3 only** with strong cipher suites
- MySQL connections use **TLS** (`DB_SSL_REQUIRED=true`)

### Authentication
- **bcrypt** password hashing (no plaintext ever stored or logged)
- **JWT access tokens** expire in 30 minutes (configurable)
- **JWT refresh tokens** expire in 7 days (configurable)
- Access and refresh tokens carry a `type` claim — cannot be interchanged
- Login returns a **generic error** regardless of whether username or password is wrong (prevents user enumeration)

### Input Validation
- All requests validated through **Pydantic v2** schemas
- Password complexity enforced: uppercase, lowercase, digit, special char
- All DB queries via **SQLAlchemy ORM** — no raw SQL strings (SQL injection structurally impossible)

### Headers
Every response includes:
```
Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Referrer-Policy: no-referrer
Content-Security-Policy: default-src 'self'; frame-ancestors 'none'
Permissions-Policy: geolocation=(), microphone=(), camera=(), payment=()
```

### Rate Limiting
Default: **60 requests/minute per IP** (configurable via `RATE_LIMIT_PER_MINUTE`).

---

## Running Tests

```bash
pip install -r requirements-dev.txt
pytest tests/ -v --cov=app --cov-report=term-missing
```

Tests use **SQLite in-memory** — no MySQL instance required.

---

## Environment Variables Reference

| Variable | Required | Default | Description |
|---|---|---|---|
| `SECRET_KEY` | ✅ | — | JWT signing key (min 32 chars) |
| `DATABASE_URL` | ✅ | — | `mysql+asyncmy://...` |
| `DB_SSL_REQUIRED` | | `true` | Enforce TLS to MySQL |
| `DEBUG` | | `false` | Enable docs + SQL logging |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | | `30` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | | `7` | Refresh token lifetime |
| `CORS_ORIGINS` | | `[]` | Allowed origins (deny-all if empty) |
| `RATE_LIMIT_PER_MINUTE` | | `60` | Requests per IP per minute |
| `PORT` | | `8443` | HTTPS listener port |

---

## Production Checklist

- [ ] Generate a strong `SECRET_KEY` (`secrets.token_hex(32)`)
- [ ] Set `DEBUG=false`
- [ ] Configure `CORS_ORIGINS` to your actual frontend domain(s)
- [ ] Place Nginx in front with a valid TLS certificate (see `nginx/nginx.conf`)
- [ ] Set `DB_SSL_REQUIRED=true` and configure MySQL with TLS
- [ ] Bind uvicorn to `127.0.0.1` only (Nginx proxies to it)
- [ ] Run as non-root user (Dockerfile does this automatically)
- [ ] Set up log aggregation and alerting
