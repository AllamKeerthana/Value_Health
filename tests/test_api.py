from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_version_has_commit_and_model():
    body = client.get("/version").json()
    assert {"commit", "model"} <= body.keys()


def test_extract_rejects_empty_text():
    assert client.post("/extract", json={"text": " "}).status_code == 422
