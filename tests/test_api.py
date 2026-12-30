"""API tests: the contract the page uses, the headers, the section filter and the write budget.

Each run gets its own SQLite file and its own seed, and the app's cached connection is reset
before and after, so this module cannot leave state behind for the other test modules.
"""
import os
import tempfile

import pytest
from fastapi.testclient import TestClient

from app import main as app_main
from app import seed


@pytest.fixture(scope='module')
def client():
    tmp = tempfile.mkdtemp()
    os.environ['SQLITE_PATH'] = os.path.join(tmp, 'test.db')
    os.environ.pop('DATABASE_URL', None)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app_main._db = None
    seed.run(os.path.join(root, 'data', 'cmo_prices.csv'))
    c = TestClient(app_main.app)
    yield c
    # the write budget is process-wide, so clear it rather than leave the next module throttled
    app_main._WRITE_LIMITER.hits.clear()
    app_main._db = None


def test_health_answers_with_headers(client):
    r = client.get('/api/health')
    assert r.status_code == 200
    assert r.headers.get('x-request-id')
    assert r.headers.get('x-content-type-options') == 'nosniff'
    assert r.headers.get('x-frame-options') == 'DENY'
    assert r.headers.get('referrer-policy') == 'no-referrer'


def test_request_id_is_echoed_back(client):
    r = client.get('/api/health', headers={'x-request-id': 'pf-1'})
    assert r.headers['x-request-id'] == 'pf-1'


def test_section_returns_only_that_part(client):
    r = client.get('/api/analyze', params={'section': 'months'})
    assert r.status_code == 200
    assert set(r.json()) == {'months'}


def test_unknown_section_is_a_400(client):
    r = client.get('/api/analyze', params={'section': 'nope'})
    assert r.status_code == 400
    assert 'unknown section' in r.json()['detail']


def test_scenario_validation_rejects_a_zero_volume(client):
    r = client.post('/api/scenarios', json={'name': 'x', 'recipe_id': 'can', 'month': '2024M12', 'volume': 0,
                                            'margin': 20, 'fixed_cost': 0, 'wage': 0, 'tariff': 0, 'packaging': 0})
    assert r.status_code in (400, 422)


def test_write_budget_answers_429(client):
    body = {'name': 'n', 'recipe_id': 'can', 'month': '2024M12', 'volume': 1, 'margin': 20,
            'fixed_cost': 0, 'wage': 0, 'tariff': 0, 'packaging': 0}
    codes = [client.post('/api/scenarios', json=body).status_code for _ in range(21)]
    assert codes[-1] == 429


def test_a_schema_failure_does_not_take_the_app_with_it(client, monkeypatch):
    """A startup hook that raises used to answer 500 on every route, /health included.

    The failure is remembered and reported instead, and the page that explains an outage keeps
    working while the database is down.
    """
    from app import main as app_main

    def broken(_db):
        raise RuntimeError("database did not answer: connection refused")

    monkeypatch.setattr(app_main, "init_db", broken)
    app_main._SCHEMA.update(ok=False, error=None, at=None)
    import pytest as _pytest
    with _pytest.raises(RuntimeError):
        app_main.ensure_schema()
    state = app_main.schema_state()
    assert state["ok"] is False
    assert "connection refused" in state["error"]
    r = client.get("/api/schema")
    assert r.status_code == 200
    assert r.json()["ok"] is False


def test_health_names_the_step_that_failed(client, monkeypatch):
    """A reader must learn which step failed, not only that something did."""
    from app import main as app_main

    def broken(_db):
        raise RuntimeError("unable to open database file")

    monkeypatch.setattr(app_main, "init_db", broken)
    app_main._SCHEMA.update(ok=False, error=None, at=None)
    r = client.get("/health")
    assert r.status_code == 503
    body = r.json()
    check = body["checks"]["db"]
    assert check["ok"] is False
    assert "schema step failed" in check["error"]
    assert "unable to open database file" in check["error"]
def test_api_metrics_reports_latency_percentiles(client):
    client.get('/api/health')
    r = client.get('/api/metrics')
    assert r.status_code == 200
    body = r.json()
    assert body['requests'] >= 1
    assert isinstance(body['errors5xx'], int)
    assert body['latencyMs']['p50'] is not None
    assert body['latencyMs']['p95'] >= body['latencyMs']['p50']
    assert 'per process' in body['note']


def test_the_audit_log_is_not_public(client, monkeypatch):
    """503 with no key configured, 401 with a wrong one, 200 with the right one."""
    monkeypatch.delenv("AUDIT_KEY", raising=False)
    assert client.get("/api/audit").status_code == 503
    monkeypatch.setenv("AUDIT_KEY", "k-123")
    assert client.get("/api/audit").status_code == 401
    assert client.get("/api/audit", headers={"x-audit-key": "wrong"}).status_code == 401
    r = client.get("/api/audit", headers={"x-audit-key": "k-123"})
    assert r.status_code == 200
    assert "rows" in r.json()


def test_the_price_table_is_read_once_for_many_page_loads(client, monkeypatch):
    """The fixed price dataset is the transfer bill: a page load must not re-read all of it.

    /api/analyze asks for the month list, a month's prices and a recipe history on every load,
    and the history query used to read every row in the table. With the cache warm those calls
    cost one read of the price table in total, not one per request.
    """
    app_main._PRICES["rows"] = None
    app_main._PRICES["at"] = 0.0
    reads = {"n": 0}
    real_db = app_main.db

    class Counting:
        def __init__(self, con):
            self._con = con

        def query(self, sql, params=()):
            if "FROM prices" in sql:
                reads["n"] += 1
            return self._con.query(sql, params)

    monkeypatch.setattr(app_main, "db", lambda: Counting(real_db()))

    first = client.get("/api/analyze?recipe=can&month=2024M12")
    assert first.status_code == 200
    after_first = reads["n"]
    assert after_first >= 1, "the first request must fill the cache"
    for _ in range(5):
        assert client.get("/api/analyze?recipe=can&month=2024M12").status_code == 200
    assert reads["n"] == after_first, f"the price table was read {reads['n'] - after_first} more times"
