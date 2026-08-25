"""Aislamiento multi-tenant (multi-inquilino) — el invariante de fondo de onsite.

Regla de oro: **un usuario nunca puede ver ni tocar datos de otro.** Toda entidad de
datos (ofertas, postulaciones, empresas bloqueadas, perfil) lleva un `user_id`, y cada
acceso se filtra o valida contra el usuario autenticado.

En el backend real el filtrado lo hace la consulta SQL (`.filter(Model.user_id == uid)`).
Aquí va la lógica pura del invariante, para poder probarla sin base de datos y usarla
como guardia en los routers (defensa en profundidad).
"""
from __future__ import annotations

from typing import Iterable, List, Protocol, TypeVar


class Owned(Protocol):
    """Cualquier objeto con dueño."""
    user_id: int


T = TypeVar("T", bound=Owned)


class TenantAccessError(PermissionError):
    """Un usuario intentó acceder a un recurso que no le pertenece."""


def is_owner(resource: Owned, user_id: int) -> bool:
    return getattr(resource, "user_id", None) == user_id


def assert_owned(resource: Owned, user_id: int) -> None:
    """Lanza TenantAccessError si `resource` no pertenece a `user_id`.

    Úsalo en cada endpoint que reciba un id de recurso antes de leer/modificar, como
    red de seguridad además del filtro por `user_id` en la consulta.
    """
    if not is_owner(resource, user_id):
        raise TenantAccessError(
            f"El recurso no pertenece al usuario {user_id}"
        )


def only_owned(resources: Iterable[T], user_id: int) -> List[T]:
    """Filtra una colección dejando solo lo que pertenece a `user_id`."""
    return [r for r in resources if is_owner(r, user_id)]
