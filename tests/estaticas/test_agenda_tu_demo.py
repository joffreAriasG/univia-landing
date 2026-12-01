"""H-CTA · el llamado principal dice «Agenda tu demo» en todo el sitio (decisión de Joffre, 2026-12-01).

Historia: specs/spec/historias/H-CTA-agenda-tu-demo.md · textos: specs/textos/agenda-tu-demo-2026-12-01.md
(repo privado univia-landing-specs).
"""

import re
import unittest

from tests.estaticas import sitio

VIEJO = re.compile(r"agenda una demo", re.I)


class TestAgendaTuDemo(unittest.TestCase):
	def test_ninguna_pagina_dice_agenda_una_demo(self):
		for p in sitio.paginas():
			with self.subTest(pagina=sitio.ruta(p)):
				self.assertEqual(VIEJO.findall(sitio.leer(p)), [], "Todavía dice «Agenda una demo»")

	def test_ningun_script_dice_agenda_una_demo(self):
		for js in sorted((sitio.RAIZ / "assets" / "js").glob("*.js")):
			with self.subTest(script=js.name):
				self.assertEqual(VIEJO.findall(js.read_text(encoding="utf-8")), [])

	def test_el_llamado_principal_dice_agenda_tu_demo(self):
		for p in sitio.paginas():
			with self.subTest(pagina=sitio.ruta(p)):
				texto = sitio.leer(p)
				self.assertRegex(texto, r'href="[./]*#agenda"[^>]*>(<span class="txt-largo">)?Agenda tu demo<', "La cabecera no dice «Agenda tu demo»")

	def test_banda_final_de_articulos(self):
		for p in sitio.paginas():
			if not sitio.ruta(p).startswith("/blog/") or sitio.ruta(p) == "/blog/":
				continue
			with self.subTest(pagina=sitio.ruta(p)):
				self.assertIn("Agenda tu demo y conoce Univia en acción.", sitio.leer(p))


if __name__ == "__main__":
	unittest.main()
