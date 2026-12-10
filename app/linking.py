from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Parcel


def find_matching_parcel(db: Session, village: str, survey_no: str) -> Parcel | None:
    """Link a land record to a cadastral parcel by village and survey number."""
    if not village or not survey_no:
        return None
    v_norm = village.strip().lower()
    s_norm = survey_no.strip().lower()
    return (
        db.query(Parcel)
        .filter(
            func.lower(func.trim(Parcel.village)) == v_norm,
            func.lower(func.trim(Parcel.survey_no)) == s_norm,
        )
        .first()
    )


def find_neighbor_polygons(db: Session, parcel: Parcel) -> list[dict]:
    """Return polygons of other parcels in the same village for overlap detection."""
    neighbors = (
        db.query(Parcel)
        .filter(
            Parcel.village == parcel.village,
            Parcel.id != parcel.id,
        )
        .all()
    )
    return [nb.polygon for nb in neighbors if nb.polygon]
