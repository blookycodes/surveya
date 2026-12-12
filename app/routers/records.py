import json
from pathlib import Path
import uuid
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session, joinedload

from app.audit import record_audit_event
from app.config import settings
from app.db import get_db
from app.models import AuditEntry, LandRecord, User
from app.pipeline import run_pipeline_task
from app.schemas import AuditEntryOut, LandRecordOut, PaginatedRecords
from app.security import require_role

router = APIRouter(prefix="/records", tags=["records"])


@router.post("/upload", response_model=LandRecordOut, status_code=status.HTTP_201_CREATED)
async def upload_record(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    village: str = Form(...),
    district: str = Form(...),
    language: str = Form("eng"),
    ownership_history: str = Form("[]"),
    current_user: User = Depends(require_role("clerk")),
    db: Session = Depends(get_db),
) -> LandRecord:
    try:
        history = json.loads(ownership_history)
        if not isinstance(history, list):
            raise ValueError("ownership_history must be a JSON list")
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ownership_history must be valid JSON",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename or "scan.png").name
    dest = upload_dir / f"{uuid.uuid4().hex}_{safe_name}"
    dest.write_bytes(await file.read())

    record = LandRecord(
        village=village,
        district=district,
        language=language,
        scan_path=str(dest),
        status="captured",
        ownership_history=history,
    )
    db.add(record)
    db.flush()
    record_audit_event(
        db,
        actor=current_user.username,
        action="record_captured",
        payload={"village": village, "district": district, "scan_path": str(dest)},
        record_id=record.id,
    )
    db.commit()
    db.refresh(record)

    background_tasks.add_task(run_pipeline_task, record.id, current_user.username, db.get_bind())
    return record


@router.get("", response_model=PaginatedRecords)
def list_records(
    status_filter: str | None = Query(None, alias="status"),
    village: str | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    _: User = Depends(require_role("clerk", "officer")),
    db: Session = Depends(get_db),
) -> PaginatedRecords:
    query = db.query(LandRecord).options(
        joinedload(LandRecord.fields), joinedload(LandRecord.checks)
    )
    if status_filter:
        query = query.filter(LandRecord.status == status_filter)
    if village:
        query = query.filter(LandRecord.village == village)
    total = query.count()
    items = query.order_by(LandRecord.id.asc()).offset((page - 1) * size).limit(size).all()
    return PaginatedRecords(items=items, total=total, page=page, size=size)


@router.get("/{record_id}", response_model=LandRecordOut)
def get_record(
    record_id: int,
    _: User = Depends(require_role("clerk", "officer")),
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
    return record


@router.get("/{record_id}/audit", response_model=list[AuditEntryOut])
def get_record_audit(
    record_id: int,
    _: User = Depends(require_role("clerk", "officer")),
    db: Session = Depends(get_db),
) -> list[AuditEntry]:
    """Audit entries for one record. Full-chain verification stays admin-only."""
    if db.query(LandRecord.id).filter(LandRecord.id == record_id).first() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return (
        db.query(AuditEntry)
        .filter(AuditEntry.record_id == record_id)
        .order_by(AuditEntry.id.asc())
        .all()
    )
