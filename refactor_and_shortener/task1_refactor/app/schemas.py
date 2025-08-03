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
