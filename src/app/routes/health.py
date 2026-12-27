from fastapi import APIRouter, HTTPException
from app.service.health import is_database_available

router = APIRouter()


@router.get(
    "/health",
    operation_id="check_health",
    responses={503: {"description": "Database unavailable", "model": dict[str, str]}},
)
def check_health() -> dict[str, str]:
    if not is_database_available():
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ok"}
