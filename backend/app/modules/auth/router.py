import secrets

from fastapi import APIRouter, Depends, Request, Response
from pymongo.database import Database

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import create_access_token, new_opaque_token
from app.database.connection import get_db
from app.modules.auth import service
from app.modules.auth.schemas import LoginIn, RegisterIn
from app.modules.users.service import create_user, public_user
from app.shared.responses import ok

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE = "refresh_token"
CSRF_COOKIE = "csrf_token"
REFRESH_PATH = "/api/v1/auth"


def _set_session_cookies(response: Response, raw_refresh: str) -> None:
    s = get_settings()
    max_age = s.refresh_token_days * 86400
    response.set_cookie(REFRESH_COOKIE, raw_refresh, max_age=max_age, httponly=True,
                        secure=s.cookie_secure, samesite="strict", path=REFRESH_PATH)
    # Double-submit CSRF: JS reads this cookie and echoes it in X-CSRF-Token.
    response.set_cookie(CSRF_COOKIE, new_opaque_token(), max_age=max_age, httponly=False,
                        secure=s.cookie_secure, samesite="strict", path="/")


def _check_csrf(request: Request) -> None:
    cookie, header = request.cookies.get(CSRF_COOKIE), request.headers.get("X-CSRF-Token")
    if not cookie or not header or not secrets.compare_digest(cookie, header):
        raise AppError(403, "csrf_failed", "CSRF check failed")


def _token_payload(user: dict) -> dict:
    return {
        "accessToken": create_access_token(str(user["_id"])),
        "tokenType": "bearer",
        "expiresIn": get_settings().jwt_access_minutes * 60,
        "user": public_user(user),
    }


@router.post("/register", status_code=201)
def register(body: RegisterIn, request: Request, db: Database = Depends(get_db)):
    user = create_user(db, body.email, body.password, body.fullName, role="customer")
    return ok(request, public_user(user))


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Database = Depends(get_db)):
    user, raw = service.login(db, body.email, body.password)
    _set_session_cookies(response, raw)
    return ok(request, _token_payload(user))


@router.post("/refresh")
def refresh(request: Request, response: Response, db: Database = Depends(get_db)):
    _check_csrf(request)
    user, raw = service.rotate_session(db, request.cookies.get(REFRESH_COOKIE))
    _set_session_cookies(response, raw)
    return ok(request, _token_payload(user))


@router.post("/logout", status_code=204)
def logout(request: Request, db: Database = Depends(get_db)):
    _check_csrf(request)
    service.end_session(db, request.cookies.get(REFRESH_COOKIE))
    response = Response(status_code=204)
    response.delete_cookie(REFRESH_COOKIE, path=REFRESH_PATH)
    response.delete_cookie(CSRF_COOKIE, path="/")
    return response
