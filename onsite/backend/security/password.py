"""Hashing de contraseñas para onsite — solo stdlib (PBKDF2-HMAC-SHA256).

Se usa la biblioteca estándar para no arrastrar dependencias nativas (bcrypt/argon2)
en el núcleo y poder probarlo sin Docker. PBKDF2-HMAC-SHA256 con sal aleatoria por
usuario y un número alto de iteraciones es una opción aceptada para almacenar
contraseñas. El formato del hash es versionado, así que más adelante se puede migrar a
argon2/bcrypt sin romper los hashes existentes (ver `needs_rehash`).

Formato almacenado (texto, seguro para guardar en la BD):
    pbkdf2_sha256$<iteraciones>$<sal_b64>$<hash_b64>
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

_ALGO = "pbkdf2_sha256"
_DEFAULT_ITERATIONS = 600_000  # recomendación OWASP para PBKDF2-HMAC-SHA256
_SALT_BYTES = 16
_DK_LEN = 32


def _b64e(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _b64d(txt: str) -> bytes:
    return base64.b64decode(txt.encode("ascii"))


def hash_password(password: str, *, iterations: int = _DEFAULT_ITERATIONS) -> str:
    """Devuelve el hash versionado de una contraseña, con sal aleatoria."""
    if not password:
        raise ValueError("La contraseña no puede estar vacía")
    salt = secrets.token_bytes(_SALT_BYTES)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations, _DK_LEN)
    return f"{_ALGO}${iterations}${_b64e(salt)}${_b64e(dk)}"


def verify_password(password: str, stored: str) -> bool:
    """Verifica una contraseña contra el hash almacenado, en tiempo constante."""
    try:
        algo, iters_s, salt_b64, hash_b64 = stored.split("$")
        if algo != _ALGO:
            return False
        iterations = int(iters_s)
        salt = _b64d(salt_b64)
        expected = _b64d(hash_b64)
    except (ValueError, AttributeError):
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations, len(expected))
    return hmac.compare_digest(dk, expected)


def needs_rehash(stored: str, *, iterations: int = _DEFAULT_ITERATIONS) -> bool:
    """True si el hash quedó con parámetros viejos (menos iteraciones u otro algoritmo).

    Permite re-hashear la contraseña en el próximo login exitoso sin pedirle nada al
    usuario, o migrar a otro algoritmo en el futuro.
    """
    try:
        algo, iters_s, _, _ = stored.split("$")
    except (ValueError, AttributeError):
        return True
    return algo != _ALGO or int(iters_s) < iterations
