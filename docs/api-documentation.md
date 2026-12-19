# API Documentation

Interactive OpenAPI / Swagger documentation is served automatically at:
- Swagger UI: `GET /docs`
- ReDoc: `GET /redoc`
- OpenAPI JSON: `GET /openapi.json`

## Error Format

All errors return a consistent JSON envelope:
```json
{
  "error": {
    "code": "ALIAS_TAKEN",
    "message": "The alias 'launch-2026' is already in use. Please choose another one.",
    "request_id": "d41d8cd98f00b204e9800998ecf8427e"
  },
  "detail": "The alias 'launch-2026' is already in use. Please choose another one."
}
```

## Authentication Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/auth/register` | No | Register a new user and return JWT + profile (`201`). |
| `POST` | `/api/v1/auth/login` | No | Authenticate with email & password and return JWT (`200`). |
| `POST` | `/api/v1/auth/logout` | Bearer | Stateless logout acknowledgment (`200`). |
| `GET` | `/api/v1/auth/me` | Bearer | Retrieve current user profile (`200`). |
| `PUT` | `/api/v1/auth/me` | Bearer | Update username and/or email (`200`). |
| `POST` | `/api/v1/auth/change-password` | Bearer | Change password after verifying current password (`200`). |

## URL Management Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/urls/public` | No | Create an unowned short link (used on the landing page, tighter rate limit) (`201`). |
| `POST` | `/api/v1/urls` | Bearer | Create a short link owned by the current user (`201`). |
| `GET` | `/api/v1/urls` | Bearer | Paginated list with `?search=`, `?status=all\|active\|expired\|inactive`, `?sort_by=`, `?page=`, `?page_size=`. |
| `GET` | `/api/v1/urls/{id}` | Bearer | Get one owned URL (`200` / `404`). |
| `PUT` | `/api/v1/urls/{id}` | Bearer | Update destination URL, custom alias, title, expiration, or active flag; invalidates Redis (`200`). |
| `DELETE` | `/api/v1/urls/{id}` | Bearer | Delete owned URL and invalidate Redis (`204`). |

## Redirection Endpoint

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/{short_code}` | No | HTTP `302` (or `301`) redirect to original URL with `X-Cache: HIT\|MISS`. Returns `404` if missing, `410 Gone` if expired or paused. |

## Analytics Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/analytics/overview` | Bearer | KPIs, timeline (`?granularity=day\|week\|month&days=30`), top URLs, recent URLs, device/browser/referrer/country breakdowns. |
| `GET` | `/api/v1/analytics/{url_id}` | Bearer | Detailed metrics & last 25 click events for one owned URL. |
| `GET` | `/api/v1/analytics/{url_id}/timeline` | Bearer | Time-series click points (`?granularity=day\|week\|month&days=30`). |

## System Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | No | Liveness probe (`200`). |
| `GET` | `/ready` | No | Readiness probe verifying PostgreSQL (`503` if down) and Redis (`degraded` if unavailable). |

## Rate Limit Headers

Every rate-limited endpoint returns:
- `X-RateLimit-Limit` — Maximum requests allowed per 60-second window.
- `X-RateLimit-Remaining` — Remaining quota in the current window.
- `X-RateLimit-Reset` — Unix epoch timestamp when the window resets.
- `Retry-After` — Seconds to wait (included on `429 Too Many Requests`).
