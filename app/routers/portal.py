from collections import defaultdict
import time
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.db import get_db
from app.models import LandRecord
from app.schemas import PaginatedPortalSearch, PortalSearchItem

router = APIRouter(prefix="/portal", tags=["portal"])

_rate_buckets: dict[str, list[float]] = defaultdict(list)


def _enforce_rate_limit(request: Request) -> None:
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window_start = now - 60.0
    recent = [t for t in _rate_buckets[ip] if t > window_start]
    if len(recent) >= settings.portal_rate_limit_per_min:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded; please retry shortly",
        )
    recent.append(now)
    _rate_buckets[ip] = recent


@router.get("/search", response_model=PaginatedPortalSearch)
def portal_search(
    request: Request,
    survey_no: str | None = None,
    owner: str | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedPortalSearch:
    """Public search returning strictly status, owner, area, and mutation timeline."""
    _enforce_rate_limit(request)

    records = (
        db.query(LandRecord)
        .options(joinedload(LandRecord.fields))
        .order_by(LandRecord.id.asc())
        .all()
    )
    matched: list[PortalSearchItem] = []

    for rec in records:
        fmap = {f.name: f.value for f in rec.fields}
        rec_survey = fmap.get("survey_no", "")
        rec_owner = fmap.get("owner", "")
        rec_area = fmap.get("area", "")

        if survey_no and survey_no.strip().lower() not in rec_survey.lower():
            continue
        if owner and owner.strip().lower() not in rec_owner.lower():
            continue

        matched.append(
            PortalSearchItem(
                survey_no=rec_survey,
                village=rec.village,
                district=rec.district,
                status=rec.status,
                owner=rec_owner,
                area=rec_area,
                mutation_timeline=rec.ownership_history or [],
            )
        )

    total = len(matched)
    paged = matched[(page - 1) * size : page * size]
    return PaginatedPortalSearch(items=paged, total=total, page=page, size=size)
