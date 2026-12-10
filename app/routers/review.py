from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.audit import record_audit_event
from app.db import get_db
from app.models import LandRecord, User
from app.schemas import LandRecordOut, PaginatedReviewQueue, ReviewDecisionIn, ReviewQueueItem
from app.security import require_role

router = APIRouter(prefix="/review", tags=["review"])

DECISION_STATUS_MAP = {
    "approve": "approved",
    "resurvey": "resurvey",
    "reject": "rejected",
}


def _risk_score(record: LandRecord) -> float:
    flag_pts = sum(10.0 for c in record.checks if c.result == "flag")
    warn_pts = sum(3.0 for c in record.checks if c.result == "warn")
    conf_pts = max(0.0, (1.0 - record.confidence) * 5.0)
    return round(flag_pts + warn_pts + conf_pts, 2)


@router.get("/queue", response_model=PaginatedReviewQueue)
def get_review_queue(
    status_filter: str | None = Query("needs_review", alias="status"),
    village: str | None = None,
    flag_type: str | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    _: User = Depends(require_role("officer")),
    db: Session = Depends(get_db),
) -> PaginatedReviewQueue:
    query = db.query(LandRecord).options(
        joinedload(LandRecord.fields), joinedload(LandRecord.checks)
    )
    if status_filter and status_filter != "all":
        query = query.filter(LandRecord.status == status_filter)
    if village:
        query = query.filter(LandRecord.village == village)

    records = query.all()
    if flag_type:
        records = [
            r
            for r in records
            if any(c.type == flag_type and c.result in ("flag", "warn") for c in r.checks)
        ]

    items = [
        ReviewQueueItem(
            id=r.id,
            village=r.village,
            district=r.district,
            status=r.status,
            confidence=r.confidence,
            risk_score=_risk_score(r),
            flagged_types=[c.type for c in r.checks if c.result == "flag"],
            fields=r.fields,
            checks=r.checks,
        )
        for r in records
    ]
    items.sort(key=lambda item: item.risk_score, reverse=True)
    total = len(items)
    paged = items[(page - 1) * size : page * size]
    return PaginatedReviewQueue(items=paged, total=total, page=page, size=size)


@router.post("/{record_id}/decision", response_model=LandRecordOut)
def submit_decision(
    record_id: int,
    body: ReviewDecisionIn,
    current_user: User = Depends(require_role("officer")),
    db: Session = Depends(get_db),
) -> LandRecord:
    record = (
        db.query(LandRecord)
        .options(joinedload(LandRecord.fields), joinedload(LandRecord.checks))
        .filter(LandRecord.id == record_id)
        .first()
    )
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")

    new_status = DECISION_STATUS_MAP[body.decision]
    record.status = new_status
    record.review_comment = body.comment
    record_audit_event(
        db,
        actor=current_user.username,
        action="review_decision",
        payload={"decision": body.decision, "status": new_status, "comment": body.comment or ""},
        record_id=record.id,
    )
    db.commit()
    db.refresh(record)
    return record
