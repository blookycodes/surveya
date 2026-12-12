from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
import pytest

import app.main as main_module
from app.config import Settings, normalize_database_url, settings
from app.db import build_engine, get_db, init_db
from app.main import app
from app.routers.portal import _rate_buckets
from scripts.seed import seed_database


@pytest.fixture()
def client(tmp_path, monkeypatch):
    _rate_buckets.clear()
    monkeypatch.setattr(main_module, "init_db", lambda: None)
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "uploads"))
    db_path = tmp_path / "api_test.db"
    engine = build_engine(f"sqlite:///{db_path}")
    init_db(engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)

    with TestingSession() as db:
        seed_database(db)

    def _override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def _login(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post("/auth/token", data={"username": username, "password": password})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_role_enforcement_and_records_upload(client: TestClient, tmp_path):
    clerk_hdr = _login(client, "clerk1", "clerk123")
    officer_hdr = _login(client, "officer1", "officer123")
    citizen_hdr = _login(client, "citizen1", "citizen123")
    admin_hdr = _login(client, "admin1", "admin123")

    assert client.get("/review/queue", headers=clerk_hdr).status_code == 403
    assert client.get("/audit", headers=officer_hdr).status_code == 403
    assert client.get("/records", headers=citizen_hdr).status_code == 403
    assert client.get("/audit/verify", headers=admin_hdr).json()["valid"] is True

    upload_resp = client.post(
        "/records/upload",
        headers=clerk_hdr,
        data={"village": "Thiruporur", "district": "Chengalpattu", "language": "tam"},
        files={"file": ("clean_112_3A.png", b"synthetic-scan-bytes", "image/png")},
    )
    assert upload_resp.status_code == 201
    rec_id = upload_resp.json()["id"]

    rec_detail = client.get(f"/records/{rec_id}", headers=officer_hdr)
    assert rec_detail.status_code == 200
    assert rec_detail.json()["status"] == "approved"
    assert len(rec_detail.json()["checks"]) == 5


def test_review_queue_and_decisions(client: TestClient):
    officer_hdr = _login(client, "officer1", "officer123")
    queue = client.get("/review/queue", headers=officer_hdr)
    assert queue.status_code == 200
    items = queue.json()["items"]
    assert len(items) == 2
    assert items[0]["risk_score"] >= items[1]["risk_score"]

    target_id = items[0]["id"]
    bad_reject = client.post(
        f"/review/{target_id}/decision",
        headers=officer_hdr,
        json={"decision": "reject", "comment": ""},
    )
    assert bad_reject.status_code == 422

    ok_reject = client.post(
        f"/review/{target_id}/decision",
        headers=officer_hdr,
        json={"decision": "reject", "comment": "Area discrepancy requires field resurvey"},
    )
    assert ok_reject.status_code == 200
    assert ok_reject.json()["status"] == "rejected"


def test_portal_public_and_never_leaks_flags_or_confidence(client: TestClient):
    resp = client.get("/portal/search", params={"survey_no": "87/1"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    item = body["items"][0]
    assert set(item.keys()) == {
        "survey_no",
        "village",
        "district",
        "status",
        "owner",
        "area",
        "mutation_timeline",
    }
    raw_text = resp.text.lower()
    assert "confidence" not in raw_text
    assert "checks" not in raw_text
    assert "flagged" not in raw_text


def test_health_and_production_settings(client: TestClient):
    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    assert health_resp.json() == {"status": "ok"}

    assert normalize_database_url("postgres://u:p@host/db") == "postgresql+psycopg://u:p@host/db"
    assert normalize_database_url("postgresql://u:p@host/db") == "postgresql+psycopg://u:p@host/db"

    with pytest.raises(ValueError):
        Settings(env="production", jwt_secret="change-me-in-production-use-32-plus-random-chars")

    with pytest.raises(ValueError):
        Settings(env="production", jwt_secret="a-strong-random-secret-key", cors_origins="*")

    prod = Settings(
        env="production",
        jwt_secret="a-strong-random-secret-key",
        cors_origins="https://portal.example.org",
    )
    assert prod.env == "production"


def test_portal_search_filters_and_paginates_in_sql(client: TestClient):
    everything = client.get("/portal/search", params={"size": 1}).json()
    assert everything["total"] >= 3
    assert len(everything["items"]) == 1

    page2 = client.get("/portal/search", params={"size": 1, "page": 2}).json()
    assert page2["items"][0] != everything["items"][0]

    assert client.get("/portal/search", params={"survey_no": "no-such-survey"}).json()["total"] == 0
    # LIKE wildcards in user input are treated literally, not as patterns.
    assert client.get("/portal/search", params={"survey_no": "%"}).json()["total"] == 0
    assert client.get("/portal/search", params={"owner": "_"}).json()["total"] == 0


def test_record_audit_trail_roles_and_content(client: TestClient):
    clerk_hdr = _login(client, "clerk1", "clerk123")
    officer_hdr = _login(client, "officer1", "officer123")
    citizen_hdr = _login(client, "citizen1", "citizen123")

    rec_id = client.get("/records", headers=officer_hdr).json()["items"][0]["id"]

    assert client.get(f"/records/{rec_id}/audit").status_code == 401
    assert client.get(f"/records/{rec_id}/audit", headers=citizen_hdr).status_code == 403
    assert client.get("/records/999999/audit", headers=clerk_hdr).status_code == 404

    entries = client.get(f"/records/{rec_id}/audit", headers=clerk_hdr).json()
    assert entries, "seeded records should have audit entries"
    assert all(e["record_id"] == rec_id for e in entries)
    assert [e["id"] for e in entries] == sorted(e["id"] for e in entries)


def test_unhandled_errors_do_not_leak_exception_names(client: TestClient, monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("secret internals")

    monkeypatch.setattr("app.routers.portal._enforce_rate_limit", boom)
    quiet = TestClient(app, raise_server_exceptions=False)
    resp = quiet.get("/portal/search")
    assert resp.status_code == 500
    assert resp.json() == {"detail": "Internal server error"}
