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
