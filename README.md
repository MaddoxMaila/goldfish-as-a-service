# Bot as a Service — Platform

A fund management platform that exposes an algorithmic futures trading bot as a managed investment service. Investors deposit USDT, the bot trades on their behalf, and the platform tracks NAV, PnL, and portfolio performance in real time.

---

## Table of Contents

- [Architecture](#architecture)
- [Services](#services)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [Database Migrations](#database-migrations)
- [API Reference](#api-reference)
- [WebSocket Feeds](#websocket-feeds)
- [Bot Integration](#bot-integration)
- [NAV Engine](#nav-engine)
- [Admin Operations](#admin-operations)
- [Frontend](#frontend)
- [Ports](#ports)

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│  Browser (Vue 3 SPA)                                            │
│  • Dashboard — live NAV, open positions, trades, bot logs       │
│  • WebSocket /ws/nav  — real-time NAV + position updates        │
│  • WebSocket /ws/logs — real-time bot log stream                │
└────────────────────┬───────────────────────────────────────────┘
                     │ HTTP + WS  (port 5174 → Vite proxy → 8001)
┌────────────────────▼───────────────────────────────────────────┐
│  FastAPI  (port 8001)                                           │
│  • REST API — auth, portfolio, NAV, trades, deposits,           │
│    withdrawals, admin, public stats                             │
│  • WebSocket manager — Redis pub/sub bridge                     │
│  • Webhook receiver — trade-opened, trade-closed,               │
│    positions-sync, log lines  (HMAC-signed)                     │
└──────┬─────────────────────┬──────────────────────────────────┘
       │                     │
┌──────▼──────┐    ┌─────────▼──────────────────────────────────┐
│  PostgreSQL  │    │  Redis  (port 6380)                        │
│  (port 5433) │    │  • Celery broker / backend                 │
│              │    │  • nav:updates        pub/sub channel      │
│  users       │    │  • positions:updates  pub/sub channel      │
│  platform_   │    │  • bot:logs           pub/sub channel      │
│    trades    │    │  • JWT token blacklist                     │
│  nav_records │    └────────────────────────────────────────────┘
│  holdings    │
│  deposits    │    ┌────────────────────────────────────────────┐
│  withdrawal_ │    │  Celery Worker                             │
│    requests  │    │  • recalculate_nav_after_trade             │
│  open_       │    │    → new NAV record → Redis publish        │
│    positions │    └────────────────────────────────────────────┘
└─────────────┘              ▲
                             │  HMAC-signed HTTP webhooks
┌────────────────────────────┴───────────────────────────────────┐
│  Futures Trading Bot  (i/bot)                                   │
│  POST /webhook/trade-opened    — new position opened            │
│  POST /webhook/trade-closed    — position closed + PnL data     │
│  POST /webhook/positions-sync  — full state sync every tick     │
│  POST /webhook/log             — real-time log streaming        │
└────────────────────────────────────────────────────────────────┘
```

---

## Services

| Service    | Description                                | Host port |
|------------|--------------------------------------------|-----------|
| `postgres`  | PostgreSQL 16 — primary database          | 5433      |
| `redis`     | Redis 7 — Celery broker + pub/sub         | 6380      |
| `api`       | FastAPI — REST API + WebSocket server     | 8001      |
| `worker`    | Celery worker — async NAV recalculation   | —         |
| `frontend`  | Vite + Vue 3 SPA                          | 5174      |

---

## Tech Stack

**Backend**
- Python 3.12, FastAPI, Uvicorn
- SQLAlchemy Core (async, raw `text()` queries — no ORM)
- Alembic (migrations)
- Celery + Redis (background NAV recalculation tasks)
- Pydantic v2 (request/response schemas + settings)
- JWT (access 15m + refresh 7d tokens, HS256)
- HMAC-SHA256 (webhook signature + replay-attack protection)
- slowapi (per-IP rate limiting)

**Frontend**
- Vue 3 (Composition API, `<script setup>`)
- TypeScript
- Vite (HMR with filesystem polling for Docker on Windows)
- Apple Design System — SF Pro fonts, glass nav, binary black sections

**Infrastructure**
- Docker Compose (5 services)
- PostgreSQL 16-alpine
- Redis 7-alpine

---

## Project Structure

```
platform/
├── api/
│   ├── domain/                  # Pure data classes — no DB, no framework
│   │   ├── user.py
│   │   ├── fund.py              # NAVRecord, NAVEventType
│   │   ├── trade.py             # PlatformTrade
│   │   ├── position.py          # OpenPosition
│   │   ├── holding.py           # Holding, HoldingLedgerEntry
│   │   ├── deposit.py
│   │   └── withdrawal.py
│   ├── repositories/            # Abstract interfaces + SQL implementations
│   │   └── sql_repos.py         # SQLUserRepository, SQLTradeRepository, etc.
│   ├── services/
│   │   ├── nav_service.py       # NAV engine (genesis, trade, deposit, withdrawal)
│   │   ├── trade_ingestion_service.py  # Webhook payload → PlatformTrade
│   │   └── auth_service.py
│   ├── routers/
│   │   ├── auth.py              # /auth/register, /login, /refresh, /logout
│   │   ├── nav.py               # /nav/current, /nav/history
│   │   ├── trades.py            # /trades
│   │   ├── portfolio.py         # /portfolio
│   │   ├── deposits.py          # /deposits
│   │   ├── withdrawals.py       # /withdrawals
│   │   ├── public.py            # /public/stats, /public/open-trades, /public/prices
│   │   ├── admin.py             # /admin/summary, confirm/reject, backfill-nav
│   │   ├── webhook.py           # /webhook/trade-opened, trade-closed, positions-sync, log
│   │   └── ws.py                # /ws/nav, /ws/logs
│   ├── infrastructure/
│   │   ├── database.py          # AsyncSession factory
│   │   ├── redis_client.py      # Pub/sub publish helpers
│   │   ├── websocket_manager.py # ConnectionManager + Redis subscribers
│   │   └── security.py          # JWT encode/decode, HMAC verify
│   ├── tasks/
│   │   ├── celery_app.py
│   │   └── nav_tasks.py         # recalculate_nav_after_trade
│   ├── schemas/
│   │   ├── auth.py
│   │   └── webhook.py           # TradeOpenedPayload, TradeClosedPayload, PositionSyncPayload
│   ├── dependencies.py          # FastAPI Depends injectors
│   ├── config.py                # Pydantic settings (reads .env)
│   └── main.py                  # App factory + lifespan (seeds genesis NAV)
├── alembic/
│   └── versions/
│       ├── 0001_initial_schema.py
│       └── 0002_open_positions.py
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Dashboard.vue    # Main dashboard
│   │   │   ├── Login.vue
│   │   │   └── Register.vue
│   │   ├── components/
│   │   │   ├── StatCard.vue
│   │   │   ├── TradeTable.vue   # Filterable trade history table
│   │   │   └── LogPanel.vue     # Live bot log stream
│   │   ├── composables/
│   │   │   ├── useNAVSocket.ts  # WS /ws/nav
│   │   │   └── useLogSocket.ts  # WS /ws/logs
│   │   ├── api/client.ts        # Axios + auto token refresh
│   │   └── types/index.ts
│   └── vite.config.ts           # Proxy + HMR polling config
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env
```

---

## Getting Started

### Prerequisites

- Docker Desktop (Windows/Mac/Linux)
- The trading bot at `../bot` (optional — platform works standalone)

### 1. Create `.env`

```bash
cp .env.example .env
# or create manually:
```

```env
DATABASE_URL=postgresql+asyncpg://platform:platform@localhost:5432/platform
JWT_SECRET=<generate with: python -c "import uuid; print(uuid.uuid4())">
WEBHOOK_SECRET=<generate with: python -c "import uuid; print(uuid.uuid4())">
ENVIRONMENT=development
CORS_ORIGINS=http://localhost:5174
```

> **Note:** Inside Docker, the API uses the internal `DATABASE_URL` and `REDIS_URL` set in `docker-compose.yml`. The `.env` is only used by the API container for `JWT_SECRET` and `WEBHOOK_SECRET`.

### 2. Start all services

```bash
docker compose up --build
```

### 3. Run migrations

```bash
docker compose exec api alembic upgrade head
```

### 4. Open the dashboard

```
http://localhost:5174
```

Register an account. The genesis NAV is seeded automatically on first startup. Stats populate as the bot sends trades via webhooks.

### 5. First-time backfill (if you have existing trades)

If `platform_trades` has rows but `nav_records` is empty:

```bash
curl -X POST http://localhost:8001/api/v1/admin/backfill-nav \
  -H "Authorization: Bearer <admin_access_token>"
```

---

## Environment Variables

| Variable               | Required | Default                         | Description                              |
|------------------------|----------|---------------------------------|------------------------------------------|
| `DATABASE_URL`         | Yes      | —                               | asyncpg PostgreSQL connection string     |
| `JWT_SECRET`           | Yes      | —                               | Token signing key (keep secret)          |
| `WEBHOOK_SECRET`       | Yes      | —                               | HMAC key shared with the bot             |
| `REDIS_URL`            | No       | `redis://redis:6379/0`          | Redis connection (auto-set in Docker)    |
| `ENVIRONMENT`          | No       | `development`                   | `production` disables `/docs`            |
| `CORS_ORIGINS`         | No       | `http://localhost:5173`         | Comma-separated allowed origins          |
| `PERFORMANCE_FEE_PCT`  | No       | `0.20`                          | 20% performance fee on profits           |
| `GENESIS_NAV_PER_UNIT` | No       | `1.00`                          | Starting NAV per unit                    |
| `ADMIN_EMAIL`          | No       | —                               | Auto-create admin account on startup     |
| `ADMIN_PASSWORD`       | No       | —                               | Auto-create admin account on startup     |

---

## Database Migrations

```bash
# Apply all pending migrations
docker compose exec api alembic upgrade head

# Create a new migration after changing schema
docker compose exec api alembic revision --autogenerate -m "add_foo_column"

# Rollback one step
docker compose exec api alembic downgrade -1

# Show current state
docker compose exec api alembic current
```

### Tables

| Table                 | Purpose                                                    |
|-----------------------|------------------------------------------------------------|
| `users`               | Accounts — email, hashed password, role, status           |
| `platform_trades`     | All closed trades received from the bot via webhook        |
| `nav_records`         | NAV history — one row per trade close, deposit, withdrawal |
| `holdings`            | Current unit balance per investor                          |
| `holding_ledger`      | Full audit trail of unit mints and burns                   |
| `deposits`            | Deposit requests — pending → confirmed or rejected         |
| `withdrawal_requests` | Withdrawal requests — pending → approved or rejected       |
| `open_positions`      | Live bot positions — replaced in full on every bot tick    |

---

## API Reference

All protected endpoints require `Authorization: Bearer <access_token>`.

The interactive docs are available at `http://localhost:8001/docs` (development only).

### Auth — `/api/v1/auth`

| Method | Path        | Auth | Description                       |
|--------|-------------|------|-----------------------------------|
| POST   | `/register` | —    | Create a user account             |
| POST   | `/login`    | —    | Returns access + refresh tokens   |
| POST   | `/refresh`  | —    | Rotates the token pair            |
| POST   | `/logout`   | User | Revokes the refresh token         |

### Public — `/api/v1/public` (no auth required)

| Method | Path              | Description                                              |
|--------|-------------------|----------------------------------------------------------|
| GET    | `/stats`          | Fund stats: NAV, win rate, PnL (all-time + today)       |
| GET    | `/open-trades`    | All currently open bot positions                         |
| GET    | `/prices?symbols=`| Binance FAPI price proxy — `BTCUSDT,ETHUSDT,...`        |

### Portfolio — `/api/v1/portfolio`

| Method | Path | Auth | Description                                        |
|--------|------|------|----------------------------------------------------|
| GET    | `/`  | User | Units held, current value, total invested, net PnL |

### NAV — `/api/v1/nav`

| Method | Path        | Auth | Description                       |
|--------|-------------|------|-----------------------------------|
| GET    | `/current`  | User | Latest NAV record                 |
| GET    | `/history`  | User | NAV history (`?days=90`)          |

### Trades — `/api/v1/trades`

| Method | Path | Auth | Description                              |
|--------|------|------|------------------------------------------|
| GET    | `/`  | User | Closed trade history (`?limit=100`)      |

### Deposits — `/api/v1/deposits`

| Method | Path | Auth | Description             |
|--------|------|------|-------------------------|
| POST   | `/`  | User | Create deposit request  |
| GET    | `/`  | User | List my deposits        |

### Withdrawals — `/api/v1/withdrawals`

| Method | Path | Auth | Description                 |
|--------|------|------|-----------------------------|
| POST   | `/`  | User | Create withdrawal request   |
| GET    | `/`  | User | List my withdrawals         |

### Admin — `/api/v1/admin`

| Method | Path                           | Auth  | Description                           |
|--------|--------------------------------|-------|---------------------------------------|
| GET    | `/summary`                     | Admin | Pool, NAV, user count, pending items  |
| GET    | `/deposits?status=pending`     | Admin | List deposits by status               |
| POST   | `/deposits/{id}/confirm`       | Admin | Confirm deposit — mints user units    |
| POST   | `/deposits/{id}/reject`        | Admin | Reject deposit                        |
| GET    | `/withdrawals?status=pending`  | Admin | List withdrawals by status            |
| POST   | `/withdrawals/{id}/approve`    | Admin | Approve withdrawal                    |
| POST   | `/withdrawals/{id}/reject`     | Admin | Reject withdrawal                     |
| POST   | `/backfill-nav`                | Admin | Replay all historical trades into NAV |

### Webhooks — `/api/v1/webhook`

Every request must include `X-Webhook-Secret: <HMAC-SHA256(body, WEBHOOK_SECRET)>`.

| Method | Path               | Description                                                    |
|--------|--------------------|----------------------------------------------------------------|
| POST   | `/trade-opened`    | Bot opened a position — inserted into `open_positions`        |
| POST   | `/trade-closed`    | Bot closed a position — stored in `platform_trades`, triggers NAV recalc via Celery |
| POST   | `/positions-sync`  | Full position list — replaces `open_positions` table entirely  |
| POST   | `/log`             | Bot log line — broadcast to all `/ws/logs` clients            |

---

## WebSocket Feeds

### `ws://localhost:8001/ws/nav`

Emits two message types:

```json
// Fired after Celery finishes NAV recalculation (trade closed)
{ "type": "nav_update", "data": { "nav_per_unit": "1.04200000", "total_pool_usdt": "12500.00", "total_units": "12019.23", "timestamp": "2026-04-08T..." } }

// Fired immediately when a position opens, closes, or positions-sync is received
{ "type": "positions_update" }
```

### `ws://localhost:8001/ws/logs`

```json
{ "type": "log_line", "data": { "level": "INFO", "logger": "bot.futures", "message": "[WIF/USDT:USDT] BUY conf=0.84 → 9x leverage", "ts": "2026-04-08T..." } }
```

---

## Bot Integration

The platform is designed to work with the `i/bot` Binance futures trading bot.

### Bot configuration (`i/bot/config/binance_futures.env`)

```env
PLATFORM_WEBHOOK_URL=http://localhost:8001/api/v1/webhook/trade-closed
PLATFORM_WEBHOOK_SECRET=<must exactly match platform .env WEBHOOK_SECRET>
PLATFORM_WEBHOOK_ENABLED=true
```

### Webhook signature

Every bot request is signed:
```
X-Webhook-Secret: HMAC-SHA256(request_body, WEBHOOK_SECRET)
```

The platform verifies the signature and rejects requests older than 5 minutes (replay attack protection).

### Idempotency key

`bot_trade_id = SHA256(symbol + opened_at)`

Computed identically by the bot when opening and closing a trade. Duplicate `trade-closed` webhooks are safely ignored via `ON CONFLICT DO NOTHING` in the trade ingestion service.

### Full event flow

```
Bot tick fires
│
├── For each new BUY/SELL signal:
│   └── POST /webhook/trade-opened
│       → open_positions INSERT
│       → Redis PUBLISH positions:updates
│           → Dashboard open positions refresh
│
├── For each position closed:
│   └── POST /webhook/trade-closed
│       → platform_trades INSERT
│       → open_positions DELETE (by bot_trade_id)
│       → Redis PUBLISH positions:updates
│       → Celery: recalculate_nav_after_trade
│           → nav_records INSERT
│           → Redis PUBLISH nav:updates
│               → Dashboard NAV card updates live
│
└── POST /webhook/positions-sync  (every tick)
    → open_positions table fully replaced
    → Redis PUBLISH positions:updates
        → Dashboard open positions refresh
```

---

## NAV Engine

### How NAV is calculated

```
Trade closes:
  new_pool = current_pool + trade.pnl_cash_net
  new_nav  = new_pool / total_units         # units unchanged by trades

Deposit confirmed:
  units_issued = deposit_usdt / current_nav
  new_pool     = current_pool + deposit_usdt
  new_units    = current_units + units_issued
  new_nav      = unchanged                  # deposits don't move NAV

Withdrawal approved:
  new_pool  = current_pool  - withdrawal_usdt
  new_units = current_units - units_burned
  new_nav   = unchanged
```

### Genesis

On every API startup, `NAVService.create_genesis()` runs (idempotent). If no NAV records exist, it inserts a seed record with `nav_per_unit = 1.00`, `pool = 0`, `units = 0`.

### Backfill existing trades

```bash
# Must be authenticated as admin
curl -X POST http://localhost:8001/api/v1/admin/backfill-nav \
  -H "Authorization: Bearer <token>"
# Returns: {"processed": 73, "skipped": 0, "total": 73}
```

---

## Admin Operations

### Deposit lifecycle

1. Investor calls `POST /deposits` with `usdt_amount`
2. Investor sends USDT to the fund's wallet address
3. Admin verifies on-chain and calls `POST /admin/deposits/{id}/confirm` with `tx_reference`
4. Platform mints `deposit_usdt / current_nav` units, updates `holdings` and `holding_ledger`
5. NAV is recalculated (pool grows, NAV per unit stays the same)

### Withdrawal lifecycle

1. Investor calls `POST /withdrawals` with `units_requested`
2. Admin reviews and calls `POST /admin/withdrawals/{id}/approve`
3. Admin sends USDT to investor's wallet
4. NAV recalculated (pool shrinks, units burn, NAV per unit stays the same)

---

## Frontend

The dashboard is a three-panel layout:

**Left panel** — sticky, independently scrollable
- Live NAV with WebSocket connection indicator
- All-time: Total PnL, Win Rate, Trade count, Avg/Trade
- Today: PnL, Trades, Best Trade, Worst Trade
- Unrealized PnL card — sum of all open position PnL from Binance prices
- My Portfolio — visible only when the user has invested units

**Centre panel** — two scrollable cards
- **Open Positions** — filterable by side (Long/Short) and symbol. Mark price and PnL computed from Binance FAPI every 5s directly in the browser.
- **Recent Trades** — filterable by side, win/loss result, and symbol.

**Right panel**
- Live bot log stream via WebSocket `/ws/logs`

### Update cadence

| What                      | How often                                              |
|---------------------------|--------------------------------------------------------|
| Open position mark prices | Every 5s (browser → Binance FAPI directly)            |
| Fund stats (all-time/today) | Every 5s                                            |
| Positions list            | Immediately on WebSocket `positions_update`            |
| NAV card                  | Immediately on WebSocket `nav_update` (post-Celery)   |
| Full dashboard refresh    | Every 30s heartbeat                                    |
| Bot log panel             | Real-time WebSocket stream                             |

---

## Ports

All services use non-default ports to avoid conflicts with any locally running services.

| Service    | Container port | Host port | Notes                                     |
|------------|---------------|-----------|-------------------------------------------|
| PostgreSQL | 5432          | **5433**  | Non-default host port                     |
| Redis      | 6379          | **6380**  | Non-default host port                     |
| API        | 8001          | **8001**  | Also the port the bot webhooks target     |
| Frontend   | 5174          | **5174**  | Vite proxies `/api` + `/ws` to `api:8001` |

Vite uses `usePolling: true, interval: 300ms` for HMR because Windows Docker bind mounts do not emit native filesystem events.
