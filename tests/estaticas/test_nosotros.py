"""Página «Nosotros» (`/nosotros/`): estructura, textos aprobados, sin promesas, menú, pies y JSON-LD (H-NOS · RN-2, RN-3, RN-4, RN-5, RN-6, RN-7, RN-9).

Historia: specs/spec/historias/H-NOS-pagina-nosotros.md · textos: specs/textos/nosotros-2026-12-13.md · diseño:
specs/diseno/nosotros-2026-12-13.md (repo privado univia-landing-specs). Escenario propuesto para `contenido.feature`:
«la página Nosotros dice quiénes somos y lleva a la demo». Sin navegador: lee el HTML del repo.

Decisiones de la parada 1 (Joy, 2026-12-13) que fijan los textos: el bloque de equipo NO va; el soporte local dice
solo «soporte local» (sin «personas que entienden cómo se trabaja en Ecuador»); el 3.er paso es «Implementación»; el
botón de la banda es «Conversemos por WhatsApp».

H-PUL, OK de Joy 2026-12-21: el inicio y Nosotros muestran los mismos valores, en el mismo orden y con el mismo texto
(reemplaza el criterio 21 de H-NOS), y cambia el h2 de «Por qué existimos» (specs/textos/pulido-textos-2026-12-21.md).
"""

import html as _html
import json
import posixpath
import re
import subprocess
import sys
import unittest

from tests.estaticas import sitio

PAGINA = sitio.RAIZ / "nosotros" / "index.html"
BLOQUES = re.compile(r"<(style|script)\b[^>]*>.*?</\1>", re.S | re.I)
ETIQUETAS = re.compile(r"<[^>]+>")
CONTACTO = re.compile(r'<section\b[^>]*\bid="contacto".*?</section>', re.S)

TITULO = "Nosotros · Univia Tech · ERP para pymes en Ecuador"
H1 = "Tu empresa bajo control, sin complicaciones."
MISION = (
	"Empoderar a las organizaciones para que evolucionen y crezcan de manera sostenible, con ecosistemas tecnológicos "
	"integrados que convierten la gestión empresarial en una experiencia simple, confiable y estratégica."
)
PROPOSITO = (
	"Democratizar el control empresarial: eliminar el miedo y la complejidad tecnológica para que las empresas "
	"gestionen y crezcan con confianza."
)
# H-PUL, OK de Joy 2026-12-21: un solo orden y un solo texto para el inicio y Nosotros
VALORES = (
	("Simplicidad", "Hacemos fácil lo complejo, sin exigir conocimientos técnicos."),
	("Excelencia operativa", "Trabajamos con altos estándares, disciplina y foco en resultados."),
	("Compromiso", "Cumplimos lo que prometemos y asumimos responsabilidad total."),
)
PASOS = (
	("Diagnóstico", "Analizamos tu operación, tus procesos y tus objetivos para entender tu realidad y definir lo que tu negocio necesita de verdad."),
	("Planificación", "Diseñamos tu ERP y la hoja de ruta de implementación, alineando tecnología, prioridades y tu visión de crecimiento."),
	("Implementación", "Ponemos en marcha la solución, capacitamos a tu equipo y te acompañamos de forma continua para que lo uses bien y tu operación se mantenga estable."),
)
SOPORTE = "Soporte local y consultivo, antes, durante y después de la implementación."
AVISO = "(se abre en una pestaña nueva)"
H2_POR_QUE = "Los archivos sueltos no deberían sostener tu negocio."  # H-PUL, OK de Joy 2026-12-21


def valores_de(pagina_html: str, seccion: str) -> list[tuple[str, str]]:
	"""Los (título, texto) del bloque `.difs` de la sección `seccion`, en el orden en que se leen."""
	s = re.search(rf'<section\b[^>]*\bid="{seccion}".*?</section>', pagina_html, re.S)
	difs = s and re.search(r'<div class="difs">(.*?)\n\s*</div>\s*\n', s.group(0), re.S)
	if not difs:
		raise AssertionError(f"No hay bloque .difs en #{seccion}")
	return [(limpio(h), limpio(p)) for h, p in re.findall(r"<h3>(.*?)</h3>\s*<p>(.*?)</p>", difs.group(1), re.S)]


