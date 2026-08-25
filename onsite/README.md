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

*(Aún no hay código en esta carpeta; se irá construyendo por fases.)*
