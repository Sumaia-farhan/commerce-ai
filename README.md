# CommerceAI

Single-store e-commerce platform with a customer storefront, a staff admin dashboard and
OpenRouter-powered shopping and business assistants.

- **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS
- **Backend:** FastAPI, Pydantic v2, PyMongo (modular monolith)
- **Database:** MongoDB (local replica set for transactions)
- **AI:** OpenRouter (tool calling, structured output, vision)

## Docs

- [System specification](docs/system-spec.md)
- [Roadmap — 3 phases](docs/roadmap.md)

## Layout

```
backend/    FastAPI app (app/core, app/api, app/database, app/modules, app/ai, app/workers)
frontend/   Next.js app (src/app, src/features, src/components)
docs/       Spec and roadmap
.github/    CI (installs dependencies and runs tests on GitHub, not locally)
```

## Status

Phase 1, Day 1: scaffold, `/api/v1/health`, CI. See the roadmap for what comes next.