def contenido() -> str:
	"""El HTML de la página; si no existe, falla con una aserción (no con FileNotFoundError)."""
	if not PAGINA.exists():
		raise AssertionError("No existe nosotros/index.html (la página «Nosotros» aún no se construyó)")
	return PAGINA.read_text(encoding="utf-8")


def limpio(trozo: str) -> str:
	"""Texto visible: sin estilos ni scripts ni etiquetas, entidades resueltas y espacios colapsados."""
	t = _html.unescape(ETIQUETAS.sub(" ", BLOQUES.sub(" ", trozo))).replace("\xa0", " ")
	return re.sub(r"\s+", " ", t).strip()


def visible_sin_contacto(pagina_html: str) -> str:
	"""Todo el texto visible salvo `#contacto` (su formulario trae «Ciudad (opcional)», teléfono y otros datos a propósito)."""
	return limpio(CONTACTO.sub(" ", pagina_html))


def main_de(pagina_html: str) -> str:
	m = re.search(r"<main\b[^>]*>(.*?)</main>", pagina_html, re.S)
	if not m:
		raise AssertionError("La página no tiene <main>")
	return m.group(1)


def src_de_scripts(texto: str) -> list[str]:
	"""`src` de cada <script> sin la versión (`?v=`), en orden: lo que carga la página."""
	return [s.split("?")[0] for s in re.findall(r'<script\b[^>]*\bsrc="([^"]+)"', texto)]


def etiquetas(texto: str, nombre: str) -> list[str]:
	return re.findall(rf"<{nombre}\b[^>]*>", texto)


def meta(texto: str, nombre: str) -> str:
	m = re.search(rf'<meta\s+name="{nombre}"\s+content="([^"]*)"', texto)
	return _html.unescape(m.group(1)) if m else ""


def destino(camino_pagina: str, href: str) -> str:
	"""Ruta pública a la que apunta un `href` relativo escrito en la página `camino_pagina` (sin ancla ni barra final)."""
	href = href.split("#")[0].split("?")[0]
	if not href:
		return camino_pagina.rstrip("/") or "/"
	return posixpath.normpath(posixpath.join(camino_pagina, href)).rstrip("/") or "/"


class TestMetadatos(unittest.TestCase):
	# RN-7 · H-NOS criterio 1 · publicacion.feature «la copia de prueba nunca se indexa»
	def test_1_es_una_de_las_13_paginas(self):
		contenido()
		rutas = [sitio.ruta(p) for p in sitio.paginas()]
		self.assertEqual(len(rutas), 13, rutas)
		self.assertIn("/nosotros/", rutas)

	def test_1_idioma_noindex_un_solo_h1_titulo_y_descripcion(self):
		t = contenido()
		self.assertIn('<html lang="es-EC">', t)
		self.assertIn('<meta name="robots" content="noindex,nofollow">', t)
		self.assertEqual(len(re.findall(r"<h1\b", t)), 1, "Debe haber un solo h1")
		self.assertEqual(re.search(r"<title>(.*?)</title>", t, re.S).group(1).strip(), TITULO)
		descripcion = meta(t, "description")
		self.assertTrue(descripcion.startswith("Conoce a Univia Tech: por qué existimos, nuestra misión y valores"), descripcion)
		self.assertIn("Conversemos", descripcion)
		self.assertLessEqual(len(descripcion), 155, "La descripción pasa de 155 caracteres")

	def test_1_misma_hoja_y_mismos_scripts_que_plataforma(self):
		t = contenido()
		self.assertIn("../assets/css/landing.css", t)
		self.assertNotIn("blog.css", t, "La página usa solo landing.css")
		self.assertEqual(src_de_scripts(t), src_de_scripts(sitio.leer(sitio.RAIZ / "plataforma" / "index.html")))
		lead = [e for e in etiquetas(t, "script") if "lead.js" in e]
		self.assertEqual(len(lead), 1, "Debe cargar un solo lead.js")
		self.assertIn('data-canal="landing-univia"', lead[0])
		self.assertIn("https://qa.univiatech.com/", lead[0], "En el repo, lead.js es el del ERP de QA (el build lo cambia)")


