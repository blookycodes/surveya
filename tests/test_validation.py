from app.validation import (
    check_alteration,
    check_area,
    check_boundary,
    check_ownership_chain,
    check_overlap,
    combine_checks,
)


def _rect(x0: float, y0: float, w: float, h: float) -> dict:
    return {
        "type": "Polygon",
        "coordinates": [[[x0, y0], [x0 + w, y0], [x0 + w, y0 + h], [x0, y0 + h], [x0, y0]]],
    }


def test_seed_record_1_clean_all_pass():
    poly = _rect(0.0, 0.0, 2.38, 1.0)
    history = [
        {"date": "2018-04-10", "seller": "Subramanian V.", "buyer": "Murugan K.", "deceased": False}
    ]
    confs = {"owner": 0.95, "survey_no": 0.96, "area": 0.93, "encumbrance": 0.92}

    checks = [
        check_area(2.40, 2.38),
        check_boundary(poly),
        check_ownership_chain(history, "Murugan K."),
        check_overlap(poly, [_rect(10.0, 0.0, 2.35, 1.0)]),
        check_alteration(confs, "Murugan K.", history),
    ]
    assert all(c.result == "pass" for c in checks)
    assert combine_checks(checks) == "pass"


def test_seed_record_2_area_mismatch_deceased_alteration():
    poly = _rect(10.0, 0.0, 2.35, 1.0)
    history = [
        {
            "date": "2010-06-15",
            "seller": "Raghavan T.",
            "buyer": "Selvi R.",
            "deceased": True,
            "mutation_pending": True,
        }
    ]
    confs = {"owner": 0.74, "survey_no": 0.76, "area": 0.63, "encumbrance": 0.71}

    area_c = check_area(1.80, 2.35)
    owner_c = check_ownership_chain(history, "Selvi R.")
    alt_c = check_alteration(confs, "Selvi R.", history)
    overlap_c = check_overlap(poly, [_rect(0.0, 0.0, 2.38, 1.0)])

    assert area_c.result == "flag"
    assert owner_c.result == "flag"
    assert "Deceased" in owner_c.detail
    assert alt_c.result == "warn"
    assert overlap_c.result == "pass"
    assert combine_checks([area_c, owner_c, alt_c, overlap_c]) == "flag"


def test_seed_record_3_double_sale_overlap_area_warn():
    poly = _rect(20.0, 0.0, 1.05, 1.0)
    neighbor = _rect(20.65, 0.0, 1.00, 1.0)
    history = [
        {"date": "2024-01-10", "seller": "Rao P.", "buyer": "Lakshmi N.", "deceased": False},
        {"date": "2024-01-22", "seller": "Rao P.", "buyer": "Karthik S.", "deceased": False},
    ]

    area_c = check_area(0.95, 1.05)
    owner_c = check_ownership_chain(history, "Rao P.")
    overlap_c = check_overlap(poly, [neighbor])
    boundary_c = check_boundary(poly)

    assert area_c.result == "warn"
    assert owner_c.result == "warn"
    assert "12 days" in owner_c.detail
    assert overlap_c.result == "flag"
    assert "0.40" in overlap_c.detail
    assert boundary_c.result == "pass"


def test_validation_edge_cases():
    gap_history = [
        {"date": "2020-01-01", "seller": "A", "buyer": "B", "deceased": False},
        {"date": "2022-05-01", "seller": "C", "buyer": "D", "deceased": False},
    ]
    assert check_ownership_chain(gap_history, "D").result == "flag"
    assert check_boundary(None).result == "flag"
    assert check_alteration({"owner": 0.90}, "Intruder", gap_history).result == "flag"
    assert check_alteration({"area": 0.40}, "D", gap_history).result == "flag"
