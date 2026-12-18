# CommerceAI

An intelligent e-commerce platform with conversational shopping and AI-powered business tools.

**Project status:** MVP in development · Foundation ✅ · Phase 1 ✅ · Phase 2 🔜 · Phase 3 🔜
([roadmap](docs/roadmap.md) · [system specification](docs/system-spec.md))

CommerceAI is a full-stack, single-store commerce application that combines a customer storefront with a
store administration dashboard. Customers browse and buy products through a manual (cash on delivery) or
clearly labelled demo checkout, get catalog-grounded recommendations and use a conversational shopping
assistant. Store staff manage the catalog, inventory and orders, analyze sales and generate product content
using OpenRouter.

> One store, one currency (USD by default), no tax calculation, no real card payments or payment gateway.

## Features

✅ built and tested in CI · 🔜 planned (phase in brackets)

### Customer storefront

- ✅ Account registration, sign-in, profile management and persistent sessions.
- ✅ Product catalog, nested categories, filters (category, price, in stock), keyword search, sorting and product detail pages.
- ✅ Shopping cart with stock warnings and a server-signed price quote (delivery or pickup).
- 🔜 Checkout, order history, status tracking and cancellation (Phase 2).
- 🔜 Ratings and reviews for purchased items (Phase 2).
- 🔜 Conversational shopping assistant and catalog-based recommendations (Phase 3).

### Store admin dashboard

- ✅ Product, category, image and SKU (variant) management with publish checks.
- ✅ Inventory availability, stock adjustments with reasons and history, low-stock alerts.
- ✅ Staff accounts, roles and store settings (API; settings screen in Phase 2).
- 🔜 Order review, fulfillment and manual payment recording (Phase 2).
- 🔜 Sales totals, top-selling products and inventory summaries (Phase 2).
- 🔜 AI product descriptions, image understanding and reviewable sales/inventory insights (Phase 3).

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 15 App Router, React 19, TypeScript |
| UI and forms | Tailwind CSS 4, React Hook Form, Zod. UI primitives are hand-written in shadcn style; shadcn/ui itself is not installed yet |
| Data and charts | TanStack Query 5; Recharts 🔜 (Phase 2 dashboard) |
| Backend | Python 3.12+, FastAPI, Pydantic v2, Uvicorn |
| Database | MongoDB Community Server on localhost, **run as a replica set**, PyMongo |
| Database GUI | MongoDB Compass |
| Authentication | Argon2id, 15-minute JWT access tokens, rotating 7-day refresh cookie with CSRF check |
| Storage | Local filesystem: private originals, re-encoded public WebP images |
| AI 🔜 | OpenRouter, httpx, tool calling, vision-capable LLM |
| Quality | Pytest (against a real replica set in CI), GitHub Actions; Playwright 🔜 |

## System architecture

```mermaid
flowchart LR
    C[Customer storefront] --> F[Next.js frontend]
    B[Admin dashboard] --> F
    F -->|REST + bearer JWT| A[FastAPI REST API]
    A --> S[Commerce services]
    S --> DB[(Local MongoDB replica set)]
    S --> FS[Local product media]
    A --> AI[AI orchestration]
    AI --> OR[OpenRouter]
    AI -->|Read-only, authorized tools| S
```

The backend is a modular monolith. Each module under `backend/app/modules/` has a thin `router.py`
(HTTP and permissions), `schemas.py` (Pydantic validation) and `service.py` (business rules and data
access). The backend is the only authority for prices, stock, order states and payments; the frontend
never talks to MongoDB. AI tools (Phase 3) will call the same services read-only: they cannot change
stock, prices, payment status or orders.

Every response uses one envelope: `{data, requestId, meta?}` on success and
`{error: {code, message, details?}, requestId}` on failure.

## AI agents (Phase 3)

| Agent / workflow | Responsibility |
|---|---|
| Shopping Assistant | Helps customers find and compare products using the current catalog. |
| Product Recommendation | Ranks candidate products using customer preferences, budget and catalog constraints. |
| Inventory Assistant | Explains available stock, low-stock items and inventory signals to authorized staff. |
| Sales Analysis | Summarizes verified sales metrics and product performance. No invented forecasts. |
| Content Generation | Drafts product descriptions and image-based attributes for staff review. |