class TestEstructura(unittest.TestCase):
	# H-NOS criterio 2 · PRD §1 · «la página Nosotros dice quiénes somos y lleva a la demo»
	def test_2_bloques_en_orden(self):
		t = contenido()
		main = main_de(t)
		marcas = [
			("migas", re.search(r'<nav class="crumbs-mini"[^>]*>.*?Inicio.*?/.*?Nosotros', main, re.S)),
			("h1", re.search(r"<h1\b", main)),
			("misión y valores", re.search(r"<h2[^>]*>\s*Lo que nos mueve\.\s*</h2>", main)),
			("cómo trabajamos", re.search(r"<h2[^>]*>\s*Te acompañamos de principio a fin\.\s*</h2>", main)),
			("banda", re.search(r'<section\b[^>]*class="[^"]*\bcta-band\b', main)),
			("contacto", re.search(r'<section\b[^>]*\bid="contacto"', main)),
			("agenda", re.search(r'\bid="agenda"', main)),
		]
		faltan = [n for n, m in marcas if not m]
		self.assertEqual(faltan, [], f"Faltan bloques en <main>: {faltan}")
		posiciones = [m.start() for _, m in marcas]
		self.assertEqual(posiciones, sorted(posiciones), f"Los bloques no van en el orden aprobado: {[n for n, _ in marcas]}")

	def test_2_un_h2_por_bloque_y_ni_equipo_ni_fotos_ni_fila_intermedia(self):
		t = contenido()
		main = main_de(t)
		self.assertEqual(len(re.findall(r'<section\b[^>]*class="[^"]*\bcta-band\b', main)), 1, "Debe haber una sola banda")
		banda = re.search(r'<section\b[^>]*class="[^"]*\bcta-band\b.*?</section>', main, re.S).group(0)
		self.assertEqual(len(re.findall(r"<h2\b", banda)), 1)
		for titulo in ("Lo que nos mueve.", "Te acompañamos de principio a fin."):
			self.assertEqual(len(re.findall(rf"<h2[^>]*>\s*{re.escape(titulo)}\s*</h2>", main)), 1, titulo)
		self.assertNotIn('id="equipo"', t)
		self.assertNotIn('class="equipo', t)
		self.assertNotIn("<img", main, "La página no lleva fotos de personas ni imágenes de equipo")
		self.assertNotIn('id="siguiente-paso"', t, "La fila de demo intermedia solo va si hay equipo (H-NOS-2)")
		self.assertNotIn("cta-fila", t)

	def test_2_la_agenda_va_en_la_misma_pagina(self):
		t = contenido()
		for ident in ("contacto", "agenda", "wa-val", "mail-val", "mail-link", "foot-contact"):
			self.assertIn(f'id="{ident}"', t, f"Falta #{ident} (landing.js lo necesita)")


