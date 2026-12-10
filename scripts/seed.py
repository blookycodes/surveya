import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.orm import Session

from app.audit import record_audit_event
from app.config import settings
from app.db import SessionLocal, init_db
from app.models import LandRecord, Parcel, User
from app.pipeline import run_pipeline
from app.security import hash_password


def _rect(x0: float, y0: float, width: float, height: float) -> dict:
    return {
        "type": "Polygon",
        "coordinates": [
            [[x0, y0], [x0 + width, y0], [x0 + width, y0 + height], [x0, y0 + height], [x0, y0]]
        ],
    }


def seed_database(db: Session) -> list[LandRecord]:
    """Populate synthetic users, parcels, and the three pilot land records."""
    if db.query(User).count() == 0:
        users = [
            User(
                username="clerk1",
                hashed_password=hash_password("clerk123"),
                role="clerk",
                full_name="Anand K.",
            ),
            User(
                username="officer1",
                hashed_password=hash_password("officer123"),
                role="officer",
                full_name="Meera S.",
            ),
            User(
                username="citizen1",
                hashed_password=hash_password("citizen123"),
                role="citizen",
                full_name="Citizen User",
            ),
            User(
                username="admin1",
                hashed_password=hash_password("admin123"),
                role="admin",
                full_name="System Admin",
            ),
        ]
        db.add_all(users)
        db.flush()

    if db.query(Parcel).count() == 0:
        parcels = [
            Parcel(
                village="Thiruporur",
                survey_no="112/3A",
                area_acres=2.38,
                polygon=_rect(0.0, 0.0, 2.38, 1.0),
            ),
            Parcel(
                village="Madurantakam",
                survey_no="87/1",
                area_acres=2.35,
                polygon=_rect(10.0, 0.0, 2.35, 1.0),
            ),
            Parcel(
                village="Guduvancheri",
                survey_no="204/2B",
                area_acres=1.05,
                polygon=_rect(20.0, 0.0, 1.05, 1.0),
            ),
            Parcel(
                village="Guduvancheri",
                survey_no="204/2C",
                area_acres=1.00,
                polygon=_rect(20.65, 0.0, 1.00, 1.0),
            ),
        ]
        db.add_all(parcels)
        db.flush()

    if db.query(LandRecord).count() > 0:
        db.commit()
        return db.query(LandRecord).order_by(LandRecord.id).all()

    seed_specs = [
        LandRecord(
            village="Thiruporur",
            district="Chengalpattu",
            language="tam",
            scan_path="seed://clean_112_3A.png",
            status="captured",
            ownership_history=[
                {
                    "date": "2018-04-10",
                    "seller": "Subramanian V.",
                    "buyer": "Murugan K.",
                    "deceased": False,
                }
            ],
        ),
        LandRecord(
            village="Madurantakam",
            district="Chengalpattu",
            language="tam",
            scan_path="seed://mismatch_87_1.png",
            status="captured",
            ownership_history=[
                {
                    "date": "2010-06-15",
                    "seller": "Raghavan T.",
                    "buyer": "Selvi R.",
                    "deceased": True,
                    "mutation_pending": True,
                }
            ],
        ),
        LandRecord(
            village="Guduvancheri",
            district="Chengalpattu",
            language="tel",
            scan_path="seed://double_sale_204_2B.png",
            status="captured",
            ownership_history=[
                {
                    "date": "2024-01-10",
                    "seller": "Rao P.",
                    "buyer": "Lakshmi N.",
                    "deceased": False,
                },
                {
                    "date": "2024-01-22",
                    "seller": "Rao P.",
                    "buyer": "Karthik S.",
                    "deceased": False,
                },
            ],
        ),
    ]

    records: list[LandRecord] = []
    for rec in seed_specs:
        db.add(rec)
        db.flush()
        record_audit_event(
            db,
            actor="seed",
            action="record_captured",
            payload={"village": rec.village, "scan_path": rec.scan_path},
            record_id=rec.id,
        )
        run_pipeline(db, rec.id, actor="seed")
        records.append(rec)

    db.commit()
    return records


def main() -> None:
    if settings.env == "production" and not settings.allow_seed:
        raise SystemExit("Refusing to run seed script when ENV=production unless ALLOW_SEED=true")
    init_db()
    with SessionLocal() as db:
        records = seed_database(db)
        print(f"Seeded {len(records)} synthetic land records.")


if __name__ == "__main__":
    main()
