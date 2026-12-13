"""Pruebas base del sitio: comprueban que los ayudantes leen bien el sitio y cuidan lo que ya funciona hoy.

Escenarios: specs/spec/escenarios/publicacion.feature (repo privado univia-landing-specs).
"""

import unittest

from tests.estaticas import sitio


class TestAyudantes(unittest.TestCase):
	# [H-NOS] 12 -> 13: se suma /nosotros/
	def test_hay_13_paginas(self):
		self.assertEqual(len(sitio.paginas()), 13, [sitio.ruta(p) for p in sitio.paginas()])

	def test_lee_los_4_planes_de_la_fuente_unica(self):
		planes = sitio.planes()
		self.assertEqual(list(planes), ["start", "smart", "next", "one"])
		for plan in planes.values():
			self.assertEqual(set(plan), {"mensual", "activacion", "horasActivacion", "horasCapacitacion", "dto"})  # H-79: sin `capacitacion`; H-84: `horasCapacitacion`

	def test_lee_el_contacto(self):
		self.assertRegex(sitio.contacto().get("whatsapp", ""), r"^593\d{9}$")


class TestPublicacion(unittest.TestCase):
	# RN-7 · ADR 0002 · publicacion.feature «la copia de prueba nunca se indexa»
	def test_las_13_paginas_tienen_noindex(self):
		sin = [sitio.ruta(p) for p in sitio.paginas() if 'content="noindex,nofollow"' not in sitio.leer(p)]
		self.assertEqual(sin, [], "Páginas sin noindex en el repo (la copia de prueba no se indexa)")

	# SEO · contenido.feature (base): el JSON-LD de cada página es JSON válido
	def test_json_ld_valido(self):
		for pagina in sitio.paginas():
			with self.subTest(pagina=sitio.ruta(pagina)):
				sitio.json_ld(pagina)  # falla con JSONDecodeError si un bloque está roto


if __name__ == "__main__":
	unittest.main()