class TestTextosAprobados(unittest.TestCase):
	# H-NOS criterio 3 · RN-2 · textos aprobados (specs/textos/nosotros-2026-12-13.md) con las decisiones de la parada 1
	def test_3_h1_y_migas(self):
		main = main_de(contenido())
		self.assertEqual(limpio(re.search(r"<h1\b[^>]*>(.*?)</h1>", main, re.S).group(1)), H1)
		migas = limpio(re.search(r'<nav class="crumbs-mini"[^>]*>(.*?)</nav>', main, re.S).group(1))
		self.assertEqual(migas, "Inicio / Nosotros")
		self.assertIn('aria-current="page"', re.search(r'<nav class="crumbs-mini"[^>]*>.*?</nav>', main, re.S).group(0))

	def test_3_por_que_existimos(self):
		texto = limpio(main_de(contenido()))
		for frase in (
			"Por qué existimos",
			H2_POR_QUE,  # H-PUL, OK de Joy 2026-12-21 (antes: «Tu empresa no debería depender de archivos sueltos.»)
			"Muchas pymes llevan la contabilidad en un programa, el inventario en Excel y las ventas en otro lado.",
			"Univia Tech reúne finanzas, operaciones y gestión comercial en un solo sistema",
		):
			self.assertIn(frase, texto)

	# RN-2 · H-PUL criterio 6 (sin issue) · contenido.feature «la página Nosotros dice quiénes somos y lleva a la demo»
	def test_hpul_6_el_h2_de_por_que_existimos_no_repite_tu_empresa(self):
		main = main_de(contenido())
		seccion = re.search(r'<section\b[^>]*\bid="por-que-existimos".*?</section>', main, re.S).group(0)
		h2 = limpio(re.search(r"<h2\b[^>]*>(.*?)</h2>", seccion, re.S).group(1))
		h1 = limpio(re.search(r"<h1\b[^>]*>(.*?)</h1>", main, re.S).group(1))
		self.assertEqual(h1, H1, "El h1 no cambia")
		self.assertEqual(h2, H2_POR_QUE)
		self.assertFalse(h2.startswith("Tu empresa"), h2)

	# RN-2 · H-PUL criterio 5 (sin issue)
	def test_hpul_5_inicio_y_nosotros_muestran_los_mismos_valores(self):
		inicio = valores_de(sitio.leer(sitio.RAIZ / "index.html"), "nosotros")
		nosotros = valores_de(contenido(), "mision")
		self.assertEqual(nosotros, list(VALORES), "Valores de /nosotros/")
		self.assertEqual(inicio, list(VALORES), "Valores del inicio (#nosotros)")

	def test_3_mision_proposito_y_valores(self):
		texto = limpio(main_de(contenido()))
		for frase in ("Nuestra misión", MISION, "Nuestro propósito", PROPOSITO):
			self.assertIn(frase, texto)
		posiciones = []
		for titulo, frase in VALORES:
			self.assertIn(f"{titulo} {frase}", texto, f"Falta el valor «{titulo}» con su texto")
			posiciones.append(texto.index(titulo + " " + frase))
		self.assertEqual(posiciones, sorted(posiciones), "Los valores van en el orden de la V5: Simplicidad, Excelencia operativa, Compromiso")

	def test_3_como_trabajamos_tres_pasos_y_soporte_local(self):
		main = main_de(contenido())
		texto = limpio(main)
		for frase in ("Cómo trabajamos", "Nuestra implementación es consultiva: antes de configurar nada, entendemos cómo trabaja tu empresa."):
			self.assertIn(frase, texto)
		pasos = re.findall(r'<li\b[^>]*class="[^"]*\bstep\b[^"]*"[^>]*>(.*?)</li>', main, re.S)
		self.assertEqual(len(pasos), 3, "Debe haber 3 pasos (li.step)")
		for paso, (titulo, frase) in zip(pasos, PASOS):
			t = limpio(paso)
			self.assertIn(titulo, t)
			self.assertIn(frase, t)
		self.assertIn(SOPORTE, texto)
		for prohibida in ("Hablas con personas", "personas que entienden", "cómo se trabaja en Ecuador"):
			self.assertNotIn(prohibida, texto, "Decisión de la parada 1: solo «soporte local»")
		self.assertRegex(main, r'<a\b[^>]*href="\.\./planes/"[^>]*>\s*Ver los planes\s*</a>')

	def test_3_banda_conversemos_con_el_texto_aprobado(self):
		main = main_de(contenido())
		banda = re.search(r'<section\b[^>]*class="[^"]*\bcta-band\b.*?</section>', main, re.S)
		self.assertTrue(banda, "No hay banda .cta-band")
		texto = limpio(banda.group(0))
		for frase in ("Conversemos.", "Cuéntanos cómo llevas hoy tu empresa y vemos juntos cómo ponerla bajo control."):
			self.assertIn(frase, texto)

	def test_3_el_inicio_enlaza_a_nosotros_y_su_seccion(self):
		t = sitio.leer(sitio.RAIZ / "index.html")
		seccion = re.search(r'<section\b[^>]*\bid="nosotros".*?</section>', t, re.S).group(0)
		texto = limpio(seccion)
		# H-PUL, OK de Joy 2026-12-21: reemplaza el criterio 21 de H-NOS; los valores van como en /nosotros/
		# (Simplicidad, Excelencia operativa, Compromiso). El resto de la sección y el enlace no cambian.
		for frase in (
			"Una empresa ecuatoriana que democratiza el control empresarial.",
			"Eliminamos el miedo y la complejidad tecnológica para que las empresas gestionen y crezcan con confianza.",
			"Simplicidad Hacemos fácil lo complejo, sin exigir conocimientos técnicos.",
			"Excelencia operativa Trabajamos con altos estándares, disciplina y foco en resultados.",
			"Compromiso Cumplimos lo que prometemos y asumimos responsabilidad total.",
		):
			self.assertIn(frase, texto)
		self.assertLess(texto.index("Simplicidad"), texto.index("Excelencia operativa"))
		self.assertLess(texto.index("Excelencia operativa"), texto.index("Compromiso"))
		enlaces = re.findall(r'<a\b[^>]*href="([^"]*)"[^>]*>(.*?)</a>', seccion, re.S)
		con_texto = [(h, limpio(x)) for h, x in enlaces if limpio(x) == "Conoce más sobre nosotros"]
		self.assertEqual(con_texto, [("nosotros/", "Conoce más sobre nosotros")], "El inicio debe enlazar «Conoce más sobre nosotros» → nosotros/")


