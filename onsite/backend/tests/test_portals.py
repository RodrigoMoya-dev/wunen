"""Tests de la validación de portales (Fase 3), solo stdlib, sin BD.

Ejecutar desde `onsite/backend/`:
    python3 -m unittest tests.test_portals -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from portals import validation  # noqa: E402


class SlugifyTest(unittest.TestCase):
    def test_acentos_y_espacios(self):
        self.assertEqual(validation.slugify("Bolsa Nacional de Empleo"), "bolsa-nacional-de-empleo")
        self.assertEqual(validation.slugify("Chiletrabajos.com"), "chiletrabajos-com")
        self.assertEqual(validation.slugify("Cómputrabajo"), "computrabajo")


class ValidatePortalTest(unittest.TestCase):
    def test_crea_deriva_slug_del_nombre(self):
        clean = validation.validate_portal({"name": "Laborum Chile", "country": "Chile"})
        self.assertEqual(clean["slug"], "laborum-chile")
        self.assertEqual(clean["connector_type"], "html")  # default

    def test_nombre_obligatorio_en_creacion(self):
        with self.assertRaises(validation.PortalValidationError):
            validation.validate_portal({"country": "Chile"})

    def test_connector_type_invalido(self):
        with self.assertRaises(validation.PortalValidationError):
            validation.validate_portal({"name": "X", "connector_type": "ftp"})

    def test_connector_type_valido(self):
        for t in ("api", "rss", "html"):
            clean = validation.validate_portal({"name": "X", "connector_type": t})
            self.assertEqual(clean["connector_type"], t)

    def test_slug_explicito_invalido(self):
        with self.assertRaises(validation.PortalValidationError):
            validation.validate_portal({"name": "X", "slug": "Mal Slug!"})

    def test_update_parcial_sin_nombre(self):
        # en update no exige nombre; solo valida lo que venga
        clean = validation.validate_portal({"enabled": False}, is_update=True)
        self.assertEqual(clean, {"enabled": False})

    def test_config_debe_ser_objeto(self):
        with self.assertRaises(validation.PortalValidationError):
            validation.validate_portal({"name": "X", "connector_type": "api", "config": "no-dict"})
        clean = validation.validate_portal(
            {"name": "X", "connector_type": "api", "config": {"endpoint": "https://x/api"}})
        self.assertEqual(clean["config"]["endpoint"], "https://x/api")

    def test_flags_a_bool(self):
        clean = validation.validate_portal({"name": "X", "enabled": 1, "supports_autoapply": 0})
        self.assertIs(clean["enabled"], True)
        self.assertIs(clean["supports_autoapply"], False)


if __name__ == "__main__":
    unittest.main()
