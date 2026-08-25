"""Dependencias de FastAPI: usuario autenticado y guardias multi-tenant."""
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config import settings          # noqa: E402
from db import get_db                # noqa: E402
from models import User              # noqa: E402
from security import tokens          # noqa: E402


def get_current_user(
    authorization: str = Header(default=""),
    db: Session = Depends(get_db),
) -> User:
    """Extrae y valida el token `Authorization: Bearer <token>` y devuelve el usuario.

    Es la puerta del aislamiento: todo endpoint de datos depende de esto y luego filtra
    por `current_user.id`.
    """
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Falta el token de sesión")
    token = authorization.split(" ", 1)[1].strip()
    try:
        user_id = tokens.verify_token(token, settings.SECRET_KEY)
    except tokens.TokenError as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, f"Token inválido: {e}")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Usuario no encontrado")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Requiere permisos de administrador")
    return user