class TestBandaYWhatsApp(unittest.TestCase):
	# H-NOS criterio 7 · whatsapp.feature «los enlaces de WhatsApp avisan que abren otra pestaña» · CU-2
	def banda(self) -> str:
		m = re.search(r'<section\b[^>]*class="[^"]*\bcta-band\b.*?</section>', main_de(contenido()), re.S)
		self.assertTrue(m, "No hay banda .cta-band")
		return m.group(0)

	def test_7_boton_principal_de_whatsapp_con_aviso(self):
		enlaces = re.findall(r"(<a\b[^>]*>)(.*?)</a>", self.banda(), re.S)
		wa = [(e, c) for e, c in enlaces if re.search(r'class="[^"]*\bjs-wa\b', e)]
		self.assertEqual(len(wa), 1, "La banda debe tener un solo enlace de WhatsApp (.js-wa)")
		etiqueta, interior = wa[0]
		self.assertRegex(etiqueta, r'class="[^"]*\bbtn-primary\b')
		self.assertIn('target="_blank"', etiqueta)
		self.assertIn("noopener", etiqueta)
		self.assertTrue(limpio(interior).startswith("Conversemos por WhatsApp"), limpio(interior))
		self.assertRegex(interior, r'<span class="sr-only">\s*' + re.escape(AVISO) + r"\s*</span>")

	def test_7_boton_secundario_agenda_tu_demo_va_a_la_agenda_de_la_pagina(self):
		enlaces = re.findall(r"(<a\b[^>]*>)(.*?)</a>", self.banda(), re.S)
		demo = [e for e, c in enlaces if limpio(c) == "Agenda tu demo"]
		self.assertEqual(len(demo), 1, "La banda debe tener «Agenda tu demo»")
		self.assertIn('href="#agenda"', demo[0])
		self.assertRegex(demo[0], r'class="[^"]*\bbtn-ghost\b')

	# H-NOS criterios 6 y 9 · el intro: demo primaria y WhatsApp secundario
	def test_6_intro_con_agenda_primero_y_whatsapp_despues(self):
		main = main_de(contenido())
		intro = re.search(r'<section\b[^>]*class="[^"]*\bpage-intro\b.*?</section>', main, re.S)
		self.assertTrue(intro, "No hay section.page-intro")
		enlaces = re.findall(r"(<a\b[^>]*>)(.*?)</a>", intro.group(0), re.S)
		botones = [(e, limpio(c)) for e, c in enlaces if re.search(r'class="[^"]*\bbtn\b', e)]
		self.assertEqual([t for _, t in botones][:2], ["Agenda tu demo", "Escríbenos por WhatsApp " + AVISO])
		self.assertIn("btn-primary", botones[0][0])
		self.assertIn('href="#agenda"', botones[0][0])
		self.assertRegex(botones[1][0], r'class="[^"]*\bbtn-ghost\b[^"]*\bjs-wa\b|class="[^"]*\bjs-wa\b[^"]*\bbtn-ghost\b')
		self.assertIn('target="_blank"', botones[1][0])


