"""The operations surface: health, status page, generated numbers file, error sink."""
import os
import tempfile

import pytest
from fastapi.testclient import TestClient

from app import main as app_main
from app import seed


@pytest.fixture(scope="module")
def client():
    tmp = tempfile.mkdtemp()
    os.environ["SQLITE_PATH"] = os.path.join(tmp, "ops.db")
    os.environ.pop("DATABASE_URL", None)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app_main._db = None
    seed.run(os.path.join(root, "data", "cmo_prices.csv"))
    yield TestClient(app_main.app)
    app_main._db = None


def test_health_answers_without_a_login(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["checks"]["db"]["ok"] is True


def test_health_echoes_the_request_id(client):
    r = client.get("/health", headers={"x-request-id": "pf-ops-1234"})
    assert r.headers["x-request-id"] == "pf-ops-1234"


def test_status_json_is_served(client):
    r = client.get("/status.json")
    assert r.status_code == 200
    assert "generated" in r.json()


def test_status_page_renders(client):
    r = client.get("/status")
    assert r.status_code == 200
    assert "Production status" in r.text


def test_error_sink_stores_a_report_and_refuses_an_empty_one(client):
    ok = client.post("/api/errors", json={"message": "unit test error", "url": "http://x/"})
    assert ok.status_code == 200
    assert ok.json()["stored"] is True
    assert client.post("/api/errors", json={}).status_code == 400
    assert client.get("/api/errors/summary").json()["count"] >= 1


def test_the_api_still_answers(client):
    assert client.get("/api/recipes").status_code == 200
