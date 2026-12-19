# SnipLink — Scalable URL Shortener

A production-ready, full-stack **Scalable URL Shortener** built with **FastAPI**, **PostgreSQL**, **Redis**, **React**, **Vite**, **Tailwind CSS**, and **Recharts**.

Designed to demonstrate real-world backend engineering: clean modular architecture, CSPRNG-seeded Base62 short codes, Redis read-through caching with negative caching and explicit invalidation, distributed rate limiting, Argon2id + JWT authentication, privacy-conscious click analytics, Alembic migrations, Docker Compose orchestration, and GitHub Actions CI.

---

## Problem Statement

Long URLs are difficult to share, track, and manage across campaigns and channels. Naive URL shorteners hit the primary database on every redirect, lack abuse protection, leak link counts via sequential IDs, and store raw visitor IP addresses. SnipLink solves these problems with a cache-first read path, asynchronous analytics recording, strict input/scheme validation, and stateless horizontal scalability.

---

## Features

- **URL Shortening**: Fast CSPRNG-seeded Base62 short codes (`62^7 ≈ 3.52T` combinations), custom aliases, reserved-route protection, strict `http`/`https` validation, self-redirect loop prevention, and optional expiration timestamps.
- **High-Performance Redirection**: HTTP `302` (default, configurable to `301`) backed by Redis read-through caching, expiration-capped TTLs, and 30-second negative caching against cache-penetration attacks.
- **Authentication & Ownership**: Registration, login, logout, profile updates, password changes, Argon2id hashing, JWT access tokens, and strict per-user ownership isolation.
- **Dashboard & Link Management**: Real-time KPI cards, search with debounce, status filters (`all`, `active`, `expired`, `inactive`), sorting, pagination, edit/pause/resume/delete modals, and one-click clipboard copy.
- **Analytics System** *(100% real DB data — never mocked)*:
  - Total clicks & privacy-conscious daily-rotated unique visitors.
  - Interactive Daily / Weekly / Monthly Recharts timelines.
  - Device category pie chart, browser breakdown bar chart, top referrers, and recent click log.
  - Optional country tracking strictly when a trusted edge GeoIP header (`GEOIP_HEADER_NAME`) is configured.
- **QR Codes**: Instant high-error-correction QR code generation and PNG download.
- **Hardened API & Operations**: Tiered Redis rate limiting, structured JSON logging with `X-Request-ID`, centralized error envelopes, security headers, Swagger/ReDoc docs, `/health` & `/ready` probes.
- **Modern UI**: Responsive SaaS design with persistent light and dark modes.

---

## Architecture

```mermaid
flowchart LR
    Client["Browser / Client"] --> Proxy["Nginx / Vercel"]
    Proxy -->|Static SPA| FE["React + Vite"]
    Proxy -->|API & Redirects| BE["FastAPI Replicas"]
    BE <-->|Cache & Rate Limits| Redis[("Redis 7")]
    BE <-->|Pooled SQLAlchemy| PG[("PostgreSQL 16")]
    BE -.->|Background Analytics| PG
```

See detailed diagrams and engineering trade-offs in:
- [docs/architecture.md](docs/architecture.md)
- [docs/database-design.md](docs/database-design.md)
- [docs/api-documentation.md](docs/api-documentation.md)

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, Vite 6, Tailwind CSS 3, Axios, React Router 6, Recharts, `qrcode.react`, Lucide Icons, Vitest |
| **Backend** | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PyJWT, Argon2id (`argon2-cffi`), `user-agents` |
| **Database & Cache** | PostgreSQL 16 (connection pooling), Redis 7 (LRU cache + atomic rate limiting) |
| **Infrastructure** | Docker, Docker Compose, Nginx, GitHub Actions CI, Render Blueprint (`render.yaml`), Vercel (`vercel.json`) |

---

## Screenshots

> Add genuine screenshots captured from your running local or deployed instance under `docs/screenshots/` and update the links below:
> - `docs/screenshots/landing.png` — Landing page (hero shortener + dark/light mode)
> - `docs/screenshots/dashboard.png` — Dashboard with KPI cards & traffic trend chart
> - `docs/screenshots/urls.png` — URL management table with search, filters, QR modal
> - `docs/screenshots/analytics.png` — Detailed link analytics & device/browser charts

---

## Repository Structure

```text
scalable-url-shortener/
├── frontend/                  # React + Vite + Tailwind CSS SPA
│   ├── src/
│   │   ├── components/        # Reusable UI, modals, sidebar, QR modal
│   │   ├── context/           # AuthContext & ThemeContext
│   │   ├── hooks/             # useCopy, useDebounce
│   │   ├── pages/             # Landing, Login, Register, Dashboard, URLs, Analytics, Settings, 404
│   │   ├── services/          # Axios client & API modules
│   │   ├── tests/             # Vitest component tests
│   │   └── utils/             # Formatters & validators
│   ├── Dockerfile
│   ├── nginx.conf
│   └── vercel.json
├── backend/                   # FastAPI REST API
│   ├── app/
│   │   ├── api/v1/            # auth, urls, analytics, system routers
│   │   ├── core/              # config, security, logging, exceptions
│   │   ├── db/                # SQLAlchemy session pooling & Redis client
│   │   ├── middleware/        # rate_limit, request_logging, security_headers
│   │   ├── models/            # User, ShortURL, ClickEvent ORM models
│   │   ├── repositories/      # Data-access layer
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── services/          # Business logic, Base62, cache, analytics
│   │   ├── redirects.py       # Root /{short_code} redirect handler
│   │   └── main.py            # FastAPI application factory
│   ├── alembic/               # Database migrations
│   ├── tests/                 # pytest test suite (unit + integration)
│   ├── Dockerfile
│   └── entrypoint.sh
├── nginx/nginx.conf           # Optional reverse proxy unifying API + SPA on port 80
├── docs/                      # Architecture, DB design, API docs
├── .github/workflows/ci.yml   # Automated lint, migration, test, build & Docker CI
├── docker-compose.yml
├── render.yaml                # Render Blueprint for backend + PostgreSQL + Redis
└── .env.example
```