class TestSinMarcadoresNiPromesas(unittest.TestCase):
	# H-NOS criterio 4 · «nada de marcadores» (nota del redactor: la página no se publica con [PENDIENTE: …])
	def test_4_sin_marcadores(self):
		t = contenido()
		publicado = BLOQUES.sub(lambda m: m.group(0) if "ld+json" in m.group(0) else " ", t)
		# H-RED (OK de Joy, 2026-12-22): los «[» de las listas del JSON-LD (sameAs) no son marcadores
		sin_listas_json = BLOQUES.sub(lambda m: " " if "ld+json" in m.group(0) else m.group(0), publicado)
		for marcador in ("PENDIENTE", "Nombre Apellido", "Lorem", "Próximamente"):
			self.assertNotIn(marcador, publicado, f"Marcador «{marcador}» en el HTML publicado")
		self.assertNotIn("[", sin_listas_json, "Marcador «[» en el HTML publicado")

	# H-NOS criterio 5 · precios.feature «no se promete lo que no está decidido» · RN-2, RN-3, RN-9
	def test_5_sin_cifras_clientes_ni_datos_legales_en_el_texto_visible(self):
		t = contenido()
		visible = visible_sin_contacto(t)
		simples = (
			"%", "$", "ERPNext", "Frappe", "tecnología abierta", "cualquier negocio", "entornos complejos", "garantiza",
			"RUC", "razón social", "Razón social", "años de experiencia", "oficina",
		)
		for s in simples:
			self.assertNotIn(s, visible, f"Texto prohibido en la página: «{s}»")
		for patron in (
			r"v[aá]lid[oa]s? hasta",
			r"\b\d+\s*(clientes|empresas|pymes|usuarios|proyectos|implementaciones)\b",
			r"\bm[aá]s de \d+",
			r"\b(ciudad|sede)\b",
			r"\b(Quito|Guayaquil|Cuenca)\b",
			r"\bdesde (el )?(19|20)\d\d\b",
			r"\b\d+\s*años\b",
		):
			self.assertIsNone(re.search(patron, visible, re.I), f"Texto prohibido en la página (patrón {patron})")

	def test_5_ni_el_json_ld_menciona_cifras_o_datos_legales(self):
		contenido()
		bloques = json.dumps(sitio.json_ld(PAGINA), ensure_ascii=False)
		for s in ("%", "$", "ERPNext", "Frappe", "RUC", "razón social", "garantiza", "años de experiencia"):
			self.assertNotIn(s, bloques, f"JSON-LD con «{s}»")


class TestFormularioYPolitica(unittest.TestCase):
	# H-NOS criterio 11 · cookies_y_medicion.feature «todo formulario enlaza la política de datos» · RN-4
	def test_11_formulario_con_casilla_y_enlace_a_la_politica(self):
		t = contenido()
		contacto = CONTACTO.search(t)
		self.assertTrue(contacto, "No hay section#contacto")
		c = contacto.group(0)
		self.assertRegex(c, r'<input\b[^>]*\bid="f-consent"[^>]*type="checkbox"|<input\b[^>]*type="checkbox"[^>]*\bid="f-consent"')
		self.assertRegex(c, r'<a\b[^>]*href="\.\./politica-de-datos/"')
		self.assertIn("Política de protección de datos", limpio(c))

	# H-NOS criterio 1 · RN-4 · sin etiquetas de medición escritas en la página (solo seguimiento.js, con consentimiento)
	def test_1_sin_etiquetas_de_medicion_en_la_pagina(self):
		t = contenido()
		for s in ("googletagmanager", "gtag(", "fbq(", "lintrk", "connect.facebook.net", "snap.licdn.com"):
			self.assertNotIn(s, t, f"La página escribe una etiqueta de medición: {s}")


