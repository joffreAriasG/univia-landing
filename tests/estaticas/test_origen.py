"""El origen del lead se guarda al llegar, en un solo lugar (H-ORIG · RN-5, RN-4 · ADR 0004).

Historia: specs/spec/historias/H-ORIG-blog-conserva-origen.md (repo privado univia-landing-specs). Escenario propuesto
de `contenido.feature`: «toda página guarda el origen al llegar». Sin navegador.
"""

import re
import unittest

from tests.estaticas import sitio

ORIGEN_JS = sitio.RAIZ / "assets" / "js" / "origen.js"
LANDING_JS = sitio.RAIZ / "assets" / "js" / "landing.js"
SEGUIMIENTO_JS = sitio.RAIZ / "seguimiento.js"
SCRIPT = re.compile(r"<script\b[^>]*>", re.I)
SRC = re.compile(r'\bsrc="([^"]*)"')
ESCRIBE = re.compile(r"""setItem\(\s*['"]univia-(?:origen|entrada)['"]""")
# Versiones (?v=) que tenían origen.js y landing.js en `main` antes de H-ORIG. Valores fijos a propósito: «cambia respecto
# de main» no se puede comparar con la rama main viva, que después de fusionar sería igual a sí misma.
V_ORIGEN_ANTES, V_LANDING_ANTES = "2026-11-30", "2026-12-13a"


def scripts(pagina) -> list[tuple[str, str]]:
	"""(src, etiqueta completa) de cada <script src> de la página, en orden."""
	return [(SRC.search(t).group(1), t) for t in SCRIPT.findall(sitio.leer(pagina)) if SRC.search(t)]


def indice(lista, nombre: str):
	return next((i for i, (src, _) in enumerate(lista) if re.search(rf"(^|/){re.escape(nombre)}(\?|$)", src)), None)


class TestQuienGuardaElOrigen(unittest.TestCase):
	# H-ORIG criterio 7 · escenario propuesto «toda página guarda el origen al llegar» · RN-5 · ADR 0004
	def archivos_js_y_html(self):
		return list((sitio.RAIZ / "assets" / "js").glob("*.js")) + [SEGUIMIENTO_JS] + list(sitio.paginas())

	def test_7_solo_origen_js_escribe_origen_y_entrada(self):
		quienes = {p.relative_to(sitio.RAIZ).as_posix() for p in self.archivos_js_y_html()
		           if ESCRIBE.search(p.read_text(encoding="utf-8"))}
		self.assertEqual(quienes, {"assets/js/origen.js"}, "Solo origen.js puede escribir univia-origen y univia-entrada")

	def test_7_origen_js_guarda_las_dos_claves(self):
		texto = ORIGEN_JS.read_text(encoding="utf-8")
		for clave in ("univia-origen", "univia-entrada"):
			with self.subTest(clave=clave):
				self.assertIsNotNone(re.search(rf"""setItem\(\s*['"]{clave}['"]""", texto), f"origen.js no guarda {clave}")

	def test_7_landing_js_solo_lee_el_origen(self):
		texto = LANDING_JS.read_text(encoding="utf-8")
		for patron, motivo in ((r"utm_|gclid", "las UTM ni gclid"), (r"""['"]c['"]\s*[,\]]""", "el parámetro `c`")):
			with self.subTest(lee=motivo):
				self.assertIsNone(re.search(patron, texto), f"landing.js no debe leer {motivo} de la URL")
		for clave in ("univia-origen", "univia-entrada"):
			with self.subTest(clave=clave):
				self.assertIsNotNone(re.search(rf"""getItem\(\s*['"]{clave}['"]""", texto), f"landing.js no lee {clave}")

	def test_7_seguimiento_js_no_toca_origen_ni_entrada(self):
		self.assertIsNone(re.search(r"univia-origen|univia-entrada", SEGUIMIENTO_JS.read_text(encoding="utf-8")))


class TestOrigenEnLasPaginas(unittest.TestCase):
	# H-ORIG criterio 8 · escenario propuesto «toda página guarda el origen al llegar» · RN-5
	def test_8_son_13_paginas(self):
		self.assertEqual(len(sitio.paginas()), 13)

	def test_8_todas_cargan_origen_js_sin_defer_ni_async(self):
		for pagina in sitio.paginas():
			with self.subTest(pagina=sitio.ruta(pagina)):
				propios = [t for src, t in scripts(pagina) if re.search(r"(^|/)origen\.js(\?|$)", src)]
				self.assertEqual(len(propios), 1, "Debe cargar origen.js una sola vez")
				self.assertIsNone(re.search(r"\b(defer|async)\b", propios[0]), propios[0])

	def test_8_la_misma_version_en_todas_y_nueva(self):
		versiones = {}
		for pagina in sitio.paginas():
			for src, _ in scripts(pagina):
				if re.search(r"(^|/)origen\.js(\?|$)", src):
					versiones[sitio.ruta(pagina)] = src.partition("?v=")[2]
		self.assertEqual(len(set(versiones.values())), 1, f"origen.js con versiones distintas: {versiones}")
		version = next(iter(versiones.values()), "")
		self.assertTrue(version, "origen.js debe llevar ?v=")
		self.assertNotEqual(version, V_ORIGEN_ANTES, "origen.js cambió: sube su ?v=")

	def test_8_landing_js_cambia_de_version(self):
		for pagina in sitio.paginas():
			for src, _ in scripts(pagina):
				if re.search(r"(^|/)landing\.js(\?|$)", src):
					with self.subTest(pagina=sitio.ruta(pagina)):
						self.assertNotEqual(src.partition("?v=")[2], V_LANDING_ANTES, "landing.js cambió: sube su ?v=")

	def test_8_en_las_que_cargan_landing_js_origen_va_antes(self):
		con_landing = [p for p in sitio.paginas() if indice(scripts(p), "landing.js") is not None]
		self.assertEqual(len(con_landing), 4, "Cargan landing.js: inicio, planes, plataforma y nosotros")
		for pagina in con_landing:
			with self.subTest(pagina=sitio.ruta(pagina)):
				lista = scripts(pagina)
				i_origen = indice(lista, "origen.js")
				self.assertIsNotNone(i_origen, "falta origen.js")
				self.assertLess(i_origen, indice(lista, "landing.js"))


class TestOrigenJsSinRastros(unittest.TestCase):
	# H-ORIG criterio 9 · cookies_y_medicion.feature «sin peticiones a terceros antes de aceptar» · RN-4
	def test_9_sin_red_ni_cookies_ni_localstorage(self):
		texto = ORIGEN_JS.read_text(encoding="utf-8")
		for prohibido in ("fetch", "XMLHttpRequest", "sendBeacon", "document.cookie", "localStorage", "WebSocket"):
			with self.subTest(prohibido=prohibido):
				self.assertNotIn(prohibido, texto)


if __name__ == "__main__":
	unittest.main()