---

## Quick Start (Docker Compose)

1. **Clone the repository and configure environment variables:**
   ```bash
   git clone https://github.com/<your-username>/scalable-url-shortener.git
   cd scalable-url-shortener
   cp .env.example .env
   ```
   Edit `.env` and replace `SECRET_KEY`, `VISITOR_HASH_SECRET`, and `POSTGRES_PASSWORD` with strong random values.

2. **Start the full stack:**
   ```bash
   docker compose up --build
   ```
   *(Add `--profile proxy` to also expose the unified Nginx reverse proxy on `http://localhost`.)*

3. **Access the services:**
   - Frontend: `http://localhost:3000`
   - Backend API: `http://localhost:8000`
   - Swagger UI: `http://localhost:8000/docs`
   - Health / Readiness: `http://localhost:8000/health` and `http://localhost:8000/ready`

Alembic migrations run automatically on backend container startup via `backend/entrypoint.sh`.

---

## Local Development (Without Docker)

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt

# Run migrations (uses SQLite by default when DATABASE_URL is unset)
alembic upgrade head

# Start API server
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api`, `/health`, and `/ready` to `http://localhost:8000`.

---

## Environment Variables

| Variable | Required in Prod | Description |
|---|---|---|
| `ENVIRONMENT` | Yes | `development`, `staging`, or `production` |
| `BASE_URL` | Yes | Public backend URL used to build short links (no trailing slash) |
| `CORS_ORIGINS` | Yes | Comma-separated allowed frontend origins |
| `SECRET_KEY` | Yes | Strong 32+ char random secret for JWT signing |
| `VISITOR_HASH_SECRET` | Yes | Separate secret for daily-rotated HMAC visitor hashing |
| `DATABASE_URL` | Yes | PostgreSQL URL (`postgresql://` is normalized to `postgresql+psycopg://` automatically) |
| `REDIS_URL` | Yes | Redis connection URL |
| `REDIRECT_STATUS_CODE` | No | `302` (default, accurate analytics) or `301` |
| `TRUST_PROXY_HEADERS` | No | Set `true` only behind a trusted proxy/load balancer |
| `CACHE_TTL_SECONDS` | No | Redis TTL for cached redirects (default `3600`) |
| `NEGATIVE_CACHE_TTL_SECONDS` | No | TTL for negative-cache sentinels (default `30`) |
| `RATE_LIMIT_ENABLED` | No | Enable/disable rate limiting middleware (default `true`) |
| `GEOIP_HEADER_NAME` | No | Optional edge country header (e.g., `CF-IPCountry`) |
| `VITE_API_URL` | Yes (FE) | Backend base URL baked into the Vite production build |
| `VITE_SHORT_BASE_URL` | No (FE) | Display short domain (defaults to `VITE_API_URL`) |

---

## Running Tests

### Backend (`pytest` + `ruff`)
```bash
cd backend
ruff check app tests
pytest --cov=app --cov-report=term-missing
```

### Frontend (`vitest` + production build)
```bash
cd frontend
npm test
npm run build
```

---

## Production Deployment

### 1. Backend + PostgreSQL + Redis (Render)
This repo includes [`render.yaml`](render.yaml) defining:
- `sniplink-api` (Docker web service using `backend/Dockerfile`, auto-running Alembic migrations on boot)
- `sniplink-db` (Managed PostgreSQL)
- `sniplink-redis` (Managed Redis with `allkeys-lru` eviction)

Deploy via **Render Dashboard → New → Blueprint**, then set:
- `BASE_URL` → your Render API URL (or custom short domain)
- `CORS_ORIGINS` → your Vercel frontend URL

### 2. Frontend (Vercel)
Import the repo into **Vercel**, set **Root Directory** to `frontend`, and configure:
- `VITE_API_URL` → your deployed backend URL
- `VITE_SHORT_BASE_URL` → your deployed backend / short domain URL

`frontend/vercel.json` is preconfigured for SPA client-side routing.

---

## Scalability & Known Limitations

- **Horizontal scaling**: Multiple FastAPI replicas share PostgreSQL and Redis seamlessly. Ensure `SECRET_KEY`, `VISITOR_HASH_SECRET`, `DATABASE_URL`, and `REDIS_URL` are identical across replicas and place them behind a load balancer.
- **Unique visitors**: Uses daily-rotated HMAC-SHA256(`secret:YYYY-MM-DD`, `ip|user-agent`). No raw IP is stored, so counts are privacy-friendly daily approximations (users sharing a corporate NAT/VPN collapse to one visitor; users switching networks count again).
- **JWT logout**: Logout clears the client token and acknowledges server-side; for immediate token revocation across devices before expiry, add a Redis JWT `jti` denylist or refresh-token table.
- **Background click writes**: Recorded via FastAPI `BackgroundTasks` for fast redirect latency. At ultra-high write throughput (10k+ RPS), replace with a durable queue (Redis Streams / Kafka / Celery) with batch inserts into PostgreSQL.
- **Country analytics**: Disabled unless a trusted reverse proxy sets the configured `GEOIP_HEADER_NAME`.
