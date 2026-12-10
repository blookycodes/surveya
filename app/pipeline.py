from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.audit import record_audit_event
from app.config import settings
from app.db import SessionLocal
from app.extraction import Extractor, extract_with_routing
from app.linking import find_matching_parcel, find_neighbor_polygons
from app.models import ExtractedField, LandRecord, ValidationCheck
from app.validation import combine_checks, run_all_checks


def _parse_float(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return float(value.strip())
    except ValueError:
        return None


def run_pipeline(
    db: Session,
    record_id: int,
    actor: str = "system",
    extractor: Extractor | None = None,
) -> LandRecord:
    """Execute Extract -> Link -> Validate -> Route for a captured land record."""
    record = db.query(LandRecord).filter(LandRecord.id == record_id).first()
    if record is None:
        raise ValueError(f"LandRecord {record_id} not found")

    if extractor is not None:
        extraction = extractor.extract(record.scan_path or "", record.language)
    else:
        extraction = extract_with_routing(record.scan_path or "", record.language)

    record.fields.clear()
    db.flush()
    for item in extraction.fields:
        record.fields.append(
            ExtractedField(name=item.name, value=item.value, confidence=item.confidence)
        )
    record.confidence = extraction.overall_confidence
    record.status = "extracted"
    record_audit_event(
        db,
        actor=actor,
        action="record_extracted",
        payload={"engine": extraction.engine, "confidence": record.confidence},
        record_id=record.id,
    )

    field_map = {f.name: f.value for f in extraction.fields}
    conf_map = {f.name: f.confidence for f in extraction.fields}

    parcel = find_matching_parcel(db, record.village, field_map.get("survey_no", ""))
    record.parcel_id = parcel.id if parcel else None
    record_audit_event(
        db,
        actor=actor,
        action="record_linked",
        payload={"parcel_id": record.parcel_id, "survey_no": field_map.get("survey_no", "")},
        record_id=record.id,
    )

    neighbors = find_neighbor_polygons(db, parcel) if parcel else []
    outcomes = run_all_checks(
        register_area=_parse_float(field_map.get("area")),
        parcel_area=parcel.area_acres if parcel else None,
        parcel_polygon=parcel.polygon if parcel else None,
        neighbor_polygons=neighbors,
        ownership_history=record.ownership_history or [],
        listed_owner=field_map.get("owner", ""),
        field_confidences=conf_map,
    )

    record.checks.clear()
    db.flush()
    for out in outcomes:
        record.checks.append(ValidationCheck(type=out.type, result=out.result, detail=out.detail))
    record.status = "validated"
    overall = combine_checks(outcomes)
    record_audit_event(
        db,
        actor=actor,
        action="record_validated",
        payload={"overall": overall, "checks": {o.type: o.result for o in outcomes}},
        record_id=record.id,
    )

    any_flagged = any(o.result == "flag" for o in outcomes)
    record.status = (
        "approved"
        if (record.confidence >= settings.auto_approve_confidence and not any_flagged)
        else "needs_review"
    )
    record_audit_event(
        db,
        actor=actor,
        action="record_routed",
        payload={
            "status": record.status,
            "confidence": record.confidence,
            "any_flagged": any_flagged,
        },
        record_id=record.id,
    )

    db.commit()
    db.refresh(record)
    return record


def run_pipeline_task(record_id: int, actor: str, bind: Engine | None = None) -> None:
    """Background task wrapper creating a dedicated DB session."""
    factory = (
        sessionmaker(autocommit=False, autoflush=False, bind=bind, future=True)
        if bind
        else SessionLocal
    )
    with factory() as db:
        run_pipeline(db, record_id=record_id, actor=actor)
