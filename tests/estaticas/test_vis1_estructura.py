"""Mejoras visuales · entrega H-VIS-1 · estructura y ritmo (RN-2, RN-3, RN-4 · CU-1, CU-2, CU-4).

Historia: specs/spec/historias/H-VIS-mejoras-visuales.md (criterios 1.1 a 1.9). Propuesta de diseño aprobada:
specs/diseno/mejoras-visuales-2026-12-21.md (M1, M2, M11, M13, M14), repo privado univia-landing-specs.
Sin navegador: lee el HTML y el CSS del repo. Lo que mide el navegador (1.2, 1.3 en pantalla, 1.8) va en
`tests/navegador/test_vis_navegador.py`. A mano (disenador a 375 y 1440 px): 1.5, la parte visual de 1.6 y de 1.9.
"""

import re
import unittest

from tests.estaticas import sitio

SECCIONES = re.compile(r"<section\b([^>]*)>", re.I)
ID = re.compile(r'\bid="([^"]+)"')
COMERCIALES = ("index.html", "plataforma/index.html", "planes/index.html")
MEDIA = re.compile(r"@media[^{]*\{(?:[^{}]*\{[^{}]*\})*\s*\}")
REGLA = re.compile(r"([^{}]+)\{([^{}]*)\}")


def pagina(ruta: str) -> str:
	return (sitio.RAIZ / ruta).read_text(encoding="utf-8")


def main_de(texto: str) -> str:
	m = re.search(r"<main\b[^>]*>(.*)</main>", texto, re.S)
	assert m, "La página no tiene <main>"
	return m.group(1)


def ids_de_secciones(texto: str) -> list[str]:
	"""Ids de las `<section>` de <main>, en orden (una sección sin id aparece como '')."""
	return [(ID.search(a) or [None, ""])[1] for a in SECCIONES.findall(main_de(texto))]


def reglas_base(css: str, selector: str) -> list[str]:
	"""Declaraciones de las reglas de nivel superior (sin `@media`) cuyo selector incluye exactamente `selector`."""
	plano = MEDIA.sub("", re.sub(r"/\*.*?\*/", "", css, flags=re.S))
	salida = []
	for sel, decl in REGLA.findall(plano):
		if selector in [s.strip() for s in sel.split(",")]:
			salida.append(re.sub(r"\s+", " ", decl.strip()))
	return salida


def css(nombre: str) -> str:
	return (sitio.RAIZ / "assets" / "css" / nombre).read_text(encoding="utf-8")


class OrdenDelInicio(unittest.TestCase):
	# RN-2 · H-VIS-1 criterio 1.1 (M1)
	def test_agenda_es_lo_ultimo_del_inicio(self):
		ids = ids_de_secciones(pagina("index.html"))
		self.assertIn("contacto", ids)
		self.assertEqual(ids[-1], "contacto", f"El inicio no termina en la agenda: {ids}")

	# RN-2 · H-VIS-1 criterio 1.1 (M1): «Del blog» va antes de las preguntas (o entre #como y #planes)
	def test_del_blog_va_antes_de_preguntas(self):
		ids = ids_de_secciones(pagina("index.html"))
		self.assertIn("del-blog", ids)
		self.assertLess(ids.index("del-blog"), ids.index("preguntas"), f"«Del blog» sigue después de las preguntas: {ids}")


class BandaDeCierre(unittest.TestCase):
	def banda_antes_de_contacto(self, ruta: str) -> str:
		texto = main_de(pagina(ruta))
		m = re.search(r'<section\b[^>]*\bid="contacto"', texto)
		self.assertIsNotNone(m, f"{ruta} no tiene #contacto")
		antes = texto[: m.start()].rstrip()
		self.assertTrue(antes.endswith("</section>"), f"{ruta}: antes de #contacto no hay una sección")
		inicio = antes.rfind("<section")
		return antes[inicio:]

	# RN-5 · H-VIS-1 criterio 1.3 (M2a) · CU-1, CU-2
	def test_cta_band_justo_antes_de_contacto(self):
		for ruta in COMERCIALES:
			with self.subTest(pagina=ruta):
				bloque = self.banda_antes_de_contacto(ruta)
				apertura = re.match(r"<section\b[^>]*>", bloque).group(0)
				self.assertRegex(apertura, r'class="[^"]*\bcta-band\b', f"{ruta}: la sección previa a #contacto no es .cta-band")

	# RN-5 · H-VIS-1 criterio 1.3: «Agenda tu demo» (lima) y WhatsApp (ghost), con h2 y p (el texto lo pone el redactor)
	def test_banda_tiene_agenda_lima_y_whatsapp_ghost(self):
		for ruta in COMERCIALES:
			with self.subTest(pagina=ruta):
				bloque = self.banda_antes_de_contacto(ruta)
				if "cta-band" not in bloque.split(">", 1)[0]:
					self.fail(f"{ruta}: no existe la .cta-band antes de #contacto")
				self.assertRegex(bloque, r"<h2\b[^>]*>\s*\S")
				self.assertRegex(bloque, r"<p\b[^>]*>\s*\S")
				agenda = re.search(r'<a\b[^>]*class="([^"]*)"[^>]*href="#agenda"[^>]*>[^<]*Agenda tu demo|<a\b[^>]*href="#agenda"[^>]*class="([^"]*)"[^>]*>[^<]*Agenda tu demo', bloque)
				self.assertIsNotNone(agenda, "Falta el enlace «Agenda tu demo» a #agenda")
				self.assertIn("btn-primary", "".join(g or "" for g in agenda.groups()))
				wa = re.search(r'<a\b[^>]*class="([^"]*\bjs-wa\b[^"]*)"[^>]*href="https://wa\.me/' + sitio.NUMERO_OFICIAL, bloque)
				self.assertIsNotNone(wa, "Falta el enlace a WhatsApp (.js-wa, número oficial)")
				self.assertIn("btn-ghost", wa.group(1))
				self.assertIn('rel="noopener"', bloque)


