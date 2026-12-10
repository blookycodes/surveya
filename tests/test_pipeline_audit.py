from sqlalchemy import text
from sqlalchemy.exc import DatabaseError
from sqlalchemy.orm import sessionmaker
import pytest

from app.audit import verify_audit_chain
from app.db import build_engine, init_db
from app.extraction import (
    ExtractedFieldData,
    MockExtractor,
    VisionLLMExtractor,
    extract_with_routing,
)
from scripts.seed import seed_database


def _make_session(tmp_path):
    db_file = tmp_path / "pipeline_audit.db"
    engine = build_engine(f"sqlite:///{db_file}")
    init_db(engine)
    return engine, sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def test_extraction_routing_with_mock_extractor():
    low_fields = [
        ExtractedFieldData(name="owner", value="Test", confidence=0.90),
        ExtractedFieldData(name="survey_no", value="12/1", confidence=0.62),
        ExtractedFieldData(name="area", value="1.00", confidence=0.88),
        ExtractedFieldData(name="encumbrance", value="None", confidence=0.85),
    ]
    high_fields = [
        ExtractedFieldData(name="owner", value="Test", confidence=0.95),
        ExtractedFieldData(name="survey_no", value="12/1", confidence=0.94),
        ExtractedFieldData(name="area", value="1.00", confidence=0.93),
        ExtractedFieldData(name="encumbrance", value="None", confidence=0.92),
    ]

    primary_low = MockExtractor(preset_fields=low_fields, engine_name="mock-tess")
    primary_high = MockExtractor(preset_fields=high_fields, engine_name="mock-tess")
    fallback = MockExtractor(preset_fields=high_fields, engine_name="mock-vision")

    res_fallback = extract_with_routing(
        "dummy.png", primary=primary_low, fallback=fallback, threshold=0.70
    )
    assert res_fallback.engine == "mock-vision"
    assert res_fallback.overall_confidence >= 0.90

    res_primary = extract_with_routing(
        "dummy.png", primary=primary_high, fallback=fallback, threshold=0.70
    )
    assert res_primary.engine == "mock-tess"


def test_vision_extractor_never_guesses_when_unconfigured(tmp_path):
    img = tmp_path / "scan.png"
    img.write_bytes(b"fake")
    res = VisionLLMExtractor().extract(str(img))
    assert res.overall_confidence <= 0.20
    assert all(f.value == "" for f in res.fields)


def test_seed_pipeline_routing_and_audit_tamper_detection(tmp_path):
    engine, factory = _make_session(tmp_path)
    with factory() as db:
        records = seed_database(db)
        assert len(records) == 3
        assert records[0].status == "approved"
        assert records[1].status == "needs_review"
        assert records[2].status == "needs_review"

        verify_ok = verify_audit_chain(db)
        assert verify_ok.valid is True
        assert verify_ok.total_entries >= 15

        with pytest.raises(DatabaseError):
            db.execute(text("UPDATE audit_entries SET actor = 'tamper' WHERE id = 2"))
            db.commit()
        db.rollback()

        with pytest.raises(DatabaseError):
            db.execute(text("DELETE FROM audit_entries WHERE id = 2"))
            db.commit()
        db.rollback()

    with engine.begin() as conn:
        conn.execute(text("DROP TRIGGER IF EXISTS prevent_audit_update"))
        conn.execute(text("UPDATE audit_entries SET actor = 'tamper' WHERE id = 2"))

    with factory() as db:
        verify_broken = verify_audit_chain(db)
        assert verify_broken.valid is False
        assert verify_broken.first_broken_id == 2
