# CLAUDE.md — Monorepo Buscapega

Guía de orientación para Claude Code al trabajar en este repositorio.

## Estructura del monorepo

Buscapega tiene **dos variantes del mismo producto** que comparten código, más un
núcleo común. Todo vive en una sola rama `main`, separado por carpetas:

```
Software/                 ← raíz del repositorio git
├── self-hosted/          ← variante actual: el usuario la instala en su máquina
│   ├── install.sh        ← instalador (terminal + web)
│   ├── installer-web/    ← asistente de instalación estilo WordPress
│   ├── docker/           ← docker-compose + servicios (backend, scraper, frontend, whatsapp)
│   ├── configuraciones/  ← scripts de sesiones, gmail, whatsapp, smoke-test
│   ├── setup/            ← captura de sesiones de portales (corre en el Mac)
│   ├── documentos/       ← settings.json, portales.json (generados/config)
│   ├── perfil.md         ← perfil del candidato (privado, git-ignored)
│   └── CLAUDE.md         ← guía técnica detallada de esta variante
├── onsite/               ← variante web multi-tenant (SaaS). Ver onsite/README.md
├── core/                 ← código compartido por ambas variantes. Ver core/README.md
├── docs/                 ← GitHub Pages (landing pública). DEBE estar en la raíz:
│                            Pages solo sirve desde / o /docs, no desde subcarpetas.
├── sync-github.sh        ← publica solo-código a GitHub (main → github:main)
└── .gitignore
```

- **self-hosted** = producto público auto-hospedado (como WordPress.org). Su código
  se publica en GitHub.
- **onsite** = plataforma web donde el usuario se registra y usa la app sin instalar
  nada (como WordPress.com). Solo `core/` se publica; lo específico del SaaS
  (facturación, admin, despliegue) se mantiene privado.
- **core** = lógica común (scrapers, evaluador IA, modelos base) que ambas variantes
  reutilizan, para no mantenerla dos veces.

## Dónde trabajar

- Para tocar la app instalable actual → `self-hosted/` (lee `self-hosted/CLAUDE.md`).
- Para la plataforma web nueva → `onsite/` (lee `onsite/README.md`).
- Para lógica que sirva a ambas → `core/` (lee `core/README.md`).

## Ramas y publicación

- Trabajo en ramas `feature_<desc>_ddmmYYYY` / `fix_<desc>_ddmmYYYY` → merge a `main`.
- `origin` = gitea (privado, completo). `github` = público, solo-código (vía
  `./sync-github.sh`, que excluye `obsidian/`, `buscapega/`, `grafica/`).
- Las carpetas privadas (`obsidian/`, vault `buscapega/`, `grafica/`) viven FUERA del
  repo y nunca se publican.
