from fastapi import APIRouter, Depends, Request
from pymongo.database import Database

from app.core.dependencies import require_staff
from app.database.connection import get_db
from app.modules.categories import service
from app.modules.categories.schemas import CategoryIn, CategoryPatch
from app.shared.responses import ok

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("")
def list_categories(request: Request, db: Database = Depends(get_db)):
    return ok(request, service.category_tree(db))


@router.post("", status_code=201)
def create_category(body: CategoryIn, request: Request, actor: dict = Depends(require_staff), db: Database = Depends(get_db)):
    return ok(request, service.public_category(service.create_category(db, actor, body)))


@router.patch("/{category_id}")
def update_category(category_id: str, body: CategoryPatch, request: Request,
                    actor: dict = Depends(require_staff), db: Database = Depends(get_db)):
    changes = body.model_dump(exclude_unset=True)
    for required in ("name", "slug"):
        if changes.get(required, "") is None:
            changes.pop(required)
    return ok(request, service.public_category(service.update_category(db, actor, category_id, changes)))


@router.delete("/{category_id}")
def archive_category(category_id: str, request: Request, actor: dict = Depends(require_staff), db: Database = Depends(get_db)):
    return ok(request, service.public_category(service.archive_category(db, actor, category_id)))
