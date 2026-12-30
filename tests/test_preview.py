from fastapi.testclient import TestClient
from app.main import app


def test_frame_preview_only(monkeypatch):
    headers = {"X-OpsLedger": "1"}
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.setenv("EMBEDDED_PREVIEW", "1")
    c = TestClient(app, headers=headers, base_url="https://preview.example")
    r = c.post("/api/session", json={})
    assert r.status_code == 200
    assert "Partitioned" in r.headers["set-cookie"]
    assert "frame-ancestors" not in r.headers["content-security-policy"]
    assert c.get("/api/state").status_code == 200
    monkeypatch.setenv("EMBEDDED_PREVIEW", "0")
    r = TestClient(app, headers=headers).post("/api/session", json={})
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
    assert "samesite=strict" in r.headers["set-cookie"].lower()
