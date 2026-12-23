"""H-RED-2 · cada enlace a redes del pie lleva su ícono en línea, además del nombre.

Historia: specs/spec/historias/H-RED-2-iconos-redes-en-el-pie.md (repo privado, parada 1 aprobada por Joy el 2026-12-23).
El nombre, el aviso `sr-only`, las URL y el orden (criterio 5) los cuidan las pruebas de `test_redes_en_el_pie.py`.
"""

import re
import unittest

from tests.estaticas import sitio

REDES = ("LinkedIn", "Facebook", "Instagram")
LISTA = re.compile(r'<ul\b[^>]*class="redes"[^>]*>.*?</ul>', re.S)
ENLACE = re.compile(r"<a\b([^>]*)>(.*?)</a>", re.S)
SVG = re.compile(r"<svg\b([^>]*)>(.*?)</svg>", re.S)


def lista_de_redes(pagina) -> str:
	footer = re.search(r"<footer\b.*?</footer>", sitio.leer(pagina), re.S)
	lista = LISTA.search(footer.group(0)) if footer else None
	if not lista:
		raise AssertionError(f'{sitio.ruta(pagina)}: el pie no tiene <ul class="redes">')
	return lista.group(0)


def enlaces(pagina) -> list[str]:
	"""El contenido de cada `a` de la lista, en orden."""
	return [m.group(2) for m in ENLACE.finditer(lista_de_redes(pagina))]


def sin_sangrias(marcado: str) -> str:
	return re.sub(r">\s+<", "><", re.sub(r"\s*\n\s*", " ", marcado)).strip()


class IconoEnCadaEnlace(unittest.TestCase):
	# H-RED-2 criterio 1: un solo <svg> decorativo al inicio de cada enlace, antes del nombre, en currentColor
	def test_1_cada_enlace_empieza_con_su_svg(self):
		self.assertEqual(len(sitio.paginas()), 13)
		for p in sitio.paginas():
			contenidos = enlaces(p)
			self.assertEqual(len(contenidos), len(REDES), sitio.ruta(p))
			for red, contenido in zip(REDES, contenidos):
				with self.subTest(pagina=sitio.ruta(p), red=red):
					self.assertEqual(len(re.findall(r"<svg\b", contenido)), 1, "El enlace debe tener un solo <svg>")
					svg = SVG.match(contenido.strip())
					self.assertIsNotNone(svg, "El enlace debe empezar con el <svg>")
					self.assertRegex(svg.group(1), r'\baria-hidden="true"')
					self.assertRegex(svg.group(1), r'\bfocusable="false"')
					self.assertTrue(contenido.strip()[svg.end():].lstrip().startswith(red), "El nombre va después del ícono")
					dentro = svg.group(2)
					self.assertNotRegex(dentro, r"<(title|desc|text|style)\b")
					self.assertEqual(re.sub(r"<[^>]*>", "", dentro).strip(), "", "El <svg> no lleva texto")
					colores = re.findall(r'\b(?:fill|stroke|color|stop-color)="([^"]*)"', svg.group(0))
					self.assertIn("currentColor", colores)
					self.assertEqual([c for c in colores if c not in ("currentColor", "none")], [], "Sin colores fijos")
					self.assertNotRegex(svg.group(0), r"\sstyle=")

	# H-RED-2 criterio 2: el mismo marcado de cada red en las 13 páginas, y distinto entre redes
	def test_2_mismo_svg_en_todas_las_paginas(self):
		por_red = {red: {} for red in REDES}
		for p in sitio.paginas():
			for red, contenido in zip(REDES, enlaces(p)):
				svg = SVG.search(contenido)
				with self.subTest(pagina=sitio.ruta(p), red=red):
					self.assertIsNotNone(svg, "El enlace no tiene <svg>")
				if svg:
					por_red[red][sitio.ruta(p)] = sin_sangrias(svg.group(0))
		unicos = []
		for red, dibujos in por_red.items():
			with self.subTest(red=red):
				self.assertEqual(len(dibujos), 13, "Falta el ícono en alguna página")
				self.assertEqual(len(set(dibujos.values())), 1, "El ícono cambia entre páginas")
				unicos.append(next(iter(dibujos.values())))
		self.assertEqual(len(set(unicos)), len(REDES), "Cada red necesita su propio ícono")


class IconosEnLinea(unittest.TestCase):
	# H-RED-2 criterio 3 · RN-4: nada se carga aparte; los únicos URL de la lista son los href de los enlaces
	def test_3_sin_recursos_externos_en_la_lista(self):
		for p in sitio.paginas():
			with self.subTest(pagina=sitio.ruta(p)):
				lista = lista_de_redes(p)
				self.assertNotRegex(lista, r"<(img|use|image|script|link|iframe)\b")
				sin_href = re.sub(r'(<a\b[^>]*?)\shref="[^"]*"', r"\1", lista)
				sin_ns = sin_href.replace('xmlns="http://www.w3.org/2000/svg"', "")
				self.assertNotRegex(sin_ns, r"(?i)https?:|//|url\(|\b(?:src|href)\s*=")


class SinPuntosSeparadores(unittest.TestCase):
	# H-RED-2 criterio 4: los íconos hacen de separador; se va la regla de los «·»
	def test_4_sin_la_regla_de_los_puntos(self):
		for nombre in ("landing.css", "blog.css"):
			with self.subTest(css=nombre):
				css = (sitio.RAIZ / "assets" / "css" / nombre).read_text(encoding="utf-8")
				css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
				self.assertNotRegex(css, r"\.redes\s+li\s*\+\s*li\s*::?before")


if __name__ == "__main__":
	unittest.main()
