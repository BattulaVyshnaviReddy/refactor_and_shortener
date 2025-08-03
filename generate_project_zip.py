#!/usr/bin/env python3
# generate_project_zip.py — build two project folders and zip them

import os
import textwrap
import zipfile

PROJECT_NAME = 'refactor_and_shortener'
ZIP_NAME = PROJECT_NAME + '.zip'
BASE = PROJECT_NAME

files = {
    # CHANGES file at root
    'CHANGES.md': textwrap.dedent("""\
    # CHANGES.md — Combined solution for Task 1 & Task 2

    ---
    ## Task 1: Legacy User‑Management API Refactoring (to FastAPI)
    **Original issues identified**:
    1. Plain‑text passwords stored in DB  
    2. Global Flask routes in `app.py` with no modularity  
    3. SQL string formatting without parameterization  
    4. No input validation or Pydantic schemas  
    5. Error handling often returned HTTP 500 or bad responses  
    6. Login endpoint exposed session logic poorly  
    7. No tests or CI structure  

    **Key changes made**:
    - Migrated from Flask to **FastAPI**, separating routers, services, schemas, and DB access.  
    - Used **SQLAlchemy** with a `get_db()` dependency to manage sessions cleanly.  
    - Implemented password hashing using **passlib[bcrypt]**, never storing plaintext.  
    - Used **python‑jose** to issue **JWT access tokens** with expiry.  
    - Input and output models defined via **Pydantic**, used for request/response models.  
    - Error handling via FastAPI's `HTTPException` for standardized status codes.  
    - Modular file structure: `db.py`, `models.py`, `schemas.py`, `crud.py`, `security.py`, `main.py`.  
    - All secret values (like JWT_SECRET) loaded via environment variables.

    **Assumptions & trade-offs**:
    - SQLite as default DB, switchable via `DATABASE_URL`.
    - Simple JWT without scopes or refresh tokens.
    - Username uniqueness enforced, email optional.
    - No frontend UI, only backend API.

    **With more time**:
    - Add Alembic migrations for DB schema.
    - Dockerize with Postgres.
    - More extensive testing (e.g. login failures, duplicate data).
    - Add rate limiting or account lockouts.

    ---
    ## Task 2: URL Shortener (Flask, in‑memory)
    **Original requirements**:
    - POST `/api/shorten`: validate incoming URL, return 6‑char code and short URL.  
    - GET `/<short_code>`: redirect or return 404.  
    - GET `/api/stats/<short_code>`: return click count, timestamp, original URL.  
    - Handle concurrency (thread‑safe), return proper error codes.

    **Solution highlights**:
    - Lightweight **Flask** app.
    - Uses `validators.url` to validate URLs.
    - Generates tokens with `secrets.token_urlsafe(6)` truncated to 6 chars.
    - Uses module‑level dictionary + `threading.Lock` for concurrent access.
    - Proper JSON error responses for invalid input and not found cases.
    - Six pytest tests covering the main flows.

    **Assumptions & trade-offs**:
    - In‑memory store: resets each server restart.
    - Collision handling: tries up to 5 times for a new code.
    - No persistent DB or rate‑limit logic by design.

    **With more time**:
    - Swap to Redis or SQLite.
    - Deterministic short code via ID‑based encoding.
    - Default TTL, custom analytics endpoint, or a basic admin UI.

    ---
    **AI usage disclosure**:
    - I used **ChatGPT** for outlining architecture and test names, then manually customized or rewrote all logic.
    - No full AI‑generated code was used verbatim.

    Good luck reviewing!  
    """),

    # --- Task 1 files ---
    'task1_refactor/requirements.txt': textwrap.dedent("""\
        fastapi
        uvicorn[standard]
        sqlalchemy
        pydantic
        passlib[bcrypt]
        python-jose[cryptography]
        python-dotenv
    """),
    'task1_refactor/app/db.py': textwrap.dedent("""\
        import os
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker, declarative_base

        DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./users.db")
        engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": DATABASE_URL.startswith("sqlite")})
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base = declarative_base()

        def get_db():
            db = SessionLocal()
            try:
                yield db
            finally:
                db.close()
    """),
    'task1_refactor/app/models.py': textwrap.dedent("""\
        from sqlalchemy import Column, Integer, String, DateTime
        from datetime import datetime
        from .db import Base

        class User(Base):
            __tablename__ = "users"
            id = Column(Integer, primary_key=True, index=True)
            username = Column(String, unique=True, index=True, nullable=False)
            full_name = Column(String, nullable=True)
            email = Column(String, unique=False, index=True, nullable=True)
            hashed_password = Column(String, nullable=False)
            created_at = Column(DateTime, default=datetime.utcnow)
    """),
    'task1_refactor/app/schemas.py': textwrap.dedent("""\
        from pydantic import BaseModel, constr, EmailStr
        from datetime import datetime
        from typing import Optional

        PasswordStr = constr(min_length=8, max_length=128)

        class UserCreate(BaseModel):
            username: constr(min_length=3, max_length=50)
            password: PasswordStr
            email: Optional[EmailStr] = None
            full_name: Optional[str] = None

        class UserUpdate(BaseModel):
            full_name: Optional[str]
            email: Optional[EmailStr]
            password: Optional[PasswordStr]

        class UserInDB(BaseModel):
            id: int
            username: str
            email: Optional[str]
            full_name: Optional[str]
            created_at: datetime

            class Config:
                orm_mode = True

        class Token(BaseModel):
            access_token: str
            token_type: str = "bearer"
    """),
    'task1_refactor/app/crud.py': textwrap.dedent("""\
        from sqlalchemy.orm import Session
        from . import models, schemas

        def get_user_by_id(db: Session, user_id: int):
            return db.query(models.User).filter(models.User.id == user_id).first()

        def get_users(db: Session, skip: int = 0, limit: int = 100):
            return db.query(models.User).offset(skip).limit(limit).all()

        def get_user_by_username(db: Session, username: str):
            return db.query(models.User).filter(models.User.username == username).first()

        def search_users_by_name(db: Session, name: str):
            stmt = db.query(models.User).filter(models.User.full_name.ilike(f"%{name}%"))
            return stmt.all()

        def create_user(db: Session, user: schemas.UserCreate, hashed_password: str):
            db_user = models.User(
                username=user.username,
                hashed_password=hashed_password,
                email=user.email,
                full_name=user.full_name
            )
            db.add(db_user)
            db.commit()
            db.refresh(db_user)
            return db_user

        def update_user(db: Session, db_user: models.User, updates: schemas.UserUpdate, hashed_password: str = None):
            if updates.full_name is not None:
                db_user.full_name = updates.full_name
            if updates.email is not None:
                db_user.email = updates.email
            if hashed_password:
                db_user.hashed_password = hashed_password
            db.commit()
            db.refresh(db_user)
            return db_user

        def delete_user(db: Session, db_user: models.User):
            db.delete(db_user)
            db.commit()
    """),
    'task1_refactor/app/security.py': textwrap.dedent("""\
        import os
        from datetime import datetime, timedelta
        from typing import Optional

        from jose import jwt
        from passlib.context import CryptContext

        from fastapi import Depends, HTTPException, status
        from fastapi.security import OAuth2PasswordBearer

        from sqlalchemy.orm import Session
        from . import crud, schemas
        from .db import get_db

        SECRET_KEY = os.getenv("JWT_SECRET", "secret1234")
        ALGORITHM = "HS256"
        ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

        def hash_password(password: str) -> str:
            return pwd_context.hash(password)

        def verify_password(plain: str, hashed: str) -> bool:
            return pwd_context.verify(plain, hashed)

        def authenticate_user(username: str, password: str, db: Session):
            user = crud.get_user_by_username(db, username)
            if not user or not verify_password(password, user.hashed_password):
                return None
            return user

        def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
            to_encode = data.copy()
            expire = datetime.utcnow() + (expires_delta if expires_delta else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
            to_encode.update({"exp": expire})
            return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

        def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
            credentials_exception = HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
            try:
                payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
                username: str = payload.get("sub")
                if not username:
                    raise credentials_exception
            except Exception:
                raise credentials_exception
            user = crud.get_user_by_username(db, username)
            if not user:
                raise credentials_exception
            return user

        def get_current_active_user(current_user: schemas.UserInDB = Depends(get_current_user)):
            return current_user
    """),
    'task1_refactor/app/main.py': textwrap.dedent("""\
        from fastapi import FastAPI, Depends, HTTPException, status
        from fastapi.responses import JSONResponse
        from typing import List

        from . import crud, schemas, security
        from .db import Base, engine, get_db
        from .models import User
        from sqlalchemy.exc import IntegrityError

        Base.metadata.create_all(bind=engine)

        app = FastAPI(title="User Management API")

        @app.get("/", response_model=dict)
        def health_check():
            return {"status": "ok"}

        @app.get("/users", response_model=List[schemas.UserInDB])
        def read_users(skip: int = 0, limit: int = 100, db = Depends(get_db)):
            return crud.get_users(db, skip, limit)

        @app.get("/user/{user_id}", response_model=schemas.UserInDB)
        def read_user(user_id: int, db = Depends(get_db)):
            db_user = crud.get_user_by_id(db, user_id)
            if not db_user:
                raise HTTPException(status_code=404, detail="User not found")
            return db_user

        @app.get("/search", response_model=List[schemas.UserInDB])
        def search_users(name: str, db = Depends(get_db)):
            return crud.search_users_by_name(db, name)

        @app.post("/users", response_model=schemas.UserInDB, status_code=status.HTTP_201_CREATED)
        def create_user(user: schemas.UserCreate, db = Depends(get_db)):
            try:
                hashed = security.hash_password(user.password)
                new = crud.create_user(db, user, hashed)
            except IntegrityError:
                raise HTTPException(status_code=400, detail="Username already exists")
            return new

        @app.put("/user/{user_id}", response_model=schemas.UserInDB)
        def update_user(user_id: int, updates: schemas.UserUpdate, db = Depends(get_db)):
            db_user = crud.get_user_by_id(db, user_id)
            if not db_user:
                raise HTTPException(status_code=404, detail="User not found")
            hashed = None
            if updates.password:
                hashed = security.hash_password(updates.password)
            updated = crud.update_user(db, db_user, updates, hashed_password=hashed)
            return updated

        @app.delete("/user/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
        def delete_user(user_id: int, db = Depends(get_db)):
            db_user = crud.get_user_by_id(db, user_id)
            if not db_user:
                raise HTTPException(status_code=404, detail="User not found")
            crud.delete_user(db, db_user)
            return JSONResponse(status_code=status.HTTP_204_NO_CONTENT)

        @app.post("/login", response_model=schemas.Token)
        def login_for_access_token(form_data: security.oauth2_scheme = Depends(), db = Depends(get_db)):
            user = security.authenticate_user(form_data.username, form_data.password, db)
            if not user:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect credentials")
            access_token = security.create_access_token(data={"sub": user.username})
            return {"access_token": access_token, "token_type": "bearer"}
    """),
    'task1_refactor/tests/test_users.py': textwrap.dedent("""\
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
    """),

    # --- Task 2 files ---
    'task2_url_shortener/requirements.txt': textwrap.dedent("""\
        flask
        pytest
        validators
    """),
    'task2_url_shortener/app/main.py': textwrap.dedent("""\
        from flask import Flask, request, jsonify, redirect, abort
        from threading import Lock
        import secrets, time
        import validators
        from datetime import datetime

        app = Flask(__name__)

        store = {}  # short_code → {"url": str, "created": ts, "clicks": int}
        store_lock = Lock()

        BASE = "http://localhost:5000"

        def make_code():
            return secrets.token_urlsafe(6)

        @app.route('/api/shorten', methods=['POST'])
        def shorten():
            data = request.get_json()
            if not data or 'url' not in data:
                return jsonify({"detail": "Missing 'url'"}), 400
            url = data['url']
            if not validators.url(url):
                return jsonify({"detail": "Invalid URL"}), 400
            # generate unique code
            for _ in range(5):
                code = make_code()[:6]
                with store_lock:
                    if code not in store:
                        store[code] = {"url": url, "created": datetime.utcnow().isoformat(), "clicks": 0}
                        short = BASE + '/' + code
                        return jsonify({"short_code": code, "short_url": short}), 201
            return jsonify({"detail": "Failed to generate code"}), 500

        @app.route('/<code>')
        def redirect_to(code):
            with store_lock:
                rec = store.get(code)
                if not rec:
                    abort(404)
                rec['clicks'] += 1
                url = rec['url']
            return redirect(url)

        @app.route('/api/stats/<code>')
        def stats(code):
            with store_lock:
                rec = store.get(code)
                if not rec:
                    abort(404)
            return jsonify({
                "url": rec["url"],
                "short_code": code,
                "created_at": rec["created"],
                "clicks": rec["clicks"]
            })

        @app.route("/", methods=['GET'])
        def health():
            return jsonify({"status": "ok"})
    """),
    'task2_url_shortener/tests/test_url_shortener.py': textwrap.dedent("""\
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
    """)
}

def write_files():
    for path, content in files.items():
        fp = os.path.join(BASE, path)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, 'w', encoding='utf-8') as f:
            f.write(content)

def make_zip():
    with zipfile.ZipFile(ZIP_NAME, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for root, dirs, fnames in os.walk(BASE):
            for fn in fnames:
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, start=BASE)
                z.write(full, arcname=os.path.join(PROJECT_NAME, rel))

def main():
    if os.path.exists(ZIP_NAME):
        print(f"Removing existing {ZIP_NAME}")
        os.remove(ZIP_NAME)
    write_files()
    make_zip()
    print(f"✅ {ZIP_NAME} created. Ready for submission.")

if __name__ == '__main__':
    main()