class TestJsonLd(unittest.TestCase):
	# H-NOS criterio 17 · RN-6 · AboutPage con la Organization del inicio, sin datos legales ni personas
	def organizacion_del_inicio(self) -> dict:
		for bloque in sitio.json_ld(sitio.RAIZ / "index.html"):
			for nodo in bloque.get("@graph", [bloque]):
				if nodo.get("@type") == "Organization":
					return nodo
		raise AssertionError("El inicio no tiene Organization")

	def test_17_about_page_con_organization_coherente(self):
		contenido()
		bloques = sitio.json_ld(PAGINA)
		self.assertEqual(len(bloques), 1, "Debe haber un bloque JSON-LD")
		ld = bloques[0]
		self.assertEqual(ld.get("@type"), "AboutPage")
		org = ld.get("mainEntity", {})
		self.assertEqual(org.get("@type"), "Organization")
		inicio = self.organizacion_del_inicio()
		for campo in ("name", "url", "logo"):
			self.assertEqual(org.get(campo), inicio[campo], f"Organization.{campo} no coincide con el inicio")

	def test_17_sin_datos_legales_ni_personas(self):
		contenido()
		crudo = json.dumps(sitio.json_ld(PAGINA))
		# H-RED (OK de Joy, 2026-12-22): `sameAs` con las redes de Univia Tech ya se permite
		for prohibido in ("legalName", "taxID", "address", "founder", "employee", "Person"):
			self.assertNotIn(prohibido, crudo, f"El JSON-LD de Nosotros no debe tener {prohibido}")


NOMBRES_DE_MENU = ("Plataforma", "Nosotros", "Planes", "Blog")


def listas_de_menu(texto: str) -> list[str]:
	"""Los dos `<ul>` del menú: el de la cabecera (escritorio) y el del menú móvil."""
	cabecera = re.search(r'<header class="top">.*?</header>', texto, re.S).group(0)
	escritorio = re.search(r'<div class="wrap nav">.*?<ul>(.*?)</ul>', cabecera, re.S).group(1)
	movil = re.search(r'<nav class="mobile-menu".*?<ul>(.*?)</ul>', cabecera, re.S).group(1)
	return [escritorio, movil]


class TestMenu(unittest.TestCase):
	# H-NOS criterio 18 · «Nosotros» en el 2.º lugar del menú de las 13 páginas, en lugar de «Cómo trabajamos»
	def test_18_nosotros_es_el_segundo_item_en_cabecera_y_menu_movil(self):
		contenido()
		for pagina in sitio.paginas():
			camino = sitio.ruta(pagina)
			for donde, lista in zip(("cabecera", "menú móvil"), listas_de_menu(sitio.leer(pagina))):
				with self.subTest(pagina=camino, menu=donde):
					items = re.findall(r"<li>\s*<a\b([^>]*)>(.*?)</a>\s*</li>", lista, re.S)
					self.assertGreaterEqual(len(items), 2)
					atributos, texto = items[1]
					self.assertEqual(limpio(texto), "Nosotros", "El 2.º ítem del menú debe ser «Nosotros»")
					href = re.search(r'href="([^"]*)"', atributos).group(1)
					self.assertFalse(href.startswith(("/", "http")), f"Ruta no relativa: {href}")
					self.assertEqual(destino(camino, href), "/nosotros")
					self.assertNotIn("Cómo trabajamos", limpio(lista), "Ningún enlace del menú dice «Cómo trabajamos»")

	# H-NOS criterio 18 · aria-current="page" solo en /nosotros/
	def test_18_aria_current_solo_en_nosotros(self):
		contenido()
		for pagina in sitio.paginas():
			camino = sitio.ruta(pagina)
			for donde, lista in zip(("cabecera", "menú móvil"), listas_de_menu(sitio.leer(pagina))):
				with self.subTest(pagina=camino, menu=donde):
					items = re.findall(r"<li>\s*<a\b([^>]*)>(.*?)</a>\s*</li>", lista, re.S)
					atributos = items[1][0]
					if camino == "/nosotros/":
						self.assertIn('aria-current="page"', atributos)
					else:
						self.assertNotIn("aria-current", atributos)


