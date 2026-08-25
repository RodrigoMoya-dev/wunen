# Buscapega

Automatización de búsqueda de empleo: rastrea ofertas en varios portales, las evalúa
contra tu perfil con IA (Claude) y te las presenta para revisar.

Este repositorio contiene **dos variantes del mismo producto**:

| Variante | Carpeta | Para quién |
|----------|---------|------------|
| **Self-hosted** | [`self-hosted/`](self-hosted/) | Instálalo en tu propia máquina con `install.sh`. |
| **Onsite (web)** | [`onsite/`](onsite/) | Plataforma web donde te registras y usas la app sin instalar nada. *(En construcción)* |

Ambas comparten el núcleo común en [`core/`](core/).

## Empezar con la variante self-hosted

```bash
cd self-hosted
./install.sh          # asistente de instalación (web por defecto, o --cli)
```

Requisitos: un motor de contenedores (Podman o Docker). El instalador genera la
configuración y levanta los servicios. Más detalle en [`self-hosted/README.md`](self-hosted/README.md).