class RasgosDelHero(unittest.TestCase):
	def lista(self) -> str:
		m = re.search(r'<ul\b[^>]*class="chips"[^>]*>(.*?)</ul>', pagina("index.html"), re.S)
		self.assertIsNotNone(m, "El hero no tiene la lista de rasgos (ul.chips)")
		return m.group(1)

	# RN-2 · H-VIS-1 criterio 1.6 (M11): ni botón ni enlace · H-MED criterio 2: textos nuevos (cierra la decisión 5; Joy autorizó 2026-12-22)
	def test_rasgos_no_son_tocables_y_conservan_su_texto(self):
		lista = self.lista()
		self.assertNotRegex(lista, r"<(button|a)\b")
		textos = [re.sub(r"<[^>]+>", "", li).strip() for li in re.findall(r"<li\b[^>]*>(.*?)</li>", lista, re.S)]
		self.assertEqual(textos, ["Desarrollos a tu medida", "Todo en un solo sistema", "Implementación acompañada", "Al día con el SRI"])

	# RN-2 · H-VIS-1 criterio 1.6 (M11): sin borde ni forma de pastilla, separados por «·», en --muted
	def test_rasgos_sin_forma_de_boton(self):
		hoja = css("landing.css")
		decl = " ".join(reglas_base(hoja, ".hero .chips li"))
		self.assertTrue(decl, "No hay regla `.hero .chips li`")
		self.assertNotRegex(decl, r"\bborder\s*:\s*[1-9]|border-radius|\bbackground\s*:", f"Los rasgos aún parecen botones: {decl}")
		self.assertIn("var(--muted)", decl)

	# RN-2 · H-VIS-1 criterio 1.6 (M11): el separador «·» (en el HTML o en un ::before/::after del CSS)
	def test_rasgos_separados_por_punto_medio(self):
		en_html = "·" in self.lista()
		en_css = any("·" in d for sel in (".hero .chips li::before", ".hero .chips li::after", ".hero .chips li + li::before",
			".hero .chips li:not(:first-child)::before", ".hero .chips li + li::after") for d in reglas_base(css("landing.css"), sel))
		self.assertTrue(en_html or en_css, "Los rasgos no se separan con «·»")


class IndiceDeLaPolitica(unittest.TestCase):
	RUTA = "politica-de-datos/index.html"

	def indice(self) -> str:
		texto = pagina(self.RUTA)
		m = re.search(r'class="resumen".*?</div>(.*?)<h2\b', texto, re.S)
		self.assertIsNotNone(m)
		zona = m.group(1)
		self.assertRegex(zona, r'href="#', "Bajo «En pocas palabras» no hay un índice con enlaces a las secciones")
		return zona

	# RN-4 · H-VIS-1 criterio 1.7 (M13, RN-4): índice con anclas que existen
	def test_indice_con_anclas_validas(self):
		zona, texto = self.indice(), pagina(self.RUTA)
		anclas = re.findall(r'href="#([^"]+)"', zona)
		self.assertGreaterEqual(len(anclas), 5, "El índice es demasiado corto")
		ids = set(re.findall(r'\bid="([^"]+)"', texto))
		self.assertEqual([a for a in anclas if a not in ids], [], "Hay anclas del índice sin destino")

	# RN-4 · H-VIS-1 criterio 1.7: llegan a «Tus derechos» y «Quién es responsable»
	def test_indice_llega_a_derechos_y_responsable(self):
		zona = re.sub(r"<[^>]+>", " ", self.indice())
		self.assertIn("Tus derechos", zona)
		self.assertIn("Quién es responsable", zona)

	# RN-4 · H-VIS-1 criterio 1.7: mismo componente que `.toc-mobile` (desplegable) y su CSS cargado en la política
	def test_indice_usa_el_componente_toc_mobile(self):
		texto = pagina(self.RUTA)
		self.assertIn("toc-mobile", self.indice(), "El índice no usa `.toc-mobile`")
		hojas = re.findall(r'<link rel="stylesheet" href="\.\./assets/css/([^"?]+)', texto)
		self.assertTrue(any(".toc-mobile" in css(h) for h in hojas), "Ninguna hoja de la política define `.toc-mobile`")


class MenuDeLaCabecera(unittest.TestCase):
	# RN-2 · H-VIS-1 criterio 1.8 (M14): ítems inactivos sin borde ni fondo
	def test_items_inactivos_son_texto(self):
		decl = " ".join(reglas_base(css("landing.css"), ".nav > ul a"))
		self.assertTrue(decl, "No hay regla `.nav > ul a`")
		self.assertNotRegex(decl, r"\bborder\s*:\s*1px solid|background\s*:\s*var\(--surface\)", f"Los ítems inactivos aún llevan borde o fondo: {decl}")

	# RN-2 · H-VIS-1 criterio 1.8: la pastilla aparece al pasar el mouse y en la página activa (lima)
	def test_pastilla_en_hover_y_en_activa(self):
		hoja = css("landing.css")
		hover = " ".join(reglas_base(hoja, ".nav > ul a:hover"))
		self.assertRegex(hover, r"background\s*:|border(-color)?\s*:", "El hover no dibuja la pastilla")
		self.assertIn("var(--accent)", " ".join(reglas_base(hoja, ".nav > ul a[aria-current]")))


if __name__ == "__main__":
	unittest.main()
