# CommerceAI Roadmap — 3 Phases

15 focused development days, split into three phases. Each phase ends with a working demo.
Track progress in the GitHub **Milestones** and **Issues** of this repository.

---

## Phase 1 — Foundation & Catalog (Days 1–5)

**Goal:** staff can publish products, customers can browse them.

| Day | Deliverable |
|-----|-------------|
| 1 | Monorepo, GitHub CI, Next.js, FastAPI, local MongoDB replica set; verify test transaction and indexes. |
| 2 | Customer auth, session rotation, staff/admin roles, profile and store settings; permission tests. |
| 3 | Categories, product CRUD, variant/SKU schema, media upload and publish checks. |
| 4 | Storefront catalog, search, filters, product detail, responsive layout, test fixtures. |
| 5 | Admin product/inventory screens, stock adjustment history, low-stock dashboard. |

**Demo:** publish → browse.

---

## Phase 2 — Commerce Core (Days 6–10)

**Goal:** complete non-AI order flow, atomic and idempotent.

| Day | Deliverable |
|-----|-------------|
| 6 | Cart, stock warnings, quantity caps, server-signed quote and totals tests. |
| 7 | Transactional checkout, reservations, idempotency keys, customer order list; concurrency test. |
| 8 | Staff order workflow, cancellation and fulfillment; stock movement invariants. |
| 9 | Manual/demo payment, reviews and moderation, sales and top-products analytics. |
| 10 | End-to-end non-AI commerce flow and polish. |

**Demo:** checkout → fulfill → pay → report.

---

## Phase 3 — AI Assistants & Release (Days 11–15)

**Goal:** five OpenRouter-powered workflows with bounded tools, plus release polish.

| Day | Deliverable |
|-----|-------------|
| 11 | OpenRouter provider, model config, bounded tools, chat history, usage counting. |
| 12 | Shopping assistant and catalog-grounded recommendations with live price/stock checks. |
| 13 | Inventory assistant, sales insights, background jobs and artifact status. |
| 14 | Product vision and content-draft workflow, review UI, structured-output and injection tests. |
| 15 | Regression, API docs, seeded demo, README/runbook, AI evaluation, portfolio walkthrough. |

**Demo:** chat → recommendation → staff-approved AI product draft.

---

## Definition of done

- Native services start reliably; staff publish products and customers order without AI.
- Reservation, cancellation, fulfillment and payment are atomic and idempotent; tests prove no overselling.
- All five AI workflows use bounded tools and validated outputs; vision drafts need human approval.
- CI passes, demo uses synthetic data, setup instructions reproduce the system.

If time slips, defer exports, advanced ranking, delivery integration and personalization —
**never** checkout integrity or access controls.
