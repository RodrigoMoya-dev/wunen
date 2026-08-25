#!/bin/bash
# Publica el código público a GitHub: main → github:main (fast-forward).
#
# main NUNCA contiene las carpetas privadas (obsidian/, buscapega/, grafica/): están
# fuera del repo y en .gitignore. Por eso publicamos main directo, con una verificación
# de seguridad que ABORTA si alguna carpeta privada se hubiera colado al árbol.
#
# (Antes se usaba una rama intermedia `public` para quitar carpetas privadas; quedó con
#  historia no relacionada tras la reescritura de historial del 2026-08-17 y hacía fallar
#  el merge. Este flujo directo es más simple y robusto.)
set -e

CURRENT=$(git branch --show-current)
if [[ "$CURRENT" != "main" ]]; then
  echo "Debes estar en 'main' para publicar (estás en '$CURRENT')." >&2
  exit 1
fi

# Verificación de seguridad: nada privado en el árbol versionado.
if git ls-files | grep -qE '^(obsidian/|buscapega/|grafica/)'; then
  echo "ERROR: hay carpetas privadas versionadas en main. Aborta la publicación." >&2
  git ls-files | grep -E '^(obsidian/|buscapega/|grafica/)' >&2
  exit 1
fi

echo "Publicando main → github:main..."
git push github main:main
echo "GitHub sincronizado con éxito (main → github:main)."
