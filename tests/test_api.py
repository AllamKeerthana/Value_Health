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


def test_web_form_is_served():
    page = client.get("/")
    assert page.status_code == 200 and "/claims/decide" in page.text
