from fastapi import APIRouter, Depends, Query, Request
from pymongo.database import Database

from app.core.dependencies import require_staff
from app.database.connection import get_db
from app.modules.inventory import service
from app.modules.inventory.schemas import AdjustmentIn, InventoryPatch
from app.shared.responses import ok

router = APIRouter(prefix="/inventory", tags=["inventory"], dependencies=[Depends(require_staff)])


@router.get("")
def list_inventory(request: Request, q: str | None = Query(None, max_length=100), lowStock: bool = False,
                   page: int = Query(1, ge=1), limit: int = Query(50, ge=1, le=100), db: Database = Depends(get_db)):
    rows, total = service.list_inventory(db, q.strip() if q else None, lowStock, page, limit)
    return ok(request, rows, {"page": page, "limit": limit, "total": total})


@router.post("/{sku}/adjustments", status_code=201)
def adjust(sku: str, body: AdjustmentIn, request: Request, actor: dict = Depends(require_staff),
           db: Database = Depends(get_db)):
    return ok(request, service.adjust_stock(db, actor, sku, body.delta, body.reason, body.operationId))


@router.patch("/{sku}")
def patch_inventory(sku: str, body: InventoryPatch, request: Request, actor: dict = Depends(require_staff),
                    db: Database = Depends(get_db)):
    return ok(request, service.set_threshold(db, actor, sku, body.lowStockThreshold))


@router.get("/{sku}/movements")
def movements(sku: str, request: Request, page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100),
              db: Database = Depends(get_db)):
    rows, total = service.list_movements(db, sku, page, limit)
    return ok(request, rows, {"page": page, "limit": limit, "total": total})
