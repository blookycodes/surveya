from dataclasses import dataclass
from datetime import date
from typing import Literal
from shapely.geometry import shape

from app.config import settings

CheckResultType = Literal["pass", "warn", "flag"]


@dataclass(frozen=True)
class CheckOutcome:
    type: str
    result: CheckResultType
    detail: str


def check_area(
    register_area: float | None,
    parcel_area: float | None,
    warn_pct: float = settings.area_warn_pct,
    flag_pct: float = settings.area_flag_pct,
) -> CheckOutcome:
    """Compare register area against surveyed parcel area."""
    if register_area is None or parcel_area is None or register_area <= 0 or parcel_area <= 0:
        return CheckOutcome("area", "flag", "Missing or invalid register/parcel area")
    diff_pct = abs(register_area - parcel_area) / parcel_area * 100.0
    if diff_pct > flag_pct:
        return CheckOutcome(
            "area",
            "flag",
            (
                f"Area mismatch {diff_pct:.1f}% "
                f"(register {register_area:.2f} vs parcel {parcel_area:.2f} acres)"
            ),
        )
    if diff_pct > warn_pct:
        return CheckOutcome(
            "area",
            "warn",
            (
                f"Area variance {diff_pct:.1f}% "
                f"(register {register_area:.2f} vs parcel {parcel_area:.2f} acres)"
            ),
        )
    return CheckOutcome("area", "pass", f"Area within tolerance ({diff_pct:.1f}% difference)")


def check_boundary(parcel_polygon: dict | None) -> CheckOutcome:
    """Validate GeoJSON boundary geometry using Shapely."""
    if not parcel_polygon:
        return CheckOutcome("boundary", "flag", "No linked parcel polygon available")
    try:
        geom = shape(parcel_polygon)
    except Exception as exc:
        return CheckOutcome("boundary", "flag", f"Malformed parcel polygon: {exc}")
    if geom.is_empty or not geom.is_valid or geom.area <= 0:
        return CheckOutcome("boundary", "flag", "Parcel polygon is invalid or has zero area")
    return CheckOutcome("boundary", "pass", f"Valid parcel boundary ({geom.area:.2f} acres)")


def check_ownership_chain(
    ownership_history: list[dict],
    listed_owner: str,
    double_sale_days: int = settings.double_sale_days,
) -> CheckOutcome:
    """Detect deceased listed owners, chain gaps, and rapid double sales."""
    if not ownership_history:
        return CheckOutcome("ownership_chain", "pass", "No prior transfer history recorded")

    flags: list[str] = []
    warns: list[str] = []
    owner_norm = listed_owner.strip().lower()

    for entry in ownership_history:
        if entry.get("deceased"):
            buyer_norm = str(entry.get("buyer", "")).strip().lower()
            seller_norm = str(entry.get("seller", "")).strip().lower()
            if owner_norm in (buyer_norm, seller_norm) or entry is ownership_history[-1]:
                flags.append("Deceased owner still listed; mutation pending")
                break

    ordered = sorted(ownership_history, key=lambda e: str(e.get("date", "")))
    for i in range(1, len(ordered)):
        prev, curr = ordered[i - 1], ordered[i]
        prev_buyer = str(prev.get("buyer", "")).strip().lower()
        prev_seller = str(prev.get("seller", "")).strip().lower()
        curr_seller = str(curr.get("seller", "")).strip().lower()
        curr_buyer = str(curr.get("buyer", "")).strip().lower()

        if prev_buyer != curr_seller and prev_seller != curr_seller:
            flags.append(f"Chain gap between '{prev.get('buyer')}' and '{curr.get('seller')}'")

        try:
            d1 = date.fromisoformat(str(prev.get("date", "")))
            d2 = date.fromisoformat(str(curr.get("date", "")))
            gap_days = (d2 - d1).days
            if gap_days <= double_sale_days and prev_buyer != curr_buyer:
                warns.append(f"Two sale deeds {gap_days} days apart to different buyers")
        except ValueError:
            flags.append("Invalid transfer date in ownership history")

    if flags:
        return CheckOutcome("ownership_chain", "flag", "; ".join(flags + warns))
    if warns:
        return CheckOutcome("ownership_chain", "warn", "; ".join(warns))
    return CheckOutcome("ownership_chain", "pass", "Ownership chain verified")


def check_overlap(
    parcel_polygon: dict | None,
    neighbor_polygons: list[dict],
    overlap_flag_acres: float = settings.overlap_flag_acres,
) -> CheckOutcome:
    """Compute geometric overlap area against neighbouring parcels."""
    if not parcel_polygon:
        return CheckOutcome("overlap", "warn", "Cannot compute overlap without linked parcel")
    geom = shape(parcel_polygon)
    max_overlap = 0.0
    for nb in neighbor_polygons:
        if not nb:
            continue
        inter = geom.intersection(shape(nb))
        if inter.area > max_overlap:
            max_overlap = inter.area
    if max_overlap > overlap_flag_acres:
        return CheckOutcome(
            "overlap", "flag", f"Overlaps neighbouring parcel by {max_overlap:.2f} acres"
        )
    if max_overlap > 0.0:
        return CheckOutcome("overlap", "warn", f"Minor boundary overlap of {max_overlap:.3f} acres")
    return CheckOutcome("overlap", "pass", "No parcel boundary overlap")


def check_alteration(
    field_confidences: dict[str, float],
    listed_owner: str,
    ownership_history: list[dict],
    warn_conf: float = settings.alteration_warn_conf,
    flag_conf: float = settings.alteration_flag_conf,
) -> CheckOutcome:
    """Flag low-confidence digits or owner entries inconsistent with transfer chain."""
    if ownership_history and listed_owner.strip():
        participants = {
            str(e.get(k, "")).strip().lower()
            for e in ownership_history
            for k in ("buyer", "seller")
        }
        if listed_owner.strip().lower() not in participants:
            return CheckOutcome(
                "alteration", "flag", "Listed owner inconsistent with ownership chain"
            )

    confs = [c for c in field_confidences.values() if c is not None]
    min_conf = min(confs) if confs else 0.0
    if min_conf < flag_conf:
        return CheckOutcome(
            "alteration", "flag", f"Very low field confidence ({min_conf:.2f}); manual check"
        )
    if min_conf < warn_conf:
        return CheckOutcome(
            "alteration",
            "warn",
            f"Low digit/field confidence ({min_conf:.2f}); possible alteration",
        )
    return CheckOutcome("alteration", "pass", "No alteration indicators detected")


def combine_checks(checks: list[CheckOutcome]) -> CheckResultType:
    if any(c.result == "flag" for c in checks):
        return "flag"
    if any(c.result == "warn" for c in checks):
        return "warn"
    return "pass"


def run_all_checks(
    register_area: float | None,
    parcel_area: float | None,
    parcel_polygon: dict | None,
    neighbor_polygons: list[dict],
    ownership_history: list[dict],
    listed_owner: str,
    field_confidences: dict[str, float],
) -> list[CheckOutcome]:
    return [
        check_area(register_area, parcel_area),
        check_boundary(parcel_polygon),
        check_ownership_chain(ownership_history, listed_owner),
        check_overlap(parcel_polygon, neighbor_polygons),
        check_alteration(field_confidences, listed_owner, ownership_history),
    ]
