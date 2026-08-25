"""CRUD de administración de portales (Fase 3). Solo administradores.

Nivel 1: gestiona los **datos** del portal (nombre, país, rubro, URL, tipo, activo,
soporta auto-postulación). El motor de scraping lee de aquí qué portales están activos
y corre el conector que corresponde. Nivel 2 (futuro): para api/rss, `config` define el
endpoint y el mapeo de campos del conector genérico, sin tocar código.
"""
import json
import os
import sys

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from db import get_db                                       # noqa: E402
from models import User, Portal                             # noqa: E402
from app.deps import require_admin                          # noqa: E402
from portals.validation import validate_portal, PortalValidationError  # noqa: E402

router = APIRouter(prefix="/api/admin/portals", tags=["admin", "portals"])


def _to_dict(p: Portal) -> dict:
    return {
        "id": p.id, "slug": p.slug, "name": p.name, "country": p.country,
        "sector": p.sector, "base_url": p.base_url, "connector_type": p.connector_type,
        "enabled": p.enabled, "supports_autoapply": p.supports_autoapply,
        "config": json.loads(p.config_json or "{}"),
    }


@router.get("")
def list_portals(country: str = "", sector: str = "", enabled: str = "",
                 _: User = Depends(require_admin), db: Session = Depends(get_db)):
    q = db.query(Portal)
    if country:
        q = q.filter(Portal.country == country)
    if sector:
        q = q.filter(Portal.sector == sector)
    if enabled in ("true", "false"):
        q = q.filter(Portal.enabled.is_(enabled == "true"))
    return [_to_dict(p) for p in q.order_by(Portal.name).all()]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_portal(payload: dict, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    try:
        clean = validate_portal(payload, is_update=False)
    except PortalValidationError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))
    if db.query(Portal).filter(Portal.slug == clean["slug"]).first():
        raise HTTPException(status.HTTP_409_CONFLICT, f"Ya existe un portal con slug {clean['slug']!r}")
    p = Portal(
        slug=clean["slug"], name=clean["name"], country=clean.get("country", ""),
        sector=clean.get("sector", ""), base_url=clean.get("base_url", ""),
        connector_type=clean.get("connector_type", "html"),
        enabled=clean.get("enabled", True), supports_autoapply=clean.get("supports_autoapply", False),
        config_json=json.dumps(clean.get("config", {}), ensure_ascii=False),
    )
    db.add(p)
    db.commit()
    return _to_dict(p)


def _get_or_404(db: Session, portal_id: int) -> Portal:
    p = db.get(Portal, portal_id)
    if p is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Portal no encontrado")
    return p


@router.get("/{portal_id}")
def get_portal(portal_id: int, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    return _to_dict(_get_or_404(db, portal_id))


@router.put("/{portal_id}")
def update_portal(portal_id: int, payload: dict, _: User = Depends(require_admin),
                  db: Session = Depends(get_db)):
    p = _get_or_404(db, portal_id)
    try:
        clean = validate_portal(payload, is_update=True)
    except PortalValidationError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))
    if "slug" in clean and clean["slug"] != p.slug and \
            db.query(Portal).filter(Portal.slug == clean["slug"]).first():
        raise HTTPException(status.HTTP_409_CONFLICT, f"Ya existe un portal con slug {clean['slug']!r}")
    for field in ("slug", "name", "country", "sector", "base_url", "connector_type",
                  "enabled", "supports_autoapply"):
        if field in clean:
            setattr(p, field, clean[field])
    if "config" in clean:
        p.config_json = json.dumps(clean["config"], ensure_ascii=False)
    db.commit()
    return _to_dict(p)


@router.delete("/{portal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_portal(portal_id: int, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    db.delete(_get_or_404(db, portal_id))
    db.commit()


@router.post("/{portal_id}/toggle")
def toggle_portal(portal_id: int, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Atajo para activar/desactivar un portal sin enviar todo el payload."""
    p = _get_or_404(db, portal_id)
    p.enabled = not p.enabled
    db.commit()
    return _to_dict(p)
