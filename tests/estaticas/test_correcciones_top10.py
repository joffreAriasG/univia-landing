"""H-68B · correcciones del qa y el revisor sobre el top 10 de diseño (PR #68).

Historia: specs/spec/historias/H-68B-correcciones-top10.md (repo privado univia-landing-specs).
"""

import re
import unittest

from tests.estaticas import sitio

SECTORES = ("salud", "educación", "agricultura")


def pagina(camino: str) -> str:
	for p in sitio.paginas():
		if sitio.ruta(p) == camino:
			return sitio.leer(p)
	raise AssertionError(f"No existe la página {camino}")


class TestSinSectores(unittest.TestCase):
	"""Criterio 1 · RN-2: la primera pregunta del inicio no nombra sectores (HTML y JSON-LD)."""

	def test_pregunta_que_es_univia(self):
		inicio = pagina("/")
		html = re.search(r"<summary>¿Qué es Univia Tech y para qué tipo de empresa sirve\?</summary><p>(.*?)</p>", inicio).group(1)
		faq = next(b for b in sitio.json_ld(next(p for p in sitio.paginas() if sitio.ruta(p) == "/")) if b.get("@type") == "FAQPage")
		ld = next(q["acceptedAnswer"]["text"] for q in faq["mainEntity"] if q["name"].startswith("¿Qué es Univia Tech"))
		for texto, donde in ((html, "HTML"), (ld, "JSON-LD")):
			for sector in SECTORES:
				self.assertNotIn(sector, texto.lower(), f"La respuesta ({donde}) nombra «{sector}»")
		self.assertEqual(html, ld, "La respuesta del HTML y la del JSON-LD no coinciden")
		self.assertIn("cuatro planes (Start, Smart, Next y One)", html, "No es el texto del redactor (correcciones-top10-2026-12-01)")


class TestBloqueEmpresas(unittest.TestCase):
	"""Criterio 2 · RN-2: el bloque de empresas grandes no promete «acompañamiento a la medida» ni evoca grupos."""

	def test_bloque(self):
		texto = pagina("/plataforma/")
		self.assertNotIn("acompañamiento a la medida", texto)
		self.assertNotIn('id="grupos"', texto)
		bloque = re.search(r'<article class="perfil" id="empresas">(.*?)</article>', texto, re.S)
		self.assertIsNotNone(bloque, "Falta el bloque id=\"empresas\"")
		self.assertIn('href="#agenda"', bloque.group(1))
		self.assertIn("<h3>Univia One, para empresas grandes.</h3>", bloque.group(1), "No es el título del redactor")
		# [H-116] «salud» y «educación» salen de lo prohibido: #empresas nombra los módulos por industria de One (superada
		# H-68B criterio 2); «agricultura» y lo demás siguen prohibidos.
		for prohibido in ("consolida", "ilimitad", "varias empresas", "servidor dedicado", "agricultura"):
			self.assertNotIn(prohibido, bloque.group(1).lower())


class TestBlogDespuesDeContacto(unittest.TestCase):
	"""Criterio 4 · WCAG 2.4.3: el blog del inicio va después de contacto en el HTML, sin reordenar con CSS."""

	def test_orden(self):
		texto = pagina("/")
		# Ajustado con OK de Joy (2026-12-21, H-VIS-1 criterio 1.1): ahora #del-blog va antes de #preguntas y #contacto al final
		self.assertLess(texto.index('id="del-blog"'), texto.index('id="preguntas"'))
		self.assertLess(texto.index('id="preguntas"'), texto.index('id="contacto"'))
		self.assertNotRegex(texto, r"#del-blog\{[^}]*order:", "El blog se reordena con CSS")
		self.assertNotIn("main#inicio{display:flex", texto)


class TestBlogSinNominaEnTodos(unittest.TestCase):
	"""Criterio 7 · RN-2 en los 7 artículos y el índice del blog: la nómina no se suma como módulo y One sin sectores."""

	def test_todo_el_blog(self):
		blog = [p for p in sitio.paginas() if sitio.ruta(p).startswith("/blog/")]
		self.assertEqual(len(blog), 8)
		for p in blog:
			with self.subTest(pagina=sitio.ruta(p)):
				texto = sitio.leer(p)
				self.assertNotRegex(texto, r"(CRM|módulos)[^.<]{0,40}nómina", "Presenta la nómina como módulo que se suma")
				self.assertNotIn("Sector con normativa propia", texto)


class TestTextosDelRedactor(unittest.TestCase):
	"""Criterio 8 · textos de specs/textos/correcciones-top10-2026-12-01.md (filas 3b y 3f)."""

	def test_linea_de_demo_de_articulos(self):
		js = (sitio.RAIZ / "assets" / "js" / "articulo.js").read_text(encoding="utf-8")
		self.assertIn("'Agenda tu demo →'", js)
		self.assertNotIn("'Agenda una demo →'", js)

	def test_fila_tras_modulos(self):
		fila = re.search(r'<section class="block" id="siguiente-paso".*?</section>', pagina("/plataforma/"), re.S).group(0)
		self.assertIn('href="#agenda">Agenda tu demo</a>', fila)

	def test_main_recibe_el_foco(self):
		for p in sitio.paginas():
			with self.subTest(pagina=sitio.ruta(p)):
				self.assertRegex(sitio.leer(p), r'<main[^>]*\btabindex="-1"', "main no puede recibir el foco al saltar")


if __name__ == "__main__":
	unittest.main()
