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
