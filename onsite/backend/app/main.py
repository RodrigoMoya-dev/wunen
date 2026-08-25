"""App FastAPI de onsite (variante web multi-tenant).

Ensambla el núcleo de seguridad probado (security/) con los routers de autenticación y
onboarding. El aislamiento entre usuarios se garantiza en `app/deps.get_current_user`
+ el filtrado por `user_id` en cada router.
"""
import os
import sys

from fastapi import FastAPI

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from db import engine                       # noqa: E402
from models import Base                     # noqa: E402
from app.routers import auth, onboarding, portals_admin    # noqa: E402

app = FastAPI(title="Buscapega Onsite", version="0.1.0")


@app.on_event("startup")
def _startup():
    # Provisional: crea el esquema si no existe. En producción, usar Alembic (pendiente).
    Base.metadata.create_all(bind=engine)


@app.get("/api/health")
def health():
    return {"status": "ok", "variant": "onsite"}


app.include_router(auth.router)
app.include_router(onboarding.router)
app.include_router(portals_admin.router)
