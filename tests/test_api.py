from fastapi.testclient import TestClient

from src.api import app

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_summarise_ok():
    resp = client.post(
        "/summarise",
        json={"text": "The provider must report incidents within 24 hours.", "max_sentences": 1},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["counts"]["obligation"] >= 1
    assert body["counts"]["deadline"] >= 1
    assert body["disclaimer"]


def test_summarise_blank_is_422():
    assert client.post("/summarise", json={"text": "   "}).status_code == 422


def test_summarise_missing_field_is_422():
    assert client.post("/summarise", json={}).status_code == 422


def test_summarise_bad_max_sentences_is_422():
    resp = client.post("/summarise", json={"text": "Hello.", "max_sentences": 0})
    assert resp.status_code == 422


def test_summarise_file_ok():
    files = {"file": ("policy.md", b"The nurse must act within 24 hours.", "text/markdown")}
    resp = client.post("/summarise/file", files=files)
    assert resp.status_code == 200
    assert resp.json()["counts"]["deadline"] >= 1


def test_summarise_file_unsupported_type():
    files = {"file": ("x.exe", b"binary", "application/octet-stream")}
    assert client.post("/summarise/file", files=files).status_code == 415


def test_summarise_markdown_endpoint():
    resp = client.post(
        "/summarise/markdown",
        json={"text": "The provider must act within 7 days.", "max_sentences": 1},
    )
    assert resp.status_code == 200
    assert "# Compliance summary" in resp.text
