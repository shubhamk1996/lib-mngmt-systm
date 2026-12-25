from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_staff
from app.core.database import get_db
from app.schemas.library import Stats
from app.services.reporting import ReportingService

router = APIRouter(tags=["reports"], dependencies=[Depends(require_staff)])


@router.get("/stats", response_model=Stats)
def stats(db: Session = Depends(get_db)):
    return ReportingService(db).stats()


@router.get("/analytics")
def analytics(
    range: Literal["1d", "7d", "1m", "3m", "6m", "1y"] = "6m", db: Session = Depends(get_db)
) -> dict:
    return ReportingService(db).analytics(range)
