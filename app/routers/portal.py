from collections import defaultdict
import time
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import and_
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.db import get_db
from app.models import ExtractedField, LandRecord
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

    query = db.query(LandRecord)
    for field_name, term in (("survey_no", survey_no), ("owner", owner)):
        if term and term.strip():
            query = query.filter(
                LandRecord.fields.any(
                    and_(
                        ExtractedField.name == field_name,
                        ExtractedField.value.icontains(term.strip(), autoescape=True),
                    )
                )
            )

    total = query.count()
    records = (
        query.options(selectinload(LandRecord.fields))
        .order_by(LandRecord.id.asc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )

    paged: list[PortalSearchItem] = []
    for rec in records:
        fmap = {f.name: f.value for f in rec.fields}
        paged.append(
            PortalSearchItem(
                survey_no=fmap.get("survey_no", ""),
                village=rec.village,
                district=rec.district,
                status=rec.status,
                owner=fmap.get("owner", ""),
                area=fmap.get("area", ""),
                mutation_timeline=rec.ownership_history or [],
            )
        )

    return PaginatedPortalSearch(items=paged, total=total, page=page, size=size)
