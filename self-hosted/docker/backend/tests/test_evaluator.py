"""Tests del evaluador generalizado (modo local, sin Docker ni API).

Ejecutar desde `self-hosted/docker/backend/`:
    python3 -m unittest tests.test_evaluator -v

Verifican que el motor es agnóstico del rubro: puntúa según el PERFIL del candidato,
sea tech o no, y que el caso tech previo no regresiona.
"""
import importlib.util
import json
import os
import tempfile
import unittest


def _load_evaluator(buscapega_dir):
    """Carga evaluator.py de forma aislada con BUSCAPEGA_DIR apuntando a un temp."""
    os.environ["BUSCAPEGA_DIR"] = buscapega_dir
    os.environ.pop("ANTHROPIC_API_KEY", None)  # forzar modo local
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "..", "app", "evaluator.py")
    spec = importlib.util.spec_from_file_location("evaluator_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _write_profile(buscapega_dir, profile: dict):
    docs = os.path.join(buscapega_dir, "documentos")
    os.makedirs(docs, exist_ok=True)
    with open(os.path.join(docs, "perfil_data.json"), "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False)


class EvaluatorGeneralTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ev = _load_evaluator(self.tmp)

    # --- Caso tech: no debe regresionar el comportamiento actual ---
    def test_perfil_tech_oferta_afin_puntua_alto(self):
        _write_profile(self.tmp, {
            "stack": [{"tech": "PHP"}, {"tech": "WordPress"}, {"tech": "Laravel"}, {"tech": "Docker"}],
            "avoid_technologies": [".Net", "Angular"],
            "field": "Desarrollo web",
        })
        r = self.ev._local_evaluate(
            "Desarrollador PHP Senior",
            "Buscamos experto en PHP, WordPress y Laravel para trabajo remoto. Sueldo USD 3000.",
            "USD 3000",
        )
        self.assertGreaterEqual(r["score"], 61, f"esperaba buen encaje, dio {r['score']}")
        self.assertEqual(r["modalidad"], "remoto")

    def test_perfil_tech_oferta_a_evitar_baja(self):
        _write_profile(self.tmp, {
            "stack": [{"tech": "PHP"}, {"tech": "WordPress"}],
            "avoid_technologies": [".net", "angular"],
        })
        afin = self.ev._local_evaluate("Dev PHP remoto", "PHP y WordPress, remoto", None)["score"]
        evit = self.ev._local_evaluate(
            "Desarrollador .Net", "Proyecto presencial en .Net y Angular", None
        )["score"]
        self.assertLess(evit, afin, "una oferta 'a evitar' debe puntuar menos que una afín")

    # --- Caso NO tech: generalización real ---
    def test_perfil_salud_oferta_afin_puntua(self):
        _write_profile(self.tmp, {
            "stack": [{"tech": "UCI"}, {"tech": "RCP"}, {"tech": "administración de medicamentos"}],
            "field": "Enfermería",
            "role_target": "Enfermera clínica",
        })
        afin = self.ev._local_evaluate(
            "Enfermera UCI",
            "Se requiere enfermera con manejo de UCI y RCP. Turnos presenciales.",
            None,
        )
        no_afin = self.ev._local_evaluate(
            "Contador auditor", "Se requiere contador para auditoría financiera.", None
        )
        self.assertGreater(afin["score"], no_afin["score"],
                           "la oferta afín al rubro salud debe superar a una ajena")
        self.assertIn("Uci", afin["tecnologias"] + [t.capitalize() for t in afin["tecnologias"]])

    # --- Sin perfil: neutro, no rompe ---
    def test_sin_perfil_no_rompe(self):
        r = self.ev._local_evaluate("Cargo cualquiera", "Descripción sin datos", None)
        self.assertIsInstance(r["score"], int)
        self.assertGreaterEqual(r["score"], 0)
        self.assertLessEqual(r["score"], 95)
        self.assertIn("perfil", r["razon"].lower())

    # --- Contrato de salida estable (lo consumen offers.py / frontend) ---
    def test_forma_del_resultado(self):
        r = self.ev._local_evaluate("X", "Y", None)
        for k in ("resumen", "tecnologias", "modalidad", "salario_estimado", "score", "razon"):
            self.assertIn(k, r)
        self.assertIsInstance(r["tecnologias"], list)


if __name__ == "__main__":
    unittest.main()
