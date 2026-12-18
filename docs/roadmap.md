# CommerceAI Roadmap

Work ships **phase by phase**: each phase is built, tested in CI and committed to `main` as one piece,
and ends with a working demo. Track each phase in its GitHub milestone and issue.

---

## ✅ Foundation (done)

- Monorepo, CI, MongoDB replica set with transaction check, all indexes, `init_db`.
- Auth: Argon2id, 15-min JWT, rotating refresh cookie + CSRF, roles, profile, admin users, store settings, `create_admin`.
- Catalog backend: categories, products, SKU variants with inventory records, validated image upload, publish checks.

---

## ✅ Phase 1 — Storefront, Inventory & Cart (done)

**Goal:** a customer can browse, search and fill a cart; staff can manage catalog and stock from the UI.

**Backend**
- Public `GET /products` (keyword search, category/price/in-stock filters, sorting, pagination) and `GET /products/{id}`.
- Inventory: `GET /inventory`, `POST /inventory/{sku}/adjustments` with reason and operation ID, movement history, low-stock filter.
- Cart: get/add/update/remove with 20-SKU and 10-unit caps, price and stock warnings.
- `POST /checkout/quote`: server-signed, expiring quote tied to cart version.

**Frontend**
- App setup: Tailwind, shadcn/ui, TanStack Query, React Hook Form, Zod, API client with token refresh.
- Screens: `/login`, `/register`, `/account`, `/`, `/products`, `/products/[slug]`, `/cart`.
- Admin: `/admin/products` (CRUD, variants, images), `/admin/inventory` (stock, adjustments, history).

**Demo:** staff publish a product → customer finds it and adds it to the cart.

---

## Phase 2 — Checkout, Orders & Payments

**Goal:** the full non-AI order flow, atomic and idempotent.

**Backend**
- Transactional checkout: reserve stock, order snapshot, idempotency key, quote re-check (409 on change).
- Customer orders: list, detail, cancel (releases stock exactly once).
- Staff orders: confirm, fulfill, complete, cancel; stock movement invariants.
- Manual/demo payment recording (one per order).
- Reviews (verified purchase) and moderation.
- Analytics: paid revenue, order counts, best sellers, low stock.

**Frontend**
- `/checkout`, `/account/orders`, `/admin`, `/admin/orders`, `/admin/reviews`, `/admin/settings`.
- Playwright E2E: catalog → order → fulfill → pay.

**Tests:** concurrency (no overselling), duplicate requests, cancel/fulfill invariants.

**Demo:** checkout → fulfill → pay → report.

---

## Phase 3 — AI Assistants & Release

**Goal:** five OpenRouter-powered workflows with bounded tools, then release polish.

**Backend**
- OpenRouter provider, model config, tool registry, quotas and usage counting, chat history.
- Shopping assistant and catalog-grounded recommendations with live price/stock checks.
- Inventory assistant and sales insights via background jobs and artifacts.
- Product vision and content drafts with structured output; staff approval before publishing.

**Frontend**
- `/assistant`, `/admin/ai`.

**Release**
- AI evaluation (20+ synthetic questions, injection cases), regression, API docs,
  seeded demo data, README/runbook, portfolio walkthrough.

**Demo:** chat → recommendation → staff-approved AI product draft.

---

## Definition of done

- Native services start reliably; staff publish products and customers order without AI.
- Reservation, cancellation, fulfillment and payment are atomic and idempotent; tests prove no overselling.
- All five AI workflows use bounded tools and validated outputs; vision drafts need human approval.
- CI passes, demo uses synthetic data, setup instructions reproduce the system.

If time is short, defer exports, advanced ranking, delivery integration and personalization —
**never** checkout integrity or access controls.
