from fastapi import APIRouter, Depends, Request
from pymongo.database import Database

from app.core.dependencies import require_admin
from app.database.connection import get_db
from app.modules.settings import service
from app.modules.settings.schemas import SettingsPatch
from app.shared.responses import ok

router = APIRouter(prefix="/admin/settings", tags=["settings"])


@router.get("")
def get_settings(request: Request, _: dict = Depends(require_admin), db: Database = Depends(get_db)):
    return ok(request, service.public_settings(service.get_store_settings(db)))


@router.patch("")
def patch_settings(body: SettingsPatch, request: Request, actor: dict = Depends(require_admin), db: Database = Depends(get_db)):
    changes = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    return ok(request, service.public_settings(service.update_store_settings(db, actor, changes)))
