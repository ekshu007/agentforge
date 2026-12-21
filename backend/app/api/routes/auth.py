from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models import User
from app.db.session import SessionLocal

router = APIRouter(prefix="/auth", tags=["auth"])


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)


def _token(user: User) -> dict:
    return {"access_token": create_access_token(user.id), "token_type": "bearer"}


@router.post("/register", status_code=201)
async def register(body: Credentials):
    email = body.email.strip().lower()
    async with SessionLocal() as db:
        exists = (await db.execute(select(User).where(User.email == email))).scalars().first()
        if exists:
            raise HTTPException(409, "Email already registered")
        user = User(email=email, password_hash=hash_password(body.password))
        db.add(user)
        await db.commit()
    return _token(user)


@router.post("/login")
async def login(body: Credentials):
    email = body.email.strip().lower()
    async with SessionLocal() as db:
        user = (await db.execute(select(User).where(User.email == email))).scalars().first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return _token(user)


@router.get("/me")
async def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email}
