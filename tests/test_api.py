from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_rejects_unsupported_file():
    response = client.post("/documents", files={"file": ("a.exe", b"hello")})
    assert response.status_code == 415


def test_refuses_without_evidence(monkeypatch):
    monkeypatch.setattr(main.store, "search", lambda question, limit: [])
    response = client.post("/query", json={"question": "What is this?"})
    assert response.json()["sources"] == []