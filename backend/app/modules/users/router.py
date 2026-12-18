from fastapi import APIRouter, Depends, Query, Request
from pymongo.database import Database

from app.core.dependencies import get_current_user, require_admin
from app.database.connection import get_db
from app.modules.users import service
from app.modules.users.schemas import AdminUserPatch, ProfilePatch
from app.shared.responses import ok

router = APIRouter(tags=["users"])


@router.get("/users/me")
def get_me(request: Request, user: dict = Depends(get_current_user)):
    return ok(request, service.public_user(user))


@router.patch("/users/me")
def patch_me(body: ProfilePatch, request: Request, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    changes = body.model_dump(exclude_unset=True)
    if changes.get("fullName", "") is None:  # name may not be cleared; phone may
        changes.pop("fullName")
    return ok(request, service.public_user(service.update_profile(db, user, changes)))


@router.get("/admin/users")
def list_users(
    request: Request,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    _: dict = Depends(require_admin),
    db: Database = Depends(get_db),
):
    users, total = service.list_users(db, page, limit)
    return ok(request, users, {"page": page, "limit": limit, "total": total})


@router.patch("/admin/users/{user_id}")
def patch_user(user_id: str, body: AdminUserPatch, request: Request, actor: dict = Depends(require_admin), db: Database = Depends(get_db)):
    changes = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    return ok(request, service.public_user(service.admin_update_user(db, actor, user_id, changes)))