Read-only tools: `search_products`, `get_product_details`, `compare_products`, `check_inventory`,
`track_order`, `get_inventory_summary` and `get_sales_summary`. User identity and permissions are injected
server-side; tool arguments and outputs are validated with Pydantic. Steps, tool calls, tokens and time
are bounded per request, and daily AI quotas apply.

### How recommendations work

1. Collect explicit preferences such as category, price range and intended use.
2. Filter eligible products in the backend: active, in budget, in stock (at most 20 candidates).
3. Give the LLM only that candidate list and ask for ranked product IDs with short reasons.
4. Reject any ID outside the candidate list; keep at most five.
5. Show current prices and availability from the database, never from generated text.

### Vision workflow

Staff pick a product image. The backend re-encodes and resizes it, strips metadata and sends it to a
vision-capable model through OpenRouter, asking for a title suggestion, description, tags, alt text,
visible attributes and uncertainties. The result is saved as a **draft** that staff review and apply
through normal product editing; nothing is published automatically. Image analysis does not establish
brand authenticity, exact materials, dimensions or safety characteristics.

No custom computer vision model, recommendation model, vector database or model training is used.

## Repository structure

```
commerce-ai/
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── (storefront)/     # /, /products, /products/[slug], /cart
│   │   │   ├── (auth)/           # /login, /register
│   │   │   ├── (admin)/admin/    # /admin/products, /admin/products/[id], /admin/inventory
│   │   │   └── account/          # /account
│   │   ├── features/             # auth, account, products, categories, cart, inventory,
│   │   │                         # checkout, orders, reviews, analytics, assistant, settings
│   │   ├── components/           # ui, shared, layouts
│   │   ├── lib/                  # API client, formatting
│   │   ├── providers/            # TanStack Query, auth session
│   │   └── types/                # API response types
│   └── .env.example
├── backend/
│   ├── app/
│   │   ├── main.py               # app, request IDs, startup transaction check
│   │   ├── core/                 # config, security, dependencies (roles), errors
│   │   ├── api/v1/router.py
│   │   ├── database/             # connection, indexes, transactions
│   │   ├── modules/              # auth, users, settings, categories, products, inventory,
│   │   │                         # carts; orders, payments, reviews, analytics 🔜
│   │   ├── integrations/media.py # image validation, re-encoding, storage
│   │   ├── shared/               # responses, audit log, ids, slugs
│   │   ├── ai/                   # providers, agents, tools, prompts, services 🔜
│   │   └── workers/              # background jobs 🔜
│   ├── scripts/                  # init_db, create_admin (seed_demo 🔜)
│   ├── tests/
│   ├── .env.example
│   └── pyproject.toml
├── docs/                         # system-spec.md, roadmap.md
├── .github/workflows/ci.yml
├── .gitignore
└── README.md
```

## Database design

Database `commerceai` on local MongoDB. All money is stored as **integer cents** (`priceMinor`,
`totalMinor`, …) with an explicit currency; totals are always recalculated on the server.

| Collection | Purpose |
|---|---|
| `users`, `sessions` | Identity, roles (customer/staff/admin), hashed rotating refresh sessions |
| `store_settings` | Singleton: name, currency, timezone, shipping fee, AI switches and limits |
| `categories` | Nested categories (cycles rejected) |
| `products` | Title, slug, description, category, tags, status (draft/active/archived), images |
| `product_variants` | Unique SKU, label, attributes, price and active flag; a simple product has one |
| `media` | Image metadata; originals private, re-encoded WebP derivatives public |
| `inventory` | Per SKU: `onHand`, `reserved`, low-stock threshold. Available = onHand − reserved |
| `inventory_movements` | Append-only stock history with unique operation IDs |
| `carts` | Customer cart items (variant + quantity) with a version for safe concurrent edits |
| `orders` 🔜 | Item snapshots (name, SKU, unit price), totals, state and timestamps |
| `payments` 🔜 | One manual/demo payment record per order (no card or bank details) |
| `reviews` 🔜 | Rating and comment, only for paid, completed purchases |
| `conversations`, `messages` 🔜 | Private shopping assistant history |
| `ai_runs`, `ai_artifacts`, `jobs`, `daily_usage` 🔜 | AI usage metadata, drafts, background jobs, quotas |
| `audit_logs`, `idempotency_keys` | Staff/admin change history and duplicate-request protection |

