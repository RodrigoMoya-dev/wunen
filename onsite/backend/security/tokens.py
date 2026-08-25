"""Tokens de sesión firmados para onsite — solo stdlib (HMAC-SHA256).

Un token prueba quién es el usuario en cada pedido a la API, sin guardar estado en el
servidor. Es un JWT-like compacto y firmado (no cifrado: no pongas secretos dentro).
Lleva el id de usuario, cuándo se emitió y cuándo expira; la firma HMAC impide que
alguien lo altere sin conocer la clave secreta del servidor (`SECRET_KEY`).

Formato:  <payload_b64url>.<firma_b64url>   (payload = JSON compacto)
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Optional

_DEFAULT_TTL_SECONDS = 7 * 24 * 3600  # 7 días


class TokenError(Exception):
    """Token inválido, alterado o expirado."""


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(txt: str) -> bytes:
    pad = "=" * (-len(txt) % 4)
    return base64.urlsafe_b64decode(txt + pad)


def _sign(payload_b64: str, secret: str) -> str:
    sig = hmac.new(secret.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256).digest()
    return _b64url_encode(sig)


def create_token(user_id: int, secret: str, *, ttl_seconds: int = _DEFAULT_TTL_SECONDS,
                 now: Optional[int] = None) -> str:
    """Emite un token de sesión firmado para `user_id`."""
    if not secret:
        raise ValueError("SECRET_KEY vacía: no se puede firmar el token")
    issued = int(now if now is not None else time.time())
    payload = {"sub": int(user_id), "iat": issued, "exp": issued + int(ttl_seconds)}
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    return f"{payload_b64}.{_sign(payload_b64, secret)}"


def verify_token(token: str, secret: str, *, now: Optional[int] = None) -> int:
    """Devuelve el `user_id` si el token es válido y no expiró; si no, lanza TokenError."""
    if not token or "." not in token:
        raise TokenError("Formato de token inválido")
    payload_b64, sig = token.rsplit(".", 1)
    expected_sig = _sign(payload_b64, secret)
    if not hmac.compare_digest(sig, expected_sig):
        raise TokenError("Firma inválida (token alterado o clave incorrecta)")
    try:
        payload = json.loads(_b64url_decode(payload_b64))
    except (ValueError, json.JSONDecodeError):
        raise TokenError("Payload ilegible")
    current = int(now if now is not None else time.time())
    if current >= int(payload.get("exp", 0)):
        raise TokenError("Token expirado")
    return int(payload["sub"])
