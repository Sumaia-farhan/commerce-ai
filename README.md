# CommerceAI

Single-store e-commerce platform with a customer storefront, a staff admin dashboard and
OpenRouter-powered shopping and business assistants.

- **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS
- **Backend:** FastAPI, Pydantic v2, PyMongo (modular monolith)
- **Database:** MongoDB (local replica set for transactions)
- **AI:** OpenRouter (tool calling, structured output, vision)

## Docs

- [System specification](docs/system-spec.md)
- [Roadmap — phases](docs/roadmap.md)

## Layout

```
backend/    FastAPI app (app/core, app/api, app/database, app/modules, app/ai, app/workers)
frontend/   Next.js app (src/app, src/features, src/components)
docs/       Spec and roadmap
.github/    CI (installs dependencies and runs tests on GitHub, not locally)
```

## Database setup

MongoDB must run as a replica set (transactions are required). Configure `mongod` with
`replication.replSetName: rs0`, restart it, then once in `mongosh`:

```
rs.initiate({_id:"rs0",members:[{_id:0,host:"localhost:27017"}]})
```

Then, from `backend/` (with `.env` copied from `.env.example`):

```
python -m scripts.init_db
```

This verifies a real transaction, creates all indexes and the store settings. The API also
refuses to start if transactions don't work.

Create the first admin (prompts for a password of 12+ characters):

```
python -m scripts.create_admin
```

## Running the frontend

From `frontend/` (copy `.env.example` to `.env.local`):

```
npm install
npm run dev
```

Open http://localhost:3000. Log in with the admin from `create_admin` to reach `/admin`.

## Status

- Foundation done: CI, transactions, indexes, auth, roles, settings, catalog backend.
- Phase 1 done: public catalog search and product pages, inventory adjustments with history,
  cart with signed quote, and screens for login, register, account, home, catalog, product,
  cart, admin products and admin inventory.
- Next: Phase 2 (checkout, orders and payments).
