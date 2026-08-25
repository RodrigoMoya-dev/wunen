"""Evaluador de ofertas — generalizado para CUALQUIER rubro/profesión.

El motor es agnóstico del área: no hardcodea tecnologías. Todo el sesgo (qué
habilidades valora, qué evita, qué modalidad/renta prefiere) sale del PERFIL del
candidato. Así sirve igual a un desarrollador, una enfermera, un docente o un
vendedor.

Dos modos:
- **Claude** (si hay ANTHROPIC_API_KEY): usa `perfil.md` como contexto (cacheado).
- **Local** (sin API, plan gratis): puntúa con palabras clave derivadas del perfil
  estructurado del candidato (`documentos/perfil_data.json`), no de una lista tech fija.

La librería `anthropic` se importa de forma perezosa (lazy) para que este módulo se
pueda importar y testear sin tenerla instalada.
"""

import os
import json
from typing import Optional, Tuple, List

# --- Rutas (configurables para pruebas vía BUSCAPEGA_DIR) ---
_BUSCAPEGA_DIR = os.getenv("BUSCAPEGA_DIR", "/buscapega")
_PERFIL_MD_PATH = os.path.join(_BUSCAPEGA_DIR, "perfil.md")
_PERFIL_JSON_PATH = os.path.join(_BUSCAPEGA_DIR, "documentos", "perfil_data.json")

_DEFAULT_PROFILE_TEXT = (
    "Candidato sin perfil configurado todavía. Evalúa con criterio general: "
    "afinidad del rol, modalidad y renta indicadas en la oferta."
)


def _load_profile_text() -> str:
    try:
        with open(_PERFIL_MD_PATH, "r", encoding="utf-8") as f:
            text = f.read().strip()
            return text or _DEFAULT_PROFILE_TEXT
    except FileNotFoundError:
        return _DEFAULT_PROFILE_TEXT


