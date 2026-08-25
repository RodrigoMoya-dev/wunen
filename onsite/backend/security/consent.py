"""Consentimiento legal y de datos para onsite — lógica pura (stdlib).

Cubre dos necesidades del plan:
- **Consentimiento de datos** (obligatorio al registrarse): guardar CV y perfil. Se
  versiona: si cambian los Términos/Privacidad, se pide re-aceptar la versión nueva.
- **Consentimiento con vencimiento** (para la futura auto-postulación, Fase 4): un
  permiso que caduca a los N días y hay que renovar (p. ej. cada mes).

Aquí va solo la lógica de decisión (qué versión rige, si hace falta re-aceptar). El
almacenamiento (tabla `consents`) vive en `models.py`.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

# Versión vigente de los documentos legales. Súbela cuando cambien los T&C / Privacidad;
# los usuarios con una versión anterior deberán volver a aceptar.
CURRENT_TERMS_VERSION = "2026-08-25"

# Tipos de consentimiento
CONSENT_DATA = "data"                 # guardar/procesar CV y perfil (obligatorio)
CONSENT_PORTAL_ACCESS = "portal_access"  # guardar acceso a portales (Fase 4, con vencimiento)


@dataclass(frozen=True)
class ConsentRecord:
    """Un consentimiento otorgado por un usuario (lo que se persiste)."""
    kind: str
    version: str
    accepted_at: int          # epoch segundos
    expires_at: Optional[int] = None  # None = no vence


def needs_data_consent(record: Optional[ConsentRecord],
                       *, current_version: str = CURRENT_TERMS_VERSION) -> bool:
    """True si el usuario debe (re)aceptar el consentimiento de datos.

    Ocurre si nunca aceptó, o si aceptó una versión anterior a la vigente.
    """
    if record is None or record.kind != CONSENT_DATA:
        return True
    return record.version != current_version


def is_consent_valid(record: Optional[ConsentRecord], *, now: int) -> bool:
    """True si un consentimiento sigue vigente (existe y no ha vencido)."""
    if record is None:
        return False
    if record.expires_at is None:
        return True
    return now < record.expires_at


def needs_reconsent(record: Optional[ConsentRecord], *, now: int) -> bool:
    """True si un consentimiento con vencimiento hay que renovarlo (caducó o no existe)."""
    return not is_consent_valid(record, now=now)
