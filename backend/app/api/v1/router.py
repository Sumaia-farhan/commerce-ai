from fastapi import APIRouter, Request

from app.modules.auth.router import router as auth_router
from app.modules.carts.router import router as carts_router
from app.modules.categories.router import router as categories_router
from app.modules.inventory.router import router as inventory_router
from app.modules.products.router import media_router, router as products_router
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
api_router.include_router(categories_router)
api_router.include_router(products_router)
api_router.include_router(media_router)
api_router.include_router(inventory_router)
api_router.include_router(carts_router)
