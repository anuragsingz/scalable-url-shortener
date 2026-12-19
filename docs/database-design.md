# Database Design

SnipLink uses **PostgreSQL 16** (with SQLAlchemy 2.0 ORM and Alembic migrations) for durable, normalized relational storage. All local unit tests run against SQLite using the exact same ORM models and Alembic migration script.

## Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ URLS : "creates (optional)"
    URLS ||--o{ CLICK_ANALYTICS : "records"

    USERS {
        int id PK
        varchar(50) username UK "NOT NULL, indexed"
        varchar(255) email UK "NOT NULL, indexed"
        varchar(255) hashed_password "NOT NULL (Argon2id)"
        timestamptz created_at "NOT NULL"
    }

    URLS {
        int id PK
        int user_id FK "NULL allowed for public links, ON DELETE CASCADE"
        text original_url "NOT NULL"
        varchar(64) short_code UK "NOT NULL, indexed"
        varchar(64) custom_alias UK "NULLABLE, indexed"
        varchar(120) title "NULLABLE"
        int click_count "NOT NULL, default 0"
        timestamptz created_at "NOT NULL, indexed"
        timestamptz expires_at "NULLABLE, indexed"
        boolean is_active "NOT NULL, default true, indexed"
    }

    CLICK_ANALYTICS {
        int id PK
        int url_id FK "NOT NULL, ON DELETE CASCADE, indexed"
        timestamptz clicked_at "NOT NULL, indexed"
        varchar(512) referrer "NULLABLE (hostname only)"
        varchar(32) device_type "NOT NULL (desktop/mobile/tablet/bot/other)"
        varchar(64) browser "NOT NULL"
        varchar(64) country "NULLABLE (only if GeoIP header configured)"
        varchar(64) visitor_identifier "NULLABLE (daily HMAC-SHA256 hash)"
    }
```

## Indexing Strategy

| Table | Index | Purpose |
|---|---|---|
| `users` | `ix_users_email` (UNIQUE), `ix_users_username` (UNIQUE) | Instant login/registration conflict checks. |
| `urls` | `ix_urls_short_code` (UNIQUE) | Primary O(log n) lookup for redirect cache misses. |
| `urls` | `ix_urls_custom_alias` (UNIQUE) | Enforces global uniqueness across custom aliases. |
| `urls` | `ix_urls_lookup_active (short_code, is_active)` | Covers active-status lookup checks. |
| `urls` | `ix_urls_user_created (user_id, created_at)` | Fast default pagination on the user dashboard. |
| `urls` | `ix_urls_user_active_expires (user_id, is_active, expires_at)` | Accelerates active/expired status filtering. |
| `click_analytics` | `ix_click_analytics_url_clicked (url_id, clicked_at)` | Fast daily/weekly/monthly time-series scans. |
| `click_analytics` | `ix_click_analytics_url_visitor (url_id, visitor_identifier)` | Fast `COUNT(DISTINCT visitor_identifier)` queries. |

## Migrations (Alembic)

Migrations are located in `backend/alembic/versions/`:
- `0001_initial_schema.py` — creates `users`, `urls`, and `click_analytics` with all constraints and indexes.

Common commands (run inside `backend/`):
```bash
# Apply all pending migrations
alembic upgrade head

# Roll back one revision
alembic downgrade -1

# Generate a new migration after editing SQLAlchemy models
alembic revision --autogenerate -m "describe_change"
```