def _load_structured_profile() -> Optional[dict]:
    """Lee el perfil estructurado (JSON) si existe; sirve al modo local."""
    try:
        with open(_PERFIL_JSON_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _build_system_prompt(profile_text: str) -> str:
    return f"""Eres un asistente experto en evaluar ofertas de trabajo para CUALQUIER profesión o rubro (tecnología, salud, educación, ventas, administración, oficios, legal, etc.). NO asumas un área específica: el rubro y las prioridades los define el PERFIL del candidato que se entrega más abajo.

Analiza la oferta y responde ÚNICAMENTE con un JSON válido, sin texto adicional:

{{
  "resumen": "descripción breve del perfil buscado (2-3 oraciones)",
  "tecnologias": ["habilidad o requisito clave 1", "habilidad 2"],
  "modalidad": "remoto|híbrido|presencial|no especificado",
  "salario_estimado": "rango indicado o 'No indicado'",
  "score": <0-100>,
  "razon": "explicación del score en 1-2 oraciones"
}}

(El campo "tecnologias" es la lista de habilidades/requisitos clave de la oferta; en
rubros no técnicos son competencias, no tecnologías.)

PERFIL DEL CANDIDATO:
{profile_text}

Criterios de score (derívalos del PERFIL de arriba, sea cual sea el rubro):
- Afinidad del rol y las habilidades con el perfil (40%): cuánto coincide la oferta con el cargo buscado, el área/rubro y las competencias del candidato. Penaliza lo que el perfil marque como "a evitar".
- Modalidad (25%): respeta la modalidad preferida del perfil (p. ej. remoto/híbrido) y penaliza la que rechaza.
- Renta (25%): compárala con la expectativa del perfil; si la oferta no indica salario, puntúa neutro.
- Otros factores (10%): ubicación, idiomas, tipo de contrato, sector.

Score: 0-40=no encaja, 41-60=parcial, 61-80=buen encaje, 81-100=excelente"""


# Cargado una vez al importar el módulo (igual que antes).
_profile_text = _load_profile_text()
_SYSTEM_PROMPT = _build_system_prompt(_profile_text)

_client = None
_client_init = False


def _get_client():
    """Cliente de Claude, con import perezoso de `anthropic`."""
    global _client, _client_init
    if not _client_init:
        _client_init = True
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if api_key:
            import anthropic  # import perezoso: el módulo se importa sin la lib
            _client = anthropic.Anthropic(api_key=api_key)
    return _client


def evaluate_offer(title: str, company: str, description: str, salary_raw: Optional[str] = None) -> dict:
    client = _get_client()
    if not client:
        # Sin API → evaluador local (plan gratis). Antes devolvía "sin evaluación";
        # ahora sí puntúa localmente para que la app sea útil sin API Key.
        return _local_evaluate(title, description, salary_raw)

    offer_text = f"Título: {title}\nEmpresa: {company}\n"
    if salary_raw:
        offer_text += f"Salario: {salary_raw}\n"
    offer_text += f"\n{description}"

    try:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system=[{"type": "text", "text": _SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": offer_text}],
        )
        return json.loads(response.content[0].text)
    except Exception as e:
        print(f"[Evaluator] Error Claude API: {e}. Usando evaluador local.")
        return _local_evaluate(title, description, salary_raw)


# --- Evaluador local (sin API), agnóstico del rubro ---

# La modalidad sí tiene vocabulario universal (aplica a cualquier profesión).
_REMOTE_WORDS = {"remote", "remoto", "teletrabajo", "teletrabajable", "anywhere",
                 "worldwide", "distributed", "home office", "homeoffice"}
_HYBRID_WORDS = {"hybrid", "híbrido", "hibrido", "semipresencial", "flexible"}
_SALARY_HINTS = ("$", "usd", "eur", "€", "clp", "£", "gbp", "sueldo", "salario",
                 "renta", "remuneración", "remuneracion")


def _profile_keywords() -> Tuple[List[str], List[str]]:
    """Palabras clave (positivas, negativas) derivadas del perfil del candidato.

    Positivas = sus habilidades/competencias declaradas (campo `stack`), su área
    (`field`) y su cargo buscado (`role_target`). Negativas = lo que marca a evitar.
    Para un perfil tech serán tecnologías; para uno de salud, competencias clínicas.
    """
    prof = _load_structured_profile()
    positives: List[str] = []
    negatives: List[str] = []
    if not prof:
        return positives, negatives

    for s in prof.get("stack", []) or []:
        tech = (s.get("tech") or "").strip().lower()
        if tech:
            positives.append(tech)
    for extra_key in ("field", "role_target"):
        val = (prof.get(extra_key) or "").strip().lower()
        if val:
            # el área/cargo puede traer varias palabras; toma términos significativos
            positives.extend(w for w in val.split() if len(w) > 3)
    for t in prof.get("avoid_technologies", []) or []:
        t = (t or "").strip().lower()
        if t:
            negatives.append(t)

    # dedup preservando orden
    positives = list(dict.fromkeys(positives))
    negatives = list(dict.fromkeys(negatives))
    return positives, negatives


def _local_evaluate(title: str, description: str, salary_raw: Optional[str]) -> dict:
    text = (title + " " + (description or "")).lower()
    positives, negatives = _profile_keywords()

    # Afinidad (0-40): cuántas habilidades del perfil aparecen en la oferta.
    if positives:
        matched = [k for k in positives if k in text]
        # con ~5 coincidencias se alcanza el tope; no exigir más de 8 términos.
        per = 40 / min(max(len(positives), 1), 8)
        affinity = min(40, round(len(matched) * per))
        has_profile = True
    else:
        matched = []
        affinity = 20  # neutro si aún no hay perfil configurado
        has_profile = False

    avoided = [k for k in negatives if k in text]
    if avoided:
        affinity = max(0, affinity - 20)

    # Modalidad (0-25) — vocabulario universal.
    if any(w in text for w in _REMOTE_WORDS):
        modality, mod_score = "remoto", 25
    elif any(w in text for w in _HYBRID_WORDS):
        modality, mod_score = "híbrido", 18
    else:
        modality, mod_score = "no especificado", 12

    # Renta (0-25) — estimación básica.
    sal_score = 12  # neutro si no hay info
    if salary_raw and any(x in salary_raw.lower() for x in _SALARY_HINTS):
        sal_score = 18

    score = min(95, affinity + mod_score + sal_score + 5)  # +5 base

    # Resumen / razón, sin lenguaje tech.
    skills_display = [k.capitalize() for k in matched[:6]] or ["No detectadas"]
    avoid_msg = f" Menciona {', '.join(avoided)}, que el perfil prefiere evitar." if avoided else ""
    resumen = (
        f"Oferta de {title} en modalidad {modality}. "
        f"Coincidencias con tu perfil: {', '.join(skills_display)}.{avoid_msg} "
        f"[Evaluación local — sin API Claude]"
    )
    if not has_profile:
        resumen = (
            f"Oferta de {title} en modalidad {modality}. "
            f"Configura tu perfil para una evaluación más precisa. "
            f"[Evaluación local — sin API Claude]"
        )

    if has_profile:
        razon = f"Afinidad {'alta' if affinity >= 25 else 'baja'} con tu perfil"
        if avoided:
            razon += f"; incluye {', '.join(avoided)} (a evitar)"
        razon += f"; modalidad {modality}"
    else:
        razon = f"Sin perfil configurado; puntaje base por modalidad ({modality}) y renta"

    return {
        "resumen": resumen,
        "tecnologias": [k.capitalize() for k in matched[:8]],
        "modalidad": modality,
        "salario_estimado": salary_raw or "No indicado",
        "score": int(score),
        "razon": razon,
    }
