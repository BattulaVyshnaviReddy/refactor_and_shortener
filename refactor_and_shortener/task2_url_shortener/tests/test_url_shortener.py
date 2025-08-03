import time
from task2_url_shortener.app.main import app, store, store_lock
import pytest

@pytest.fixture(autouse=True)
def clear_store():
    with store_lock:
        store.clear()

def test_health():
    resp = app.test_client().get('/')
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}

def test_shorten_and_redirect_and_stats():
    client = app.test_client()
    data = {"url": "https://www.example.com/"}
    r = client.post('/api/shorten', json=data)
    assert r.status_code == 201
    payload = r.get_json()
    code = payload['short_code']
    short = payload['short_url']

    r₂ = client.get(f'/{code}', follow_redirects=False)
    assert r₂.status_code == 302
    assert r₂.headers['Location'] == "https://www.example.com/"

    s = client.get(f'/api/stats/{code}')
    j = s.get_json()
    assert j['clicks'] == 1
    assert j['url'] == "https://www.example.com/"

def test_invalid_url_and_missing_body():
    client = app.test_client()
    r = client.post('/api/shorten', json={})
    assert r.status_code == 400
    r₂ = client.post('/api/shorten', json={"url": "not_a_url"})
    assert r₂.status_code == 400

def test_404s():
    client = app.test_client()
    assert client.get('/nosuch').status_code == 404
    assert client.get('/api/stats/nosuch').status_code == 404

def test_concurrent_requests():
    client = app.test_client()
    data = {"url": "https://a.test/"}
    codes = set()
    for _ in range(5):
        r = client.post('/api/shorten', json=data)
        payload = r.get_json()
        codes.add(payload['short_code'])
    assert len(codes) == 5
    # all stats should be 0 initially
    for code in codes:
        r = client.get(f'/api/stats/{code}')
        assert r.status_code == 200
        assert r.get_json()['clicks'] == 0
