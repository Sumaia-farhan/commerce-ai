from fastapi import APIRouter, Depends, Request
from pymongo.database import Database

from app.core.dependencies import require_roles
from app.database.connection import get_db
from app.modules.carts import service
from app.modules.carts.schemas import CartItemIn, CartItemPatch, QuoteIn
from app.shared.responses import ok

router = APIRouter(tags=["cart"])
require_customer = require_roles("customer")


@router.get("/cart")
def get_cart(request: Request, customer: dict = Depends(require_customer), db: Database = Depends(get_db)):
    return ok(request, service.view_cart(db, customer))


@router.post("/cart/items", status_code=201)
def add_item(body: CartItemIn, request: Request, customer: dict = Depends(require_customer), db: Database = Depends(get_db)):
    service.add_item(db, customer, body.variantId, body.quantity)
    return ok(request, service.view_cart(db, customer))


@router.patch("/cart/items/{variant_id}")
def update_item(variant_id: str, body: CartItemPatch, request: Request,
                customer: dict = Depends(require_customer), db: Database = Depends(get_db)):
    service.update_item(db, customer, variant_id, body.quantity, body.version)
    return ok(request, service.view_cart(db, customer))


@router.delete("/cart/items/{variant_id}")
def remove_item(variant_id: str, request: Request, customer: dict = Depends(require_customer), db: Database = Depends(get_db)):
    service.remove_item(db, customer, variant_id)
    return ok(request, service.view_cart(db, customer))


@router.post("/checkout/quote")
def quote(body: QuoteIn, request: Request, customer: dict = Depends(require_customer), db: Database = Depends(get_db)):
    return ok(request, service.build_quote(db, customer, body.deliveryMethod))
