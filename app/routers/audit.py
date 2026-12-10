from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.audit import verify_audit_chain
from app.db import get_db
from app.models import AuditEntry, User
from app.schemas import AuditVerifyOut, PaginatedAudit
from app.security import require_role

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=PaginatedAudit)
def list_audit_entries(
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    _: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
) -> PaginatedAudit:
    query = db.query(AuditEntry)
    total = query.count()
    items = query.order_by(AuditEntry.id.asc()).offset((page - 1) * size).limit(size).all()
    return PaginatedAudit(items=items, total=total, page=page, size=size)


@router.get("/verify", response_model=AuditVerifyOut)
def verify_audit(
    _: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
) -> AuditVerifyOut:
    return verify_audit_chain(db)
