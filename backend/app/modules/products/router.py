from typing import Literal

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pymongo.database import Database

from app.core.config import get_settings
from app.core.dependencies import get_optional_user, is_staff, require_staff
from app.core.errors import AppError
from app.database.connection import get_db
from app.integrations import media
from app.modules.products import catalog, service
from app.modules.products.schemas import ProductIn, ProductPatch, VariantIn, VariantPatch
from app.shared.responses import ok

router = APIRouter(prefix="/products", tags=["products"])
media_router = APIRouter(prefix="/media", tags=["media"])


def _drop_nulls(changes: dict, *fields: str) -> dict:
    for f in fields:
        if f in changes and changes[f] is None:
            changes.pop(f)
    return changes


@router.get("")
def list_products(
    request: Request,
    q: str | None = Query(None, max_length=100),
    category: str | None = Query(None, max_length=80),
    minPrice: int | None = Query(None, ge=0),
    maxPrice: int | None = Query(None, ge=0),
    inStock: bool | None = None,
    featured: bool | None = None,
    sort: Literal["relevance", "newest", "price_asc", "price_desc"] | None = None,
    status: Literal["active", "draft", "archived", "all"] | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=50),
    viewer: dict | None = Depends(get_optional_user),
    db: Database = Depends(get_db),
):
    statuses = ["active"]
    if status and is_staff(viewer):  # only staff can see drafts and archived products
        statuses = ["active", "draft", "archived"] if status == "all" else [status]
    items, total = catalog.list_products(
        db, q=q.strip() if q else None, category=category, min_price=minPrice, max_price=maxPrice,
        in_stock=inStock, featured=featured, sort=sort, page=page, limit=limit, statuses=statuses,
    )
    return ok(request, items, {"page": page, "limit": limit, "total": total})


@router.get("/{id_or_slug}")
def get_product(id_or_slug: str, request: Request, viewer: dict | None = Depends(get_optional_user),
                db: Database = Depends(get_db)):
    return ok(request, catalog.product_detail(db, id_or_slug, is_staff(viewer)))


@router.post("", status_code=201)
def create_product(body: ProductIn, request: Request, actor: dict = Depends(require_staff), db: Database = Depends(get_db)):
    return ok(request, service.public_product(service.create_product(db, actor, body)))


@router.patch("/{product_id}")
def update_product(product_id: str, body: ProductPatch, request: Request,
                   actor: dict = Depends(require_staff), db: Database = Depends(get_db)):
    changes = _drop_nulls(body.model_dump(exclude_unset=True), *ProductPatch.model_fields)
    return ok(request, service.public_product(service.update_product(db, actor, product_id, changes)))


@router.delete("/{product_id}")
def archive_product(product_id: str, request: Request, actor: dict = Depends(require_staff), db: Database = Depends(get_db)):
    return ok(request, service.public_product(service.archive_product(db, actor, product_id)))


@router.post("/{product_id}/variants", status_code=201)
def create_variant(product_id: str, body: VariantIn, request: Request,
                   actor: dict = Depends(require_staff), db: Database = Depends(get_db)):
    variant, inventory = service.create_variant(db, actor, product_id, body)
    return ok(request, service.public_variant(variant, inventory))


@router.patch("/{product_id}/variants/{variant_id}")
def update_variant(product_id: str, variant_id: str, body: VariantPatch, request: Request,
                   actor: dict = Depends(require_staff), db: Database = Depends(get_db)):
    changes = _drop_nulls(body.model_dump(exclude_unset=True), "label", "attributes", "priceMinor", "active")
    variant = service.update_variant(db, actor, product_id, variant_id, changes)
    return ok(request, service.public_variant(variant, service.get_inventory(db, variant["_id"])))


@router.post("/{product_id}/images", status_code=201)
async def upload_image(
    product_id: str,
    request: Request,
    file: UploadFile = File(...),
    altText: str | None = Form(None, max_length=200),
    actor: dict = Depends(require_staff),
    db: Database = Depends(get_db),
):
    limit = get_settings().max_image_bytes
    data = await file.read(limit + 1)  # never buffer more than the cap + 1 byte
    if len(data) > limit:
        raise AppError(413, "file_too_large", f"Image must be at most {limit} bytes")
    doc = await run_in_threadpool(service.add_image, db, actor, product_id, data, altText)
    return ok(request, service.public_media(doc))


@router.delete("/{product_id}/images/{media_id}")
def archive_image(product_id: str, media_id: str, request: Request,
                  actor: dict = Depends(require_staff), db: Database = Depends(get_db)):
    return ok(request, service.public_media(service.archive_image(db, actor, product_id, media_id)))


def _serve(key: str, thumb: bool, db: Database) -> FileResponse:
    path = media.public_path(key, thumb)
    if not path or not db.media.find_one({"objectKey": key, "status": "ready"}, {"_id": 1}) or not path.is_file():
        raise AppError(404, "not_found", "Image not found")
    return FileResponse(path, media_type="image/webp",
                        headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff"})


@media_router.get("/{key}")
def get_image(key: str, db: Database = Depends(get_db)):
    return _serve(key, False, db)


@media_router.get("/{key}/thumb")
def get_thumb(key: str, db: Database = Depends(get_db)):
    return _serve(key, True, db)
