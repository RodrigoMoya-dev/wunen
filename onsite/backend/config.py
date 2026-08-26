"""Configuración de onsite (leída del entorno)."""
import os


class Settings:
    # Clave para firmar los tokens de sesión. DEBE fijarse en producción.
    SECRET_KEY: str = os.getenv("ONSITE_SECRET_KEY", "cambiame-en-produccion")
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", "postgresql+psycopg://onsite:onsite@db:5432/onsite"
    )
    TOKEN_TTL_SECONDS: int = int(os.getenv("ONSITE_TOKEN_TTL", str(7 * 24 * 3600)))
    # Días de validez del consentimiento de acceso a portales (Fase 4)
    PORTAL_CONSENT_DAYS: int = int(os.getenv("ONSITE_PORTAL_CONSENT_DAYS", "30"))
    # Admin inicial opcional (para probar): si ambos están, se crea al arrancar.
    ADMIN_EMAIL: str = os.getenv("ONSITE_ADMIN_EMAIL", "")
    ADMIN_PASSWORD: str = os.getenv("ONSITE_ADMIN_PASSWORD", "")


settings = Settings()
