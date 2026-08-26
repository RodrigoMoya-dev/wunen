# Onsite — Buscapega como plataforma web (multi-tenant)

> **Estado:** en construcción. Esta carpeta contiene la variante **web** de Buscapega,
> donde el usuario se registra y usa la app sin instalar nada (modelo tipo WordPress.com
> / Odoo Online).

## Qué es

A diferencia de `self-hosted/` (un dueño por instalación, configurado por terminal),
`onsite/` es **multi-tenant** (multi-inquilino: muchos usuarios comparten el mismo
servidor pero cada uno ve y controla solo sus datos). El sitio ya viene con los
servicios corriendo; el usuario solo **se registra** y un **asistente dentro de la app**
(onboarding) reemplaza a la instalación por terminal.

## Diferencias con self-hosted

| | self-hosted | onsite |
|---|---|---|
| Instalación | `install.sh` en tu máquina | Ya instalada; el usuario solo se registra |
| Usuarios | Uno (el dueño) | Muchos, aislados entre sí (multi-tenant) |
| Configuración | Archivos `.env` + `perfil.md` | Asistente en la app → base de datos |
| Credenciales portales | Cookies compartidas | (Fase 4) por usuario, cifradas |
| IA | El dueño pone su API Key | Plan pago con cupos (gratis = evaluador local) |
| Auto-postulación | Sí | No (hasta resolver lo legal — ver plan) |

## Decisiones de arquitectura (ya tomadas)

- **Sin instalador para el usuario final.** El despliegue de la plataforma es interno
  y privado.
- **IA opcional.** Plan gratis usa el evaluador por palabras clave (`core/`); el plan
  pago usa Claude con cupos.
- **Sin auto-postulación** en el lanzamiento. Solo busca, evalúa y recomienda.
- **Legal desde el día uno:** consentimiento al registrarse + sección de Términos y
  Privacidad enlazada en el sitio.
- **Reutiliza `core/`** para scrapers, evaluador y modelos base.

## Fases (ver `buscapega/tareas pendientes.md` en el vault privado)

1. **Fase 2 — Onsite base:** cuentas, login, multi-tenant, onboarding, legal.
2. **Fase 3 — Portales generalistas (Chile) + filtros por rubro + CRUD de administración
   de portales.**
3. **Fase 4 — (Opcional) Auto-postulación** con credenciales cifradas y re-consentimiento.

## Estado actual (Fase 2 — base, en curso)

Ya construido y **probado sin Docker** (`onsite/backend/`):

- **Núcleo de seguridad** (`security/`, solo stdlib, 16 tests en `tests/test_security.py`):
  - `password.py` — hashing PBKDF2-HMAC-SHA256 con sal por usuario y re-hash transparente.
  - `tokens.py` — tokens de sesión firmados (HMAC) con expiración.
  - `consent.py` — consentimiento de datos versionado + consentimiento con vencimiento (Fase 4).
  - `tenancy.py` — invariante de aislamiento (un usuario nunca ve datos de otro).
- **Modelos multi-tenant** (`models.py`): `User`, `Consent`, `Profile`, `Offer`,
  `Application`, `BlockedCompany`, `Portal` — todas las entidades de datos con `user_id`.
- **Backend FastAPI** (`app/`): registro (con consentimiento obligatorio), login, `/me`,
  y onboarding del perfil por usuario. `app/deps.get_current_user` es la puerta del
  aislamiento.
- **Legal** (`legal/README.md`): borradores de T&C y Privacidad, versionados con el código.

### Pendiente de la Fase 2 (marcado para continuar)

- **Frontend** onsite (registro, login, asistente de onboarding, pie con enlaces legales).
- **Alembic** (migraciones reales; hoy `create_all` provisional).
- **docker-compose** de onsite (servicios compartidos + este backend).
- Confirmación de correo y recuperación de contraseña.

### Cómo probar el núcleo (sin Docker)

```bash
cd onsite/backend
python3 -m unittest tests.test_security tests.test_portals -v
```

### Cómo LEVANTAR onsite (con Docker/Podman)

```bash
cd onsite
cp .env.example .env          # ajusta ONSITE_SECRET_KEY y el admin de prueba
podman compose up -d --build  # o: docker compose up -d --build
```

- API y documentación interactiva: **http://localhost:8010/docs**
- Salud: **http://localhost:8010/api/health** → `{"status":"ok","variant":"onsite"}`
- Usa puertos propios (backend **8010**, db **5433**) para convivir con self-hosted.
- Si defines `ONSITE_ADMIN_EMAIL`/`ONSITE_ADMIN_PASSWORD` en `.env`, se crea un admin al
  arrancar (para probar el CRUD de portales). Usa un dominio de correo real (no `.local`,
  que la validación rechaza).

Probado de punta a punta: registro con consentimiento, login, `/me`, onboarding del
perfil, CRUD de portales como admin, y que un usuario normal recibe **403** en el panel
admin (aislamiento).

**Bajar el stack:** `podman compose down` (agrega `-v` para borrar también la base).

> Pendiente: el **frontend** (pantallas visuales de registro/login/onboarding/admin) aún
> no existe; hoy se prueba vía la API en `/docs`.
