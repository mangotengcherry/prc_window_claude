"""API contract: 엔드포인트가 기대한 키를 반환하고 재현 가능한지 확인."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_catalog():
    r = client.get("/api/catalog")
    assert r.status_code == 200
    body = r.json()
    assert "cd_a" in body["l1_features"]
    assert "l3_x" in body["l3_items"]
    assert "current_specs" in body


def test_analyze_single_contract_and_reproducible():
    payload = {"l1_feature": "cd_a", "l3_item": "l3_x"}
    r1 = client.post("/api/analyze/single", json=payload)
    assert r1.status_code == 200
    body = r1.json()
    for key in ("bins", "tradeoff", "recommended", "baseline_ppm"):
        assert key in body
    # 동일 요청 → 동일 응답 (재현성)
    r2 = client.post("/api/analyze/single", json=payload)
    assert r2.json() == body
