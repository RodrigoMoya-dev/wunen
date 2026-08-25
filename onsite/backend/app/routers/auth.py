"""Autenticación: registro (con consentimiento obligatorio), login y usuario actual."""
import os
import sys
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from config import settings                       # noqa: E402
from db import get_db                             # noqa: E402
from models import User, Consent                  # noqa: E402
from security import password, tokens, consent    # noqa: E402
from app.deps import get_current_user             # noqa: E402

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterIn(BaseModel):
    email: EmailStr
    password: str
    accept_terms: bool  # consentimiento obligatorio de datos (T&C + Privacidad)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    token: str
    plan: str


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if not data.accept_terms:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "Debes aceptar los Términos y la Política de Privacidad para registrarte")
    if len(data.password) < 8:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "La contraseña debe tener al menos 8 caracteres")
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Ese correo ya está registrado")

    user = User(email=str(data.email), password_hash=password.hash_password(data.password))
    db.add(user)
    db.flush()  # obtener user.id
    # Registrar el consentimiento de datos con la versión vigente y la fecha
    db.add(Consent(user_id=user.id, kind=consent.CONSENT_DATA,
                   version=consent.CURRENT_TERMS_VERSION,
                   accepted_at=datetime.now(timezone.utc)))
    db.commit()
    token = tokens.create_token(user.id, settings.SECRET_KEY, ttl_seconds=settings.TOKEN_TTL_SECONDS)
    return TokenOut(token=token, plan=user.plan)


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    # Verifica siempre (aunque el usuario no exista) para no filtrar qué correos existen.
    stored = user.password_hash if user else password.hash_password("dummy", iterations=50_000)
    if not password.verify_password(data.password, stored) or user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Correo o contraseña incorrectos")
    # Re-hash transparente si los parámetros quedaron viejos
    if password.needs_rehash(user.password_hash):
        user.password_hash = password.hash_password(data.password)
        db.commit()
    token = tokens.create_token(user.id, settings.SECRET_KEY, ttl_seconds=settings.TOKEN_TTL_SECONDS)
    return TokenOut(token=token, plan=user.plan)


class MeOut(BaseModel):
    id: int
    email: str
    plan: str
    is_admin: bool


@router.get("/me", response_model=MeOut)
def me(user: User = Depends(get_current_user)):
    return MeOut(id=user.id, email=user.email, plan=user.plan, is_admin=user.is_admin)
