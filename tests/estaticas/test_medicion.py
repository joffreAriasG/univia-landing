"""Medición sin Google Tag Manager (H-37 criterio 6 · ADR 0005).

Escenario: cookies_y_medicion.feature «sin Google Tag Manager» (repo privado univia-landing-specs).
"""

import unittest

from tests.estaticas import sitio


class TestSinGtm(unittest.TestCase):
	# ADR 0005 · H-37 criterio 6
	def test_seguimiento_no_carga_gtm(self):
		codigo = (sitio.RAIZ / "seguimiento.js").read_text(encoding="utf-8")
		self.assertNotIn("gtm.js", codigo, "seguimiento.js todavía puede cargar Google Tag Manager")
		self.assertNotRegex(codigo, r"\bGTM\s*:", "SEGUIMIENTO todavía tiene el campo GTM")

	def test_ninguna_pagina_carga_gtm(self):
		con_gtm = [sitio.ruta(p) for p in sitio.paginas() if "googletagmanager.com/gtm.js" in sitio.leer(p)]
		self.assertEqual(con_gtm, [])


if __name__ == "__main__":
	unittest.main()
