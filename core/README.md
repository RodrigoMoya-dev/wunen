# Core — Núcleo compartido de Buscapega

> **Estado:** en construcción. Aquí vive la lógica común que reutilizan tanto
> `self-hosted/` como `onsite/`, para no mantenerla dos veces.

## Qué irá aquí

- **Scrapers / conectores de portales** (`scrapers/`): cada portal es un conector con
  una interfaz común. Hoy viven en `self-hosted/docker/scraper/scrapers/`; se irán
  extrayendo a `core/` a medida que `onsite/` los necesite.
- **Evaluador IA** (`evaluator/`): compara un perfil contra una oferta y le pone un
  puntaje. Es **agnóstico del rubro** (funciona para cualquier profesional). Incluye el
  modo Claude y el modo local por palabras clave (gratis). Hoy en
  `self-hosted/docker/backend/app/evaluator.py`.
- **Modelos base** (`models/`): representación de oferta, perfil estructurado, resultado
  de evaluación, etc.
- **Applicators** (`applicator/`): auto-postulación (solo self-hosted por ahora; onsite
  no la usa en el lanzamiento).

## Principio de extracción

La extracción a `core/` es **incremental y con pruebas**: no se mueve todo de golpe
(rompería self-hosted). Cada pieza se sube a `core/` cuando:

1. `onsite/` la necesita, **o**
2. se generaliza (p. ej. el perfil estructurado de la Fase 1, que sirve a ambas).

Mientras una pieza siga solo en `self-hosted/`, se considera aún no compartida.

*(Aún no hay código en esta carpeta; se irá poblando por fases.)*
