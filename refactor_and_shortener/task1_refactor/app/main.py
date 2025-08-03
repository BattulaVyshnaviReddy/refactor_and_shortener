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