All indexes, including unique slugs/SKUs/emails, a weighted product text index and TTL expiry on sessions
and idempotency keys, are created by `python -m scripts.init_db`.

**Transactions.** MongoDB must run as a replica set (a single-node `rs0` is fine for development).
Multi-document writes (variant + inventory record, stock adjustment + movement, and in Phase 2 order +
reservations) run in transactions. The API refuses to start if a test transaction fails, so a standalone
server is detected immediately rather than at checkout.

## API overview

Base URL `http://localhost:8000/api/v1`. Interactive docs at `http://localhost:8000/docs`.
Permissions are enforced on the server; the user's role and status are re-read from the database on every request.

| Method | Path | Access | Purpose | Status |
|---|---|---|---|---|
| GET | `/health` | public | Liveness | ✅ |
| POST | `/auth/register`, `/auth/login` | public | Create a customer account, sign in | ✅ |
| POST | `/auth/refresh`, `/auth/logout` | cookie + CSRF | Rotate or revoke the session | ✅ |
| GET / PATCH | `/users/me` | signed in | Own profile (name, phone) | ✅ |
| GET / PATCH | `/admin/users`, `/admin/users/{id}` | admin | Roles and status; last admin protected | ✅ |
| GET / PATCH | `/admin/settings` | admin | Store settings | ✅ |
| GET | `/categories` | public | Active category tree | ✅ |
| POST / PATCH / DELETE | `/categories`, `/categories/{id}` | staff | Manage and archive categories | ✅ |
| GET | `/products`, `/products/{id or slug}` | public (staff see drafts) | Search, filter, sort, detail | ✅ |
| POST / PATCH / DELETE | `/products`, `/products/{id}` | staff | Create draft, edit, publish, archive | ✅ |
| POST / PATCH | `/products/{id}/variants[/{vid}]` | staff | SKUs and prices (no stock edits) | ✅ |
| POST / DELETE | `/products/{id}/images[/{mid}]` | staff | Validated upload, archive | ✅ |
| GET | `/media/{key}[/thumb]` | public | Re-encoded product images | ✅ |
| GET / PATCH | `/inventory`, `/inventory/{sku}` | staff | Stock list, low-stock filter, threshold | ✅ |
| POST / GET | `/inventory/{sku}/adjustments`, `/movements` | staff | Adjust stock, history | ✅ |
| GET | `/cart` | customer | Cart with live prices and warnings | ✅ |
| POST / PATCH / DELETE | `/cart/items[/{variantId}]` | customer | Add, update (with version), remove | ✅ |
| POST | `/checkout/quote` | customer | Signed 15-minute quote | ✅ |
| POST | `/orders` | customer | Place order (quote + Idempotency-Key) | 🔜 |
| GET | `/orders`, `/orders/{id}` | customer | Own order history | 🔜 |
| POST | `/orders/{id}/cancel` | customer | Cancel unpaid pending/confirmed order | 🔜 |
| GET / PATCH | `/admin/orders`, `/admin/orders/{id}/status` | staff | Order management, fulfillment | 🔜 |
| POST | `/admin/orders/{id}/payments` | staff | Record COD or demo payment | 🔜 |
| GET / POST / PATCH | `/products/{id}/reviews`, `/admin/reviews/{id}` | customer / staff | Reviews and moderation | 🔜 |
| GET | `/analytics/{sales,products,inventory}` | staff | Sales and stock metrics | 🔜 |
| GET / POST | `/conversations`, `/ai/chat`, `/ai/recommendations` | customer | Assistant and recommendations | 🔜 |
| POST | `/ai/{inventory-insights,sales-insights,product-content}` | staff | AI insight and content jobs | 🔜 |
| GET | `/ai/artifacts/{id}`, `/jobs/{id}`, `/admin/ai/usage` | owner / admin | AI results and usage | 🔜 |

Status codes: 401 not signed in, 403 not allowed, 404 missing or not yours, 409 version/stock conflict,
413 file too large, 422 invalid input, 429 quota, 503 AI provider unavailable.

## Local development

### Prerequisites

- Git, Node.js 20 LTS and npm
- Python 3.12+
- MongoDB Community Server installed natively (Compass optional)
- OpenRouter account and API key (only needed from Phase 3)

### 1. MongoDB as a replica set

