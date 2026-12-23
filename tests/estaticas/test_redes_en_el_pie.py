"""H-RED · enlaces a las redes de Univia Tech en el pie de las 13 páginas y `sameAs` en el JSON-LD.

Historia: specs/spec/historias/H-RED-redes-en-el-pie.md (repo privado, parada 1 aprobada por Joy el 2026-12-22).
Diseño: specs/diseno/redes-en-el-pie-2026-12-22.md. Instagram entra después con un `<li>` más: agrégalo a `REDES`.
"""

import re
import unittest
from html.parser import HTMLParser

from tests.estaticas import sitio

REDES = [
	("LinkedIn", "https://www.linkedin.com/company/univiatech/"),
	("Facebook", "https://www.facebook.com/univiatech/"),
	("Instagram", "https://www.instagram.com/univiatech/"),  # Joy, 2026-12-23
]
ETIQUETA = "Univia Tech en redes sociales"
AVISO = "(se abre en una pestaña nueva)"


class _Pie(HTMLParser):
	"""Lee el `<footer>`: la lista `.redes` (atributos, enlaces y su texto) y el orden de los bloques de `.fcontact`."""

	def __init__(self):
		super().__init__(convert_charrefs=True)
		self.en_pie = self.en_lista = False
		self.lista = None
		self.enlaces = []
		self.actual = None
		self.texto_pie = []

	def handle_starttag(self, tag, attrs):
		a = dict(attrs)
		if tag == "footer":
			self.en_pie = True
		if not self.en_pie:
			return
		if tag == "ul" and "redes" in (a.get("class") or "").split():
			self.en_lista, self.lista = True, a
			self.texto_pie.append("[REDES]")
		elif tag == "a" and self.en_lista:
			self.actual = {"attrs": a, "texto": "", "sr": ""}
		elif tag == "span" and self.actual is not None and "sr-only" in (a.get("class") or "").split():
			self.actual["en_sr"] = True

	def handle_endtag(self, tag):
		if tag == "footer":
			self.en_pie = False
		elif tag == "ul" and self.en_lista:
			self.en_lista = False
		elif tag == "a" and self.actual is not None:
			self.enlaces.append(self.actual)
			self.actual = None
		elif tag == "span" and self.actual is not None:
			self.actual.pop("en_sr", None)

	def handle_data(self, data):
		if not self.en_pie:
			return
		if self.actual is not None:
			self.actual["sr" if self.actual.get("en_sr") else "texto"] += data
		elif not self.en_lista:
			self.texto_pie.append(data)


def pie(pagina) -> _Pie:
	p = _Pie()
	p.feed(sitio.leer(pagina))
	return p


def norm(t: str) -> str:
	return re.sub(r"\s+", " ", t).strip()


class RedesEnElPie(unittest.TestCase):
	# H-RED criterio 1: lista .redes con su etiqueta, LinkedIn y Facebook en orden, entre el contacto y el ©
	def test_1_lista_de_redes_en_los_13_pies(self):
		self.assertEqual(len(sitio.paginas()), 13)
		for p in sitio.paginas():
			with self.subTest(pagina=sitio.ruta(p)):
				leido = pie(p)
				self.assertIsNotNone(leido.lista, "El pie no tiene <ul class=\"redes\">")
				self.assertEqual(leido.lista.get("aria-label"), ETIQUETA)
				self.assertEqual([(norm(e["texto"]), e["attrs"].get("href")) for e in leido.enlaces], REDES)
				texto = norm(" ".join(leido.texto_pie))
				self.assertRegex(texto, r"conversemos@univiatech\.com.*\[REDES\].*©", "Las redes van después del contacto y antes del ©")

	# H-RED criterio 2: pestaña nueva con noopener y aviso sr-only
	def test_2_enlaces_abren_pestana_nueva_con_aviso(self):
		for p in sitio.paginas():
			enlaces = pie(p).enlaces
			with self.subTest(pagina=sitio.ruta(p)):
				self.assertEqual(len(enlaces), len(REDES), "El pie debe enlazar cada red")
			for e in enlaces:
				with self.subTest(pagina=sitio.ruta(p), red=norm(e["texto"])):
					self.assertEqual(e["attrs"].get("target"), "_blank")
					self.assertIn("noopener", (e["attrs"].get("rel") or "").split())
					self.assertEqual(norm(e["sr"]), AVISO)


def organizaciones(nodo):
	"""Nodos Organization de Univia Tech en cualquier nivel del JSON-LD (no el author «Equipo Univia Tech»)."""
	if isinstance(nodo, list):
		for n in nodo:
			yield from organizaciones(n)
	elif isinstance(nodo, dict):
		if nodo.get("@type") == "Organization" and nodo.get("name") == "Univia Tech":
			yield nodo
		for clave, valor in nodo.items():
			if clave != "author":
				yield from organizaciones(valor)


class SameAs(unittest.TestCase):
	# H-RED criterio 3: cada Organization de Univia Tech declara sus redes
	def test_3_organization_con_same_as(self):
		encontradas = 0
		for p in sitio.paginas():
			for org in organizaciones(sitio.json_ld(p)):
				if set(org) <= {"@id"}:
					continue  # referencia a #org, sin datos propios
				encontradas += 1
				with self.subTest(pagina=sitio.ruta(p)):
					self.assertEqual(org.get("sameAs"), [url for _, url in REDES])
		self.assertGreaterEqual(encontradas, 10, "Se esperaban los nodos Organization de inicio, blog, Nosotros y 7 artículos")


class SoloEnlaces(unittest.TestCase):
	# H-RED criterio 4 · RN-4: nada de Meta ni LinkedIn se carga desde el HTML (la medición vive en seguimiento.js)
	def test_4_sin_recursos_de_redes(self):
		recurso = re.compile(r"<(?:script|iframe|img|link|source)\b[^>]*(?:facebook\.com|fbcdn|licdn|linkedin\.com|instagram\.com|cdninstagram)", re.I)
		for p in sitio.paginas():
			with self.subTest(pagina=sitio.ruta(p)):
				self.assertEqual(recurso.findall(sitio.leer(p)), [])


if __name__ == "__main__":
	unittest.main()
