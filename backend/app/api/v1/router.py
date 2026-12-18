from fastapi import APIRouter, Request

from app.modules.auth.router import router as auth_router
from app.modules.settings.router import router as settings_router
from app.modules.users.router import router as users_router
from app.shared.responses import ok

api_router = APIRouter()


@api_router.get("/health", tags=["health"])
def health(request: Request):
    return ok(request, {"status": "ok"})


api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(settings_router)
