# Billing Backend

A full-featured **FastAPI** billing backend: JWT auth, customer / product / invoice / payment management, **subscription plans & subscriptions**, PDF invoice generation, company profile management, and dashboard analytics.

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | FastAPI |
| ORM | SQLAlchemy 2.0 (async, `asyncmy`) |
| Migrations | Alembic (async) |
| Auth | JWT (`python-jose`) + bcrypt (`passlib`) |
| Validation | Pydantic v2 |
| PDF | ReportLab |
| Database | MySQL (async `asyncmy`) — SQLite fallback for quick local runs |
| Storage | Local filesystem (`src/storage/`) |

## Architecture

```
Request → Router (api/v1) → Service (services/) → Repository (repositories/) → Database
                                 ↓
                           Schemas validate I/O · Models define tables
```

- **Repositories** — pure data access (CRUD against SQLAlchemy models)
- **Services** — business logic (validation, totals, status flow, PDF)
- **Routers** — HTTP handling, auth guards, response shaping

Every resource is scoped to the authenticated user (`user_id`), so users only ever see their own data.

## Quick Start

```bash
# 1. (Recommended) create a virtual environment
python3 -m venv .venv && source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Provision the MySQL database + app user (one time; prompts for your root password)
#    Requires a running MySQL server (e.g. `brew services start mysql`).
mysql -u root -p < scripts/setup_mysql.sql

# 4. (Optional) run migrations — tables are also auto-created on startup
alembic upgrade head

# 5. Start the server
uvicorn src.main:app --reload

# 6. Open the interactive docs
open http://localhost:8000/docs
```

> **MySQL must be running** before you start the server. The default connection
> (`.env`) is `billing_user` / `billing_dev_pw` on `127.0.0.1:3306`, database `billing`
> — created by `scripts/setup_mysql.sql`. Change these for anything beyond local dev.
>
> Tables are auto-created at startup (`init_db`) for convenience. For real schema
> management, use Alembic: `alembic revision --autogenerate -m "msg"` then `alembic upgrade head`.
>
> **No MySQL?** Switch `.env` to the commented SQLite line and skip step 3.

## Configuration

Settings load from `.env` (see the included file):

| Key | Default | Description |
|---|---|---|
| `DATABASE_URL` | `mysql+asyncmy://billing_user:billing_dev_pw@127.0.0.1:3306/billing?charset=utf8mb4` | Async DB URL |
| `SECRET_KEY` | `change-me...` | **Change in production** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `10080` | JWT lifetime (7 days) |
| `CORS_ORIGINS` | `*` | Comma-separated origins, or `*` |
| `STORAGE_DIR` | `src/storage` | Logos & generated PDFs |

### Viewing the database
Connect any MySQL client to `127.0.0.1:3306`, database `billing`
(user `billing_user`): **MySQL Workbench**, DBeaver, TablePlus, or the `mysql` CLI.

### Other databases
- **SQLite** (no server): `DATABASE_URL="sqlite+aiosqlite:///./billing.db"` (`aiosqlite` is already installed).
- **PostgreSQL**: `DATABASE_URL="postgresql+asyncpg://user:pass@host/db"` and `pip install asyncpg`.

The engine auto-tunes per backend (connection pooling/health-checks for servers,
batch-mode migrations for SQLite).

## API Overview

All endpoints are under `/api/v1`. Authenticate via `POST /auth/login` (JSON) to get a
JWT, then click the Swagger **Authorize** button and paste the token (a single field —
no `Bearer ` prefix needed). Requests carry it as `Authorization: Bearer <token>`.

| Group | Base path |
|---|---|
| Auth | `/api/v1/auth` (`/register`, `/login`, `/me`) |
| Customers | `/api/v1/customers` |
| Products | `/api/v1/products` |
| Invoices | `/api/v1/invoices` (incl. `/{id}/pdf`, `/{id}/status`) |
| Payments | `/api/v1/payments` |
| Subscription Plans | `/api/v1/subscription-plans` |
| Subscriptions | `/api/v1/subscriptions` (incl. `/{id}/status`) |
| Company | `/api/v1/company` (incl. `/logo`) |
| Dashboard | `/api/v1/dashboard` (`/summary`, `/recent-invoices`, `/recent-payments`, `/monthly-revenue`) |

## Invoice Status Flow

```
draft → sent → paid
          └──→ overdue → paid
draft / sent / overdue → cancelled
```

Recording payments that cover the full balance **auto-marks the invoice as paid**;
deleting a payment re-opens a paid invoice if a balance reappears.

## Subscription Status Flow

```
trialing → active → paused → active
   (any active/paused/trialing) → cancelled / expired
```

A subscription starts in `trialing` if its plan has `trial_days > 0`, otherwise `active`.
`next_billing_date` is computed from the plan's billing interval.

## Manual Verification

1. `POST /auth/register` → copy the returned `access_token`, click **Authorize** in `/docs`.
2. `PUT /company` to create a profile, then `POST /company/logo` to upload a logo.
3. Create customers and products.
4. `POST /invoices` with line items → `GET /invoices/{id}/pdf` to download the PDF.
5. `POST /payments` against the invoice → verify it auto-marks as `paid`.
6. Create a subscription plan, then a subscription for a customer.
7. `GET /dashboard/summary` to see revenue / outstanding / overdue analytics.

## Project Layout

```
src/
  core/         config, database, security
  models/       SQLAlchemy ORM models
  schemas/      Pydantic request/response models
  repositories/ data-access layer
  services/     business logic (incl. PDF generation)
  api/v1/       routers
  utils/        pdf_generator
  middleware/   CORS
  main.py       app entry point
alembic/        migrations
```
# bill-gen
