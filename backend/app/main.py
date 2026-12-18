from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.database.connection import get_db
from app.database.transactions import verify_transactions

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Spec §8: refuse to start without working multi-document transactions.
    verify_transactions(get_db())
    yield


app = FastAPI(title="CommerceAI API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router, prefix="/api/v1")
