"""Fuentes servidas desde el propio sitio (H-48, univia-landing#48 · RN-4 · ADR 0008).

Escenario: cookies_y_medicion.feature «sin peticiones a terceros antes de aceptar» (repo privado univia-landing-specs).
"""

import re
import unittest

from tests.estaticas import sitio

GOOGLE_FONTS = re.compile(r"fonts\.(googleapis|gstatic)\.com")
FUENTES = sitio.RAIZ / "assets" / "fuentes"


def archivos_del_sitio():
	for patron in ("*.html", "*.css", "*.js"):
		for f in sitio.RAIZ.rglob(patron):
			if not sitio.EXCLUIDAS.intersection(f.relative_to(sitio.RAIZ).parts):
				yield f


class TestFuentesPropias(unittest.TestCase):
	# H-48 criterio 1 · RN-4
	def test_sin_google_fonts(self):
		con_google = [
			f.relative_to(sitio.RAIZ).as_posix()
			for f in archivos_del_sitio()
			if GOOGLE_FONTS.search(f.read_text(encoding="utf-8"))
		]
		self.assertEqual(con_google, [])

	# H-48 criterio 3 · la fuente vive en el repo y se declara con swap
	def test_space_grotesk_en_assets(self):
		self.assertTrue(list(FUENTES.glob("*.woff2")), "No hay archivos .woff2 en assets/fuentes/")
		for css in ("landing.css", "blog.css"):
			with self.subTest(css=css):
				codigo = (sitio.RAIZ / "assets" / "css" / css).read_text(encoding="utf-8")
				cara = re.search(r"@font-face\s*\{[^}]*\}", codigo)
				self.assertIsNotNone(cara, f"{css} no declara @font-face")
				self.assertIn("Space Grotesk", cara.group(0))
				self.assertRegex(cara.group(0), r"url\([\"']?\.\./fuentes/[^)]+\.woff2")
				self.assertIn("font-display:swap", cara.group(0).replace(" ", ""))

	# H-48 criterio 4 · licencia OFL junto al archivo
	def test_licencia_ofl(self):
		ofl = FUENTES / "OFL.txt"
		self.assertTrue(ofl.exists(), "Falta assets/fuentes/OFL.txt")
		self.assertIn("SIL OPEN FONT LICENSE", ofl.read_text(encoding="utf-8").upper())


if __name__ == "__main__":
	unittest.main()
