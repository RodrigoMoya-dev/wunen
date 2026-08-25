"""Tests del núcleo de seguridad multi-tenant de onsite (solo stdlib, sin Docker).

Ejecutar desde `onsite/backend/`:
    python3 -m unittest tests.test_security -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from security import password, tokens, consent, tenancy  # noqa: E402


class PasswordTest(unittest.TestCase):
    def test_hash_y_verifica(self):
        h = password.hash_password("Secreta123!", iterations=50_000)
        self.assertTrue(password.verify_password("Secreta123!", h))
        self.assertFalse(password.verify_password("otra", h))

    def test_sal_distinta_por_hash(self):
        h1 = password.hash_password("misma", iterations=50_000)
        h2 = password.hash_password("misma", iterations=50_000)
        self.assertNotEqual(h1, h2, "cada hash debe usar una sal aleatoria")

    def test_hash_alterado_no_verifica(self):
        h = password.hash_password("x", iterations=50_000)
        self.assertFalse(password.verify_password("x", h[:-2] + "AA"))

    def test_contrasena_vacia_falla(self):
        with self.assertRaises(ValueError):
            password.hash_password("")

    def test_needs_rehash(self):
        h = password.hash_password("x", iterations=50_000)
        self.assertTrue(password.needs_rehash(h, iterations=600_000))
        self.assertFalse(password.needs_rehash(h, iterations=50_000))


class TokenTest(unittest.TestCase):
    SECRET = "clave-de-prueba"

    def test_crea_y_verifica(self):
        t = tokens.create_token(42, self.SECRET, now=1000)
        self.assertEqual(tokens.verify_token(t, self.SECRET, now=1000), 42)

    def test_expira(self):
        t = tokens.create_token(7, self.SECRET, ttl_seconds=100, now=1000)
        self.assertEqual(tokens.verify_token(t, self.SECRET, now=1050), 7)
        with self.assertRaises(tokens.TokenError):
            tokens.verify_token(t, self.SECRET, now=1101)

    def test_firma_invalida_con_otra_clave(self):
        t = tokens.create_token(1, self.SECRET, now=1000)
        with self.assertRaises(tokens.TokenError):
            tokens.verify_token(t, "clave-distinta", now=1000)

    def test_token_alterado_rechazado(self):
        t = tokens.create_token(1, self.SECRET, now=1000)
        payload, sig = t.rsplit(".", 1)
        forjado = payload[:-1] + ("A" if payload[-1] != "A" else "B") + "." + sig
        with self.assertRaises(tokens.TokenError):
            tokens.verify_token(forjado, self.SECRET, now=1000)


class ConsentTest(unittest.TestCase):
    def test_requiere_consentimiento_si_no_hay(self):
        self.assertTrue(consent.needs_data_consent(None))

    def test_requiere_reaceptar_version_vieja(self):
        viejo = consent.ConsentRecord(kind=consent.CONSENT_DATA, version="2020-01-01", accepted_at=0)
        self.assertTrue(consent.needs_data_consent(viejo, current_version="2026-08-25"))

    def test_version_vigente_no_requiere(self):
        ok = consent.ConsentRecord(kind=consent.CONSENT_DATA, version="2026-08-25", accepted_at=0)
        self.assertFalse(consent.needs_data_consent(ok, current_version="2026-08-25"))

    def test_consentimiento_con_vencimiento(self):
        rec = consent.ConsentRecord(kind=consent.CONSENT_PORTAL_ACCESS, version="x",
                                    accepted_at=1000, expires_at=2000)
        self.assertTrue(consent.is_consent_valid(rec, now=1500))
        self.assertFalse(consent.is_consent_valid(rec, now=2500))
        self.assertTrue(consent.needs_reconsent(rec, now=2500))


class TenancyTest(unittest.TestCase):
    class _Row:
        def __init__(self, user_id):
            self.user_id = user_id

    def test_owner(self):
        r = self._Row(5)
        self.assertTrue(tenancy.is_owner(r, 5))
        self.assertFalse(tenancy.is_owner(r, 6))

    def test_assert_owned_bloquea_ajeno(self):
        r = self._Row(5)
        tenancy.assert_owned(r, 5)  # no lanza
        with self.assertRaises(tenancy.TenantAccessError):
            tenancy.assert_owned(r, 999)

    def test_only_owned_filtra(self):
        rows = [self._Row(1), self._Row(2), self._Row(1)]
        self.assertEqual(len(tenancy.only_owned(rows, 1)), 2)


if __name__ == "__main__":
    unittest.main()
