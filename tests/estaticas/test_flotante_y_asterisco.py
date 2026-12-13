"""La tabla de planes lleva el «*» de la activación y el flotante usa una sola regla (H-DET · RN-1 · RN-8 · RN-12).

Historia: specs/spec/historias/H-DET-flotante-y-asterisco.md (repo privado univia-landing-specs).
"""

import re
import unittest

from tests.estaticas import sitio

JS = sitio.leer(sitio.RAIZ / "assets/js/landing.js")


def render_tabla() -> str:
	m = re.search(r"function renderTabla\(\)\{(.*?)\n    \}", JS, re.S)
	assert m, "No encuentro renderTabla en landing.js"
	return m.group(1)


class Tabla(unittest.TestCase):
	# H-DET criterio 9 · #74
	def test_fila_de_activacion_sale_de_planes_con_iva(self):
		fila = re.search(r"\['Activación[^\]]*\]", render_tabla())
		self.assertIsNotNone(fila, "No hay fila de activación en renderTabla")
		self.assertIn("+ IVA", fila.group(0).replace("\xa0", " "))
		self.assertIn("p.activacion", fila.group(0))

	# H-DET criterio 6 · #74
	def test_la_tabla_enlaza_la_nota_de_activacion(self):
		self.assertIn("#nota-activacion", render_tabla(), "La tabla no enlaza la nota de la activación")


class Flotante(unittest.TestCase):
	# H-DET criterio 1 · #73: el blog y los artículos usan la misma regla que el resto del sitio
	def test_blog_esconde_el_flotante_sobre_controles(self):
		wa = sitio.leer(sitio.RAIZ / "assets/js/wa-flotante.js")
		self.assertRegex(wa, r"univiaTapaControl=function", "wa-flotante.js no define la regla compartida")
		self.assertRegex(wa, r"tapa=window\.univiaTapaControl\(flo\)", "El blog no usa la regla compartida")

	def test_paginas_con_landing_cargan_la_regla_antes(self):
		for camino in ("index.html", "planes/index.html", "plataforma/index.html", "nosotros/index.html"):  # [H-NOS]
			self.assertTrue((sitio.RAIZ / camino).exists(), f"No existe {camino} (H-NOS)")
			pagina = sitio.leer(sitio.RAIZ / camino)
			with self.subTest(pagina=camino):
				self.assertIn("wa-flotante.js", pagina)
				self.assertLess(pagina.index("wa-flotante.js"), pagina.index("landing.js"))


if __name__ == "__main__":
	unittest.main()
