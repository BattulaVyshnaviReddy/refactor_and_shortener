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
