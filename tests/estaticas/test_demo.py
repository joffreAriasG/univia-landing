"""Los botones de demo llevan al calendario (H-44 criterio 2, univia-landing#44 · CU-1).

Escenario: agendar_demo.feature «agendar desde cualquier página» (repo privado univia-landing-specs).
"""

import re
import unittest

from tests.estaticas import sitio

ENLACE = re.compile(r'<a\b[^>]*href="([^"]*)"[^>]*>(.*?)</a>', re.S | re.I)


def enlaces_de_demo() -> list[tuple[str, str, str]]:
	"""(página, href, texto) de cada enlace cuyo texto habla de la demo."""
	encontrados = []
	for p in sitio.paginas():
		for href, texto in ENLACE.findall(sitio.leer(p)):
			limpio = re.sub(r"<[^>]+>", "", texto).strip()
			if re.search(r"\bdemo\b", limpio, re.I):
				encontrados.append((sitio.ruta(p), href, limpio))
	return encontrados


class TestDemoAlCalendario(unittest.TestCase):
	# H-44 criterio 2 · los enlaces de demo del HTML
	def test_enlaces_de_demo_van_a_agenda(self):
		enlaces = enlaces_de_demo()
		self.assertGreater(len(enlaces), 20, "Se esperaban los enlaces de demo de las 12 páginas")
		fuera = [f"{p}: «{t}» → {h}" for p, h, t in enlaces if not h.endswith("#agenda")]
		self.assertEqual(fuera, [])

	# H-44 criterio 2 · los botones «Quiero <plan>» que arma landing.js
	def test_botones_de_planes_van_a_agenda(self):
		self.assertIn("b.href='#agenda'", sitio.landing_js())

	# H-44 criterio 2 · «Contacto» no cambia
	def test_contacto_sigue_en_contacto(self):
		for p in sitio.paginas():
			for href, texto in ENLACE.findall(sitio.leer(p)):
				if re.sub(r"<[^>]+>", "", texto).strip() == "Contacto":
					with self.subTest(pagina=sitio.ruta(p)):
						self.assertTrue(href.endswith("#contacto"), href)


if __name__ == "__main__":
	unittest.main()
