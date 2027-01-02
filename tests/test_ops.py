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


def test_status_page_renders_the_nine_sections(client):
    r = client.get("/status")
    assert r.status_code == 200
    # the page draws its nine sections from /api/status; the shell names all nine in the script
    assert r.text.count("box.appendChild(section(") == 9
    assert "Nine sections, one per production item" in r.text
    assert "/api/status" in r.text


def test_api_status_carries_what_each_section_needs(client):
    r = client.get("/api/status")
    assert r.status_code == 200
    body = r.json()
    assert body["live"]["status"] == "ok"
    assert body["live"]["checks"]["db"]["ok"] is True
    assert body["ci"]["tests"]["total"] > 0
    assert body["ci"]["coverage"]["lines"] > 0
    assert body["axes"]["real_data"]["status"] == "verified"
    assert body["axes"]["demo_video"]["url"]


def test_error_sink_stores_a_report_and_refuses_an_empty_one(client):
    ok = client.post("/api/errors", json={"message": "unit test error", "url": "http://x/"})
    assert ok.status_code == 200
    assert ok.json()["stored"] is True
    assert client.post("/api/errors", json={}).status_code == 400
    assert client.get("/api/errors/summary").json()["count"] >= 1


def test_the_api_still_answers(client):
    assert client.get("/api/recipes").status_code == 200

def test_the_badge_counts_pending_sections(client):
    """A green badge above a Pending row is the lie the standard exists to prevent."""
    html = client.get("/status").text
    assert "refreshBadge" in html, "the page no longer recomputes the badge from its rows"
    assert "items pending" in html, "the badge has no wording for a page with pending rows"
