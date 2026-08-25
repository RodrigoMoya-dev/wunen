"""Validación y normalización de portales (lógica pura, testeable sin BD).

Un portal del catálogo = datos (nombre, país, rubro, URL, tipo de conector, activo,
soporta auto-postulación) + un conector en código (Nivel 1) o config genérica (Nivel 2:
API/RSS). Aquí solo se valida/normaliza el payload; el CRUD (router) persiste.
"""
from __future__ import annotations

import re
import unicodedata

CONNECTOR_TYPES = {"api", "rss", "html"}


class PortalValidationError(ValueError):
    """El payload del portal es inválido."""


def slugify(text: str) -> str:
    """Convierte un nombre en un slug estable: minúsculas, sin acentos, con guiones."""
    normalized = unicodedata.normalize("NFKD", text or "")
    ascii_txt = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_txt).strip("-")
    return slug


def validate_portal(payload: dict, *, is_update: bool = False) -> dict:
    """Valida y normaliza el payload de un portal. Devuelve un dict limpio o lanza.

    En creación exige `name`. El `slug` se deriva del nombre si no viene. `connector_type`
    debe ser api|rss|html. Para conectores genéricos (api/rss) se admite `config` (dict).
    """
    clean: dict = {}

    name = (payload.get("name") or "").strip()
    if not is_update and not name:
        raise PortalValidationError("El portal necesita un nombre")
    if name:
        clean["name"] = name

    slug = (payload.get("slug") or "").strip().lower()
    if not slug and name:
        slug = slugify(name)
    if slug:
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise PortalValidationError(f"Slug inválido: {slug!r}")
        clean["slug"] = slug
    elif not is_update:
        raise PortalValidationError("No se pudo derivar un slug del nombre")

    ctype = (payload.get("connector_type") or ("html" if not is_update else "")).strip().lower()
    if ctype:
        if ctype not in CONNECTOR_TYPES:
            raise PortalValidationError(
                f"connector_type debe ser uno de {sorted(CONNECTOR_TYPES)}, no {ctype!r}"
            )
        clean["connector_type"] = ctype

    for field in ("country", "sector", "base_url"):
        if field in payload and payload[field] is not None:
            clean[field] = str(payload[field]).strip()

    for flag in ("enabled", "supports_autoapply"):
        if flag in payload and payload[flag] is not None:
            clean[flag] = bool(payload[flag])

    if "config" in payload and payload["config"] is not None:
        if not isinstance(payload["config"], dict):
            raise PortalValidationError("config debe ser un objeto (mapa de clave→valor)")
        clean["config"] = payload["config"]

    return clean
