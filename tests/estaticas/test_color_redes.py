"""H-RED-3 · cada ícono de redes del pie toma el color de su red solo al apuntar o con foco (lo que se ve sin navegador).

Historia: specs/spec/historias/H-RED-3-color-redes-al-pasar.md (repo privado, parada 1 aprobada por Joy el 2026-12-23,
Instagram en #D62976 sólido). El criterio 10 lo cuidan las pruebas aprobadas de H-RED y H-RED-2.
"""

import re
import unittest

from tests.estaticas import sitio
from tests.estaticas.test_iconos_redes import REDES, SVG, enlaces

HOJAS = ("landing.css", "blog.css")
COLORES = {"linkedin": "#0A66C2", "facebook": "#0866FF", "instagram": "#D62976"}
COMENTARIO = re.compile(r"/\*.*?\*/", re.S)


def hoja(nombre: str) -> str:
	return (sitio.RAIZ / "assets" / "css" / nombre).read_text(encoding="utf-8")


def reglas(css: str, medias: tuple = ()):
	"""(medias que la envuelven, selector, declaraciones) de cada regla; entra en los bloques `@...`."""
	css = COMENTARIO.sub("", css)
	i = 0
	while (abre := css.find("{", i)) != -1:
		nivel, fin = 1, abre + 1
		while nivel and fin < len(css):
			nivel += {"{": 1, "}": -1}.get(css[fin], 0)
			fin += 1
		cabeza, cuerpo = css[i:abre].split(";")[-1].strip(), css[abre + 1:fin - 1]
		if cabeza.startswith(("@media", "@supports", "@layer")):
			yield from reglas(cuerpo, medias + (re.sub(r"\s+", "", cabeza.lower()),))
		else:
			yield medias, cabeza, cuerpo
		i = fin


def de_redes(css: str):
	"""Las reglas que tocan los íconos de redes."""
	for medias, selector, cuerpo in reglas(css):
		if re.search(r"\.red(es)?\b|\.red-", selector) or "--red-" in cuerpo:
			yield medias, selector, cuerpo


class HoverYFoco(unittest.TestCase):
	# RN-4 · H-RED-3 criterio 5: `:hover` solo dentro de (hover:hover), `:focus-visible` fuera, sin transición ni animación
	def test_5_hover_solo_con_cursor(self):
		for nombre in HOJAS:
			for medias, selector, cuerpo in de_redes(hoja(nombre)):
				with self.subTest(css=nombre, selector=selector):
					con_cursor = any("(hover:hover)" in m and "not" not in m for m in medias)
					if ":hover" in selector:
						self.assertTrue(con_cursor, "Una regla con :hover está fuera de @media (hover:hover)")
					if ":focus-visible" in selector:
						self.assertFalse(con_cursor, "Una regla con :focus-visible está dentro de @media (hover:hover)")
					if ":hover" in selector or ":focus-visible" in selector:
						self.assertNotRegex(cuerpo, r"(?<![\w-])(transition|animation)(-[a-z-]+)?\s*:")


class ColoresEnVariables(unittest.TestCase):
	# H-RED-3 criterio 7: cada color en su variable, escrito una sola vez por archivo, con comentario de origen
	def test_7_variables_de_cada_red(self):
		for nombre in HOJAS:
			css = hoja(nombre)
			sin_comentarios = COMENTARIO.sub("", css)
			with self.subTest(css=nombre):
				self.assertNotRegex(css, r"(?i)#1877F2", "El azul viejo de Facebook no va")
			for red, color in COLORES.items():
				with self.subTest(css=nombre, red=red):
					declaracion = rf"(?i)--red-{red}\s*:\s*{color}(?![0-9a-f])"
					self.assertRegex(sin_comentarios, declaracion, f"Falta --red-{red}:{color}")
					self.assertEqual(len(re.findall(rf"(?i){color}(?![0-9a-f])", sin_comentarios)), 1, f"{color} se escribe una sola vez")
					self.assertEqual(len(re.findall(rf"--red-{red}\s*:", sin_comentarios)), 1)
					self.assertRegex(sin_comentarios, rf"var\(\s*--red-{red}\b", "La variable no se usa")

	# H-RED-3 criterio 7: el comentario de origen está junto a las variables
	def test_7_comentario_de_origen(self):
		for nombre in HOJAS:
			lineas = hoja(nombre).splitlines()
			for red in COLORES:
				with self.subTest(css=nombre, red=red):
					n = next((i for i, linea in enumerate(lineas) if re.search(rf"--red-{red}\s*:", linea)), None)
					self.assertIsNotNone(n, f"No se declara --red-{red}")
					# la línea de la declaración y las 4 anteriores (el comentario puede cubrir las tres variables)
					cerca = "\n".join(lineas[max(0, n - 4):n + 1])
					self.assertRegex(cerca, r"(?is)/\*.*?(linkedin|facebook|instagram|marca).*?\*/", "Falta el comentario de origen")


class ColoresForzados(unittest.TestCase):
	# H-RED-3 criterio 8: dentro de (forced-colors) no se rellena ni se colorea el dibujo (Instagram sigue en contorno)
	def test_8_sin_relleno_ni_color_en_colores_forzados(self):
		for nombre in HOJAS:
			for medias, selector, cuerpo in de_redes(hoja(nombre)):
				if not any("(forced-colors:active)" in m for m in medias):
					continue
				with self.subTest(css=nombre, selector=selector):
					self.assertNotIn("--red-", cuerpo)
					pintado = re.findall(r"(?<![\w-])(?:fill|stroke)\s*:\s*([^;}!]+)", cuerpo)
					self.assertEqual([v for v in pintado if v.strip() != "none"], [])


class RellenoEnElMarcado(unittest.TestCase):
	# RN-4 · H-RED-3 criterio 9: detrás del glifo de LinkedIn y Facebook va un relleno vacío con fill="none"
	def test_9_relleno_detras_del_glifo(self):
		self.assertEqual(len(sitio.paginas()), 13)
		for p in sitio.paginas():
			for red, contenido in zip(REDES, enlaces(p)):
				if red == "Instagram":
					continue
				with self.subTest(pagina=sitio.ruta(p), red=red):
					svg = SVG.search(contenido)
					self.assertIsNotNone(svg, "El enlace no tiene <svg>")
					formas = re.findall(r"<(path|rect|circle)\b([^>]*)>", svg.group(2))
					rellenos = [(i, atributos) for i, (etiqueta, atributos) in enumerate(formas) if etiqueta != "path"]
					self.assertEqual(len(rellenos), 1, "Falta el relleno (rect o circle) del ícono")
					posicion, atributos = rellenos[0]
					self.assertEqual(posicion, 0, "El relleno va detrás del glifo (antes en el marcado)")
					self.assertRegex(atributos, r'\sfill="none"')
					self.assertNotRegex(atributos, r'\sstyle=|\s(?:stroke|color)="(?!none")')


if __name__ == "__main__":
	unittest.main()
