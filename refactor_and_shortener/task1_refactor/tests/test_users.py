import pytest
from fastapi.testclient import TestClient
from task1_refactor.app.main import app
from task1_refactor.app.db import Base, engine, get_db
from task1_refactor.app import models, security
from sqlalchemy.orm import Session

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

client = TestClient(app)

def test_health():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_create_and_get_user():
    data = {"username": "alice", "password": "securepass", "email": "alice@example.com", "full_name": "Alice"}
    r = client.post("/users", json=data)
    assert r.status_code == 201
    uid = r.json()["id"]
    r₂ = client.get(f"/user/{uid}")
    assert r₂.status_code == 200
    assert r₂.json()["username"] == "alice"
    assert "hashed_password" not in r₂.json()

def test_search_user():
    client.post("/users", json={"username": "bob", "password": "anotherpass"})
    resp = client.get("/search", params={"name": "A"})
    assert resp.status_code == 200
    assert any(u["username"] in ["alice", "bob"] for u in resp.json())

def test_login_token_and_update_user():
    creds = {"username": "alice", "password": "securepass"}
    r = client.post("/login", auth=(creds["username"], creds["password"]))
    assert r.status_code == 200
    token = r.json().get("access_token")
    headers = {"Authorization": f"Bearer {token}"}
    upd = client.put("/user/1", json={"full_name": "Alice Updated"}, headers=headers)
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Alice Updated"

def test_delete_user():
    headers = {"Authorization": f"Bearer {client.post('/login', auth=('bob','anotherpass')).json()['access_token']}"}
    r = client.delete("/user/2", headers=headers)
    assert r.status_code == 204
    assert client.get("/user/2").status_code == 404
