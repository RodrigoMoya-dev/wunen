"""App FastAPI de onsite (variante web multi-tenant).

Ensambla el núcleo de seguridad probado (security/) con los routers de autenticación y
onboarding. El aislamiento entre usuarios se garantiza en `app/deps.get_current_user`
+ el filtrado por `user_id` en cada router.
"""
import os
import sys

from fastapi import FastAPI

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config import settings                 # noqa: E402
from db import engine, SessionLocal          # noqa: E402
from models import Base, User                # noqa: E402
from security import password                # noqa: E402
from app.routers import auth, onboarding, portals_admin    # noqa: E402

app = FastAPI(title="Buscapega Onsite", version="0.1.0")


def _seed_admin():
    """Crea un usuario administrador inicial si se configuró y no existe (para probar)."""
    if not (settings.ADMIN_EMAIL and settings.ADMIN_PASSWORD):
        return
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == settings.ADMIN_EMAIL).first():
            return
        db.add(User(
            email=settings.ADMIN_EMAIL,
            password_hash=password.hash_password(settings.ADMIN_PASSWORD),
            email_verified=True, is_admin=True, plan="pro",
        ))
        db.commit()
        print(f"[onsite] Admin inicial creado: {settings.ADMIN_EMAIL}")
    finally:
        db.close()


@app.on_event("startup")
def _startup():
    # Provisional: crea el esquema si no existe. En producción, usar Alembic (pendiente).
    Base.metadata.create_all(bind=engine)
    _seed_admin()


@app.get("/api/health")
def health():
    return {"status": "ok", "variant": "onsite"}


app.include_router(auth.router)
app.include_router(onboarding.router)
app.include_router(portals_admin.router)