Add this to your `mongod` configuration file (development only), then restart the MongoDB service:

```yaml
net:
  bindIp: 127.0.0.1
  port: 27017
replication:
  replSetName: rs0
```

Initialize it once (only on a fresh, uninitialized server; back up existing data first):

```
mongosh --eval 'rs.initiate({_id:"rs0",members:[{_id:0,host:"localhost:27017"}]})'
mongosh "mongodb://localhost:27017/?replicaSet=rs0" --eval "rs.status().ok"
```

Never expose port 27017 publicly; enable authentication for any shared or deployed database.

### 2. Environment variables

`frontend/.env.local` (copy from `frontend/.env.example`):

```
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
```

`backend/.env` (copy from `backend/.env.example`):

```
APP_ENV=development
CORS_ORIGINS=http://localhost:3000
MONGODB_URI=mongodb://localhost:27017/?replicaSet=rs0
MONGODB_DB=commerceai
UPLOAD_ROOT=./private_uploads
JWT_SECRET=                 # at least 32 characters, see below
JWT_ACCESS_MINUTES=15
REFRESH_TOKEN_DAYS=7
COOKIE_SECURE=false         # true behind HTTPS
MAX_IMAGE_BYTES=5242880
MAX_IMAGE_PIXELS=25000000

# Phase 3
OPENROUTER_API_KEY=
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
AI_DEFAULT_MODEL=openai/gpt-4.1-mini
AI_AGENT_MODEL=openai/gpt-4.1-mini
AI_VISION_MODEL=openai/gpt-4.1-mini
AI_MAX_TOKENS=2048
AI_TEMPERATURE=0.2
AI_MAX_AGENT_STEPS=5
AI_MAX_TOOL_CALLS=8
AI_TIMEOUT=60
AI_DAILY_REQUEST_LIMIT=30
```

Generate the JWT secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
The model IDs are candidates: check availability, tool calling, image input and price before use.
Never commit `.env` files or put secrets in frontend variables.

### 3. Run the backend

```
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m scripts.init_db        # verify transactions, create indexes and store settings
python -m scripts.create_admin   # first admin account (password of 12+ characters)
uvicorn app.main:app --reload
```

### 4. Run the frontend

```
cd frontend
npm install
npm run dev
```

| Service | URL |
|---|---|
| Storefront | http://localhost:3000 |
| Admin | http://localhost:3000/admin |
| REST API | http://localhost:8000/api/v1 |
| Swagger UI | http://localhost:8000/docs |
| MongoDB Compass | `mongodb://localhost:27017/?replicaSet=rs0` |

### 5. Run the tests

```
cd backend
pytest -v
```

Tests use a separate `commerceai_test` database and need the replica set running; without it, the
database tests are skipped. GitHub Actions runs the same tests against MongoDB 7 and builds the frontend
on every push to `main`.

## Security

Built:

- Argon2id password hashing; generic login errors that don't reveal which emails exist.
- 15-minute access JWT kept in memory; 7-day refresh token in an HttpOnly, SameSite=Strict cookie,
  stored only as a hash, rotated on every use and revoked on logout or account disable.
- CSRF double-submit check on refresh and logout; CORS limited to the configured origins.
- Server-side roles: customers only see their own cart and profile; staff manage catalog and stock;
  admins manage roles and settings; the last active admin cannot be demoted.
- Prices and totals are never taken from the browser; quotes are signed and expire.
- Uploads: JPEG/PNG/WebP verified by decoding, 5 MB and 25-megapixel caps, metadata stripped,
  server-generated file names, originals never served.
- Validation errors never echo submitted values; audit log for staff/admin changes.

Planned:

- Rate limits on login and AI calls (not implemented yet).
- AI opt-in, per-user daily quotas, minimal data sent to the provider (no addresses, payment details
  or passwords), untrusted product/user text treated as data, never instructions.

## Testing

Built: auth and permission paths, session rotation and replay, admin protections, catalog and publish
rules, image validation, search and filters, inventory invariants and idempotent adjustments, cart limits,
concurrent cart edits and quote signing.

Planned: duplicate and concurrent checkout (no overselling), cancellation and fulfillment invariants,
order access by other customers, false product IDs and invalid AI output, provider failures, 20+
synthetic assistant questions including prompt-injection cases, and Playwright flows from catalog to
order and fulfillment.