class TestPies(unittest.TestCase):
	# H-NOS criterio 20 · enlace «Nosotros» en el pie de las 13 páginas
	def test_20_enlace_nosotros_en_todos_los_pies(self):
		contenido()
		for pagina in sitio.paginas():
			camino = sitio.ruta(pagina)
			with self.subTest(pagina=camino):
				pie = re.search(r"<footer>.*?</footer>", sitio.leer(pagina), re.S).group(0)
				enlaces = [(h, limpio(x)) for h, x in re.findall(r'<a\b[^>]*href="([^"]*)"[^>]*>(.*?)</a>', pie, re.S)]
				nosotros = [h for h, x in enlaces if x == "Nosotros"]
				self.assertEqual(len(nosotros), 1, f"El pie debe tener un enlace «Nosotros»: {enlaces}")
				self.assertEqual(destino(camino, nosotros[0]), "/nosotros")

	# H-NOS criterio 20 · en inicio, planes, plataforma y nosotros va dentro de la línea de enlaces del pie
	def test_20_en_la_linea_de_enlaces_de_inicio_planes_plataforma_y_nosotros(self):
		contenido()
		for camino in ("/", "/planes/", "/plataforma/", "/nosotros/"):
			pagina = next(p for p in sitio.paginas() if sitio.ruta(p) == camino)
			with self.subTest(pagina=camino):
				pie = re.search(r"<footer>.*?</footer>", sitio.leer(pagina), re.S).group(0)
				linea = next(
					(l for l in re.findall(r"<span>(.*?)</span>", pie, re.S) if re.search(r'href="[^"]*blog/"', l)), None
				)
				self.assertIsNotNone(linea, "No se encontró la línea de enlaces del pie (la que tiene «Blog»)")
				self.assertIn("Nosotros", limpio(linea), "«Nosotros» debe ir dentro de la línea de enlaces del pie")

	# H-NOS criterio 20 · en blog, artículos y política: una línea nueva solo con «Nosotros»
	def test_20_en_blog_articulos_y_politica_es_una_linea_nueva(self):
		contenido()
		for pagina in sitio.paginas():
			camino = sitio.ruta(pagina)
			if camino in ("/", "/planes/", "/plataforma/", "/nosotros/"):
				continue
			with self.subTest(pagina=camino):
				pie = re.search(r"<footer>.*?</footer>", sitio.leer(pagina), re.S).group(0)
				lineas = [l for l in re.findall(r"<span>(.*?)</span>", pie, re.S) if "Nosotros" in limpio(l)]
				self.assertEqual(len(lineas), 1, "El pie debe tener una línea con «Nosotros»")


class TestVerificarSitio(unittest.TestCase):
	# H-NOS criterio 22 · publicacion.feature «un enlace roto bloquea el PR»: con la página, sin enlaces rotos
	def test_22_verificar_sitio_pasa_con_nosotros(self):
		contenido()
		proceso = subprocess.run(
			[sys.executable, str(sitio.RAIZ / "scripts" / "verificar_sitio.py")],
			cwd=sitio.RAIZ, capture_output=True, text=True, encoding="utf-8",
		)
		salida = proceso.stdout + proceso.stderr
		self.assertEqual(proceso.returncode, 0, salida[-2000:])
		self.assertNotIn("nosotros/index.html: ", "\n".join(l for l in salida.splitlines() if l.startswith("ERROR")))



class TestBandaCopiadaIgual(unittest.TestCase):
	"""H-NOS · criterio 25 (Joy, 2026-12-13): `.cta-band` vive copiada en landing.css y blog.css (el blog no carga
	landing.css, como pasa con `.wa-float`). Las dos copias deben ser iguales."""

	@staticmethod
	def reglas(nombre: str) -> set[str]:
		css = re.sub(r"/\*.*?\*/", "", (sitio.RAIZ / "assets" / "css" / nombre).read_text(encoding="utf-8"), flags=re.S)
		reglas = set()
		for sel, cuerpo in re.findall(r"([^{}]*\.cta-band[^{}]*)\{([^{}]*)\}", css):
			reglas.add(re.sub(r"\s+", " ", sel.strip().split("{")[-1]) + "{" + re.sub(r"\s+", "", cuerpo) + "}")
		return reglas

	def test_25_las_copias_de_cta_band_son_iguales(self):
		landing, blog = self.reglas("landing.css"), self.reglas("blog.css")
		self.assertTrue(landing, "No hay reglas `.cta-band` en landing.css")
		self.assertEqual(landing, blog, "`.cta-band` difiere entre landing.css y blog.css: cambia las dos copias")


if __name__ == "__main__":
	unittest.main()
