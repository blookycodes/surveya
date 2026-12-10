from datetime import datetime, timezone
import hashlib
import json
from sqlalchemy.orm import Session

from app.models import AuditEntry
from app.schemas import AuditVerifyOut

GENESIS_HASH = "0" * 64


def compute_audit_hash(
    prev_hash: str,
    timestamp: str,
    actor: str,
    action: str,
    payload: dict | None,
) -> str:
    """Compute SHA-256 hash over canonical audit entry components."""
    payload_str = json.dumps(payload or {}, sort_keys=True, separators=(",", ":"))
    raw = f"{prev_hash}{timestamp}{actor}{action}{payload_str}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def record_audit_event(
    db: Session,
    actor: str,
    action: str,
    payload: dict | None = None,
    record_id: int | None = None,
) -> AuditEntry:
    """Append a hash-chained audit entry to the immutable audit log."""
    last = db.query(AuditEntry).order_by(AuditEntry.id.desc()).first()
    prev_hash = last.hash if last else GENESIS_HASH
    ts = datetime.now(timezone.utc).isoformat()
    payload_dict = payload or {}
    entry_hash = compute_audit_hash(prev_hash, ts, actor, action, payload_dict)
    entry = AuditEntry(
        record_id=record_id,
        actor=actor,
        action=action,
        payload=payload_dict,
        timestamp=ts,
        prev_hash=prev_hash,
        hash=entry_hash,
    )
    db.add(entry)
    db.flush()
    return entry


def verify_audit_chain(db: Session) -> AuditVerifyOut:
    """Recompute every entry's hash from genesis and return the first broken link."""
    entries = db.query(AuditEntry).order_by(AuditEntry.id.asc()).all()
    expected_prev = GENESIS_HASH
    for entry in entries:
        if entry.prev_hash != expected_prev:
            return AuditVerifyOut(
                valid=False,
                total_entries=len(entries),
                first_broken_id=entry.id,
                reason="prev_hash link broken",
            )
        recomputed = compute_audit_hash(
            entry.prev_hash,
            entry.timestamp,
            entry.actor,
            entry.action,
            entry.payload,
        )
        if entry.hash != recomputed:
            return AuditVerifyOut(
                valid=False,
                total_entries=len(entries),
                first_broken_id=entry.id,
                reason="payload or metadata hash mismatch",
            )
        expected_prev = entry.hash
    return AuditVerifyOut(valid=True, total_entries=len(entries))
