"""Modelos de datos de onsite (multi-tenant).

TODA entidad de datos lleva `user_id` y se filtra por el usuario autenticado: es el
invariante de aislamiento (ver `security/tenancy.py`). Respecto a self-hosted, la
diferencia de fondo es este `user_id` en `offers`, `applications` y `blocked_companies`,
más las tablas nuevas `users`, `consents` y `profiles`.

Requiere SQLAlchemy 2.x (ver requirements.txt). Las migraciones se gestionan con Alembic
(pendiente de cablear); mientras tanto `Base.metadata.create_all` crea el esquema.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    plan: Mapped[str] = mapped_column(String(20), default="free", nullable=False)  # free | pro
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    profile: Mapped["Profile"] = relationship(back_populates="user", uselist=False)
    consents: Mapped[list["Consent"]] = relationship(back_populates="user")


class Consent(Base):
    """Registro de consentimientos (datos obligatorio; acceso a portales con vencimiento)."""
    __tablename__ = "consents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(40), nullable=False)  # data | portal_access
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="consents")


class Profile(Base):
    """Perfil estructurado del usuario (equivalente a perfil.md, pero por usuario y en BD)."""
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, index=True, nullable=False)
    # Campos generales (cualquier rubro) — reflejan el perfil generalizado de la Fase 1
    field: Mapped[str] = mapped_column(String(120), default="")        # área / rubro
    role_target: Mapped[str] = mapped_column(String(120), default="")  # cargo buscado
    years_experience: Mapped[str] = mapped_column(String(40), default="")
    location: Mapped[str] = mapped_column(String(120), default="")
    modality: Mapped[str] = mapped_column(String(40), default="")      # remoto/híbrido/presencial
    salary_expectation: Mapped[str] = mapped_column(String(120), default="")
    data_json: Mapped[str] = mapped_column(Text, default="{}")         # perfil completo (skills, idiomas, etc.)
    cv_text: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    user: Mapped["User"] = relationship(back_populates="profile")


class Offer(Base):
    __tablename__ = "offers"
    __table_args__ = (UniqueConstraint("user_id", "url", name="uq_offer_user_url"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    company: Mapped[str] = mapped_column(String(200), default="")
    url: Mapped[str] = mapped_column(String(600), default="")
    portal: Mapped[str] = mapped_column(String(60), default="")
    raw_description: Mapped[str] = mapped_column(Text, default="")
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="PENDIENTE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id"), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ENVIADA")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class BlockedCompany(Base):
    __tablename__ = "blocked_companies"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_blocked_user_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)


class Portal(Base):
    """Catálogo de portales gestionable por el administrador (Fase 3, CRUD)."""
    __tablename__ = "portals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    country: Mapped[str] = mapped_column(String(60), default="")
    sector: Mapped[str] = mapped_column(String(60), default="")   # rubro
    base_url: Mapped[str] = mapped_column(String(300), default="")
    connector_type: Mapped[str] = mapped_column(String(20), default="html")  # api | rss | html
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    supports_autoapply: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    config_json: Mapped[str] = mapped_column(Text, default="{}")  # endpoint/campos del conector genérico
