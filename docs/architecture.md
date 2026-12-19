# System Architecture

SnipLink is designed around a **read-heavy URL redirection workload** where redirects vastly outnumber link creations. It separates routing, business logic, persistence, caching, and analytics into clean, testable layers.

## High-Level Architecture Diagram

```mermaid
flowchart LR
    Client["Client / Browser"] -->|HTTPS| Edge["Nginx / Load Balancer / Vercel"]
    Edge -->|SPA Static Assets| FE["React + Vite Frontend"]
    Edge -->|"/api/v1/* & /{short_code}"| API1["FastAPI Instance 1"]
    Edge -->|"/api/v1/* & /{short_code}"| API2["FastAPI Instance N"]

    subgraph SharedState["Shared Stateful Services"]
        Redis[("Redis 7\nRead-Through Cache\n+ Rate Limiter")]
        PG[("PostgreSQL 16\nUsers, URLs,\nClick Analytics")]
    end

    API1 <-->|"1. Lookup / Invalidate\n(TTL + Negative Cache)"| Redis
    API2 <-->|"1. Lookup / Invalidate\n(TTL + Negative Cache)"| Redis

    API1 <-->|"2. Cache Miss / CRUD\n(Pooled SQLAlchemy)"| PG
    API2 <-->|"2. Cache Miss / CRUD\n(Pooled SQLAlchemy)"| PG

    API1 -.->|"3. Background Task\n(Click Event + Atomic +1)"| PG
    API2 -.->|"3. Background Task\n(Click Event + Atomic +1)"| PG
```

## Request Flows

### 1. Short URL Redirection (`GET /{short_code}`)
1. **Rate Limit Middleware** checks the Redis fixed-window counter (`rl:redirect:{ip}:{window}`).
2. **Redis Read-Through Lookup** checks `url:{short_code}`:
   - **Cache Hit**: returns HTTP `302` (or configured `301`) immediately with `X-Cache: HIT` — **zero DB read**.
   - **Negative Hit (`__NOT_FOUND__`)**: returns HTTP `404` immediately, preventing cache-penetration bursts from reaching PostgreSQL.
   - **Cache Miss**: executes an indexed lookup on `urls.short_code` / `urls.custom_alias`. If active and unexpired, warms Redis with a TTL capped by the remaining seconds until `expires_at`.
3. **Asynchronous Click Recording** runs via FastAPI `BackgroundTasks` in a fresh DB session:
   - Parses `User-Agent` into device category and browser family.
   - Normalizes HTTP `Referer` to hostname.
   - Computes a daily-rotated HMAC-SHA256 `visitor_identifier` (**never stores raw IPs**).
   - Inserts a `click_analytics` row and atomically increments `urls.click_count`.

### 2. URL Mutation & Cache Invalidation (`PUT`/`DELETE /api/v1/urls/{id}`)
1. Authenticates JWT and verifies resource ownership (`url.user_id == current_user.id`).
2. Updates or deletes the row in PostgreSQL within a transaction.
3. Explicitly deletes both the old and new Redis keys (`url:{old_code}`, `url:{new_alias}`) to prevent stale redirects. If the updated URL is active and unexpired, Redis is immediately re-warmed.

## Engineering Decisions

| Concern | Decision | Rationale |
|---|---|---|
| **Short Code Generation** | CSPRNG integer in `[0, 62^7)` → Base62 (`3.52T` keys) + DB `UNIQUE` constraint retry | Avoids leaking link count or enabling sequential enumeration; requires **no central coordinator** across horizontally scaled nodes. |
| **Redirect Status Code** | `302 Found` (default, configurable to `301`) | `301` causes browsers to permanently cache redirects, bypassing click analytics, expiration checks, and destination edits. |
| **Caching Policy** | Redis read-through + expiration-capped TTL + 30s negative cache | Shields PostgreSQL during viral traffic spikes and invalid-code scans while keeping stale-data risk near zero. |
| **Password Hashing** | Argon2id (`argon2-cffi`) | Memory-hard modern standard recommended by OWASP; immune to bcrypt's 72-byte password truncation limit. |
| **Rate Limiting** | Redis pipeline `INCR` + `EXPIRE` (per-instance memory fallback if Redis is unreachable) | Enforces consistent quotas across multiple backend replicas; fails gracefully instead of taking down traffic if Redis blinks. |
| **Visitor Privacy** | Daily-rotated HMAC-SHA256(`secret:YYYY-MM-DD`, `ip|ua`) | Raw IP addresses are never persisted; prevents cross-day user tracking. **Limitation**: unique counts are per-day approximations (shared NAT/corporate VPNs collapse users; switching networks/browsers creates a new hash). |

## Horizontal Scaling Strategy

SnipLink backend instances are **stateless** when backed by shared PostgreSQL and Redis:
- **No in-process session state**: JWTs are verified independently on every replica using the shared `SECRET_KEY`.
- **Shared rate limits & cache**: Redis coordinates both hot URL caching and rate-limit counters across all instances.
- **No central ID generator**: CSPRNG-seeded Base62 codes with PostgreSQL `UNIQUE` constraints let replicas create URLs concurrently without lock contention.
- **Connection pooling**: SQLAlchemy manages a bounded pool (`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`) per worker; for very large replica counts, place **PgBouncer** in front of PostgreSQL.
- **Deployment prerequisite**: Actual horizontal scaling requires deploying 2+ backend containers behind a load balancer (such as Nginx `least_conn` or a cloud platform balancer) pointing to managed PostgreSQL and Redis. A single-container or SQLite deployment is **not** horizontally scalable.
