from fastapi import APIRouter

api_router = APIRouter()


@api_router.get("/health")
def health() -> dict:
    return {"data": {"status": "ok"}}
