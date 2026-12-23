"""Univia One incluye los módulos por industria (H-116, univia-landing#116, y H-V5 · RN-1, RN-2, RN-3, RN-9).

Historia: specs/spec/historias/H-116-one-verticales.md · textos aprobados por Joffre: specs/textos/h116-one-industrias.md
(repo privado univia-landing-specs).
# [H-V5] Los textos y selectores pasan a «incluidos» (superada H-116, decisión de Joy 2026-12-09): historia
specs/spec/historias/H-V5-modulos-incluidos.md, criterios 3, 6, 7, 9 y 10; textos de «Propuesta de la sesión principal» (1 a 5). Escenarios: precios.feature «One nombra los módulos por industria desde PLANES»,
«no se nombran industrias fuera de la lista» y «no se promete lo que no está decidido».
Lo que se ve a tamaño real (tarjeta, tabla, rejilla de /plataforma/) está en tests/navegador.
"""

import json
import re
import unittest

from tests.estaticas import sitio
from tests.estaticas.test_modulos import INDUSTRIAS, lista_en_planes
from tests.estaticas.test_promesas import ETIQUETAS

TITULO = "Módulos por industria incluidos"
CIERRE = "¿Tu sector es otro? Lo revisamos en la demo."
ETIQUETA_PLATAFORMA = "One"
NOTA_PLATAFORMA = "Incluidos en One. ¿Tu sector es otro? Lo revisamos en la demo."
EMPRESAS = "Módulos por industria: educación, cursos en línea y academias, salud y restaurantes"
EN_CAMINO = re.compile(r"pr[oó]ximamente|sin costo extra|llega a (next|one)|en camino", re.I)
PREGUNTA = "¿Qué plan me conviene?"
FAQ_ONE = ("<strong>One</strong> añade proyectos e integraciones e incluye módulos por industria: "
	"educación, cursos en línea y academias, salud y restaurantes.")
FAQ_COMPLETA = (
	"<strong>Start</strong> sirve si quieres ordenar lo básico: contabilidad, facturación, ATS, compras, ventas e inventario. "
	"<strong>Smart</strong> suma activos fijos, gestión de clientes, WhatsApp integrado al CRM y tableros de BI. "
	"<strong>Next</strong> agrega punto de venta, manufactura, portal de clientes y proveedores, tickets de soporte, "
	"recursos humanos y nómina. " + FAQ_ONE + " Si tienes dudas, en la demo te decimos cuál se ajusta a tu operación."
)

# Palabras que delatan una industria nombrada (criterio 4) y las que no pueden aparecer en ningún lado (criterio 4)
INDUSTRIA = re.compile(r"educaci[oó]n|colegios?|institutos?|academias?|cursos en l[ií]nea|cl[ií]nicas?|consultorios?|\bsalud\b|restaurantes?", re.I)
NO_ENTRAN = re.compile(r"hoteles?\b|hospital|agricultur|\bagro\b|\bong\b|sin fines de lucro|pr[eé]stamos?\b|microfinanz|"
	r"inmobiliari|arriendo|gimnasio|construcci[oó]n|\bflota\b|\bflotas\b", re.I)
# Junto a las industrias (criterio 5): cifras, plazos, fechas, precio y promesas de resultado
SIN_PROMESAS = re.compile(r"\d|\$|\bd[ií]as?\b|\bsemanas?\b|\bmes(es)?\b|demo day|inmediat|\blist[oa]s?\b|certificad|garantiz|"
	r"todas las industrias|\by m[aá]s\b", re.I)

# Ajustado con OK de Joy (2026-12-21, H-VIS-4): el h3 de cada módulo lleva su ícono SVG delante del nombre
ARTICULO_INDUSTRIA = re.compile(r'<article class="mod"><h3>(?:<svg\b(?:(?!</svg>).)*</svg>)?Por industria</h3>.*?</article>', re.S)
EMPRESAS_BLOQUE = re.compile(r'<article class="perfil" id="empresas">(.*?)</article>', re.S)


def industrias_de_planes() -> list[str]:
	return lista_en_planes("industrias")["one"]


def nombres() -> list[str]:
	"""«educación», «cursos en línea y academias», «salud», «restaurantes»: cada industria de PLANES sin su descripción."""
	return [i.split(":")[0].lower() for i in industrias_de_planes()]


def html(camino: str) -> str:
	return sitio.leer(sitio.RAIZ / camino)


def plano(fragmento: str) -> str:
	return " ".join(ETIQUETAS.sub(" ", fragmento).split())


def faq_html() -> str:
	m = re.search(rf"<details><summary>{re.escape(PREGUNTA)}</summary><p>(.*?)</p></details>", html("index.html"), re.S)
	assert m, f"No está la pregunta «{PREGUNTA}» en el HTML del inicio"
	return m.group(1)


def faq_ld() -> str:
	faq = next(b for b in sitio.json_ld(sitio.RAIZ / "index.html") if b.get("@type") == "FAQPage")
	return next(q["acceptedAnswer"]["text"] for q in faq["mainEntity"] if q["name"] == PREGUNTA)


def sin_lugares_permitidos(camino: str) -> str:
	"""El contenido de la página sin los lugares donde las industrias sí pueden aparecer (criterio 4)."""
	h = html(camino)
	# [H-156] La tarjeta de One y su celda de la tabla, escritas desde PLANES
	escritas = {"index.html": (("plans", "industrias"),), "planes/index.html": (("plans", "industrias"), ("plan-table", "ind-lista"))}
	for bloque, clase in escritas.get(camino, ()):
		inicio, fin = sitio.interior(h, bloque)
		h = h[:inicio] + re.sub(rf'<ul class="{clase}">.*?</ul>', " ", h[inicio:fin], flags=re.S) + h[fin:]
	if camino == "index.html":
		h = re.sub(rf"<details><summary>{re.escape(PREGUNTA)}</summary>.*?</details>", " ", h, flags=re.S)
		bloques = sitio.json_ld(sitio.RAIZ / "index.html")
		for b in bloques:
			if b.get("@type") == "FAQPage":
				b["mainEntity"] = [q for q in b["mainEntity"] if q["name"] != PREGUNTA]
		h = sitio.JSON_LD.sub(" ", h) + " " + json.dumps(bloques, ensure_ascii=False)
	elif camino == "plataforma/index.html":
		h = ARTICULO_INDUSTRIA.sub(" ", h)
		h = re.sub(r"<li[^>]*>\s*Módulos por industria:.*?</li>", " ", h, flags=re.S)
	return h


class UnaSolaFuente(unittest.TestCase):
	# H-116 criterio 1 · ADR 0003: las 4 industrias se escriben una vez, en PLANES
	def test_one_declara_las_cuatro(self):
		self.assertEqual(industrias_de_planes(), INDUSTRIAS["one"])

	# [H-V5] Cambia (superada H-116 criterio 8, decisión de Joy 2026-12-09) · criterio 3 · texto de la propuesta aprobada (sin «tu/su industria»)
	def test_para_de_one(self):
		self.assertRegex(sitio.landing_js(), r"para:'Empresas grandes con más usuarios, más acompañamiento y módulos por industria\.'")

	# [H-V5] Cambia (superada H-116 criterio 2): el subtítulo y el cierre se escriben en landing.js, junto a la tarjeta
	def test_titulo_y_cierre_en_landing_js(self):
		js = sitio.landing_js()
		self.assertIn(f"'{TITULO}'", js)
		self.assertIn(f"'{CIERRE}'", js)

	# H-116 criterio 3 · la fila de la tabla va al final y sale de PLANES
	def test_fila_de_la_tabla_al_final(self):
		js = sitio.landing_js()
		self.assertIn("'Módulos por industria'", js)
		self.assertGreater(js.index("'Módulos por industria'"), js.index("'Total anual con descuento"))
		self.assertIn("'Incluidos'", js)  # [H-V5] la celda de One empieza por «Incluidos» (propuesta aprobada, punto 3)
		self.assertRegex(js, r"\.industrias\b", "La fila o la tarjeta no leen `industrias` de PLANES")


class IndustriasSoloEnSusLugares(unittest.TestCase):
	# H-116 criterio 4 · RN-2: ninguna industria fuera de la lista (ni hoteles, hospitales, agricultura…)
	def test_no_entran_otras_industrias(self):
		malos = []
		fuentes = [(sitio.ruta(p), sitio.leer(p)) for p in sitio.paginas()]
		fuentes.append(("landing.js", sitio.landing_js()))
		for donde, contenido in fuentes:
			malos += [f"{donde}: «{m.group(0)}»" for m in NO_ENTRAN.finditer(contenido)]
		self.assertEqual(malos, [])

	# H-116 criterio 4 · las industrias solo en la tarjeta de One, la tabla, /plataforma/ y la FAQ «¿Qué plan me conviene?»
	def test_solo_en_los_lugares_permitidos(self):
		malos = []
		for p in sitio.paginas():
			camino = p.relative_to(sitio.RAIZ).as_posix()
			malos += [f"{sitio.ruta(p)}: «{m.group(0)}»" for m in INDUSTRIA.finditer(sin_lugares_permitidos(camino))]
		js = re.sub(r"\bindustrias:\[.*?\]", " ", sitio.landing_js(), flags=re.S)
		malos += [f"landing.js: «{m.group(0)}»" for m in INDUSTRIA.finditer(js)]
		self.assertEqual(malos, [])

	# H-V5 criterio 9 · y sí están en esos lugares: la tarjeta «Por industria», #empresas y la FAQ
	def test_estan_en_la_plataforma_y_la_faq(self):
		self.assertRegex(html("plataforma/index.html"), ARTICULO_INDUSTRIA)
		self.assertIn(EMPRESAS, plano(EMPRESAS_BLOQUE.search(html("plataforma/index.html")).group(1)))
		self.assertIn(FAQ_ONE, faq_html())


class SinPromesasJuntoALasIndustrias(unittest.TestCase):
	# H-116 criterio 5 · RN-2 · RN-3 · RN-9: ni cifras, ni plazos, ni «listo», ni precio junto a la lista
	def lugares(self) -> dict[str, str]:
		js = sitio.landing_js()
		arreglo = re.search(r"\bindustrias:\[(.*?)\]", js, re.S)
		plataforma = html("plataforma/index.html")
		tarjeta = ARTICULO_INDUSTRIA.search(plataforma)
		empresas = re.search(r"<li[^>]*>\s*(Módulos por industria:.*?)</li>", plataforma, re.S)
		self.assertIsNotNone(arreglo, "One no declara `industrias` en PLANES")
		self.assertIsNotNone(tarjeta, "Falta la tarjeta «Por industria» en /plataforma/")
		self.assertIsNotNone(empresas, "Falta la línea de módulos por industria en #empresas")
		return {"PLANES": arreglo.group(1), "título y cierre": f"{TITULO} {CIERRE}", "tarjeta de /plataforma/": plano(tarjeta.group(0)),
			"#empresas": plano(empresas.group(1)), "FAQ (HTML)": plano(faq_html()), "FAQ (JSON-LD)": faq_ld()}

	def test_sin_cifras_plazos_ni_promesas(self):
		malos = []
		for donde, texto in self.lugares().items():
			malos += [f"{donde}: «{m.group(0)}»" for m in SIN_PROMESAS.finditer(texto)]
		self.assertEqual(malos, [])


class PreguntaQuePlanMeConviene(unittest.TestCase):
	# H-116 criterio 6 · el texto aprobado de la respuesta (HTML)
	def test_respuesta_aprobada(self):
		self.assertEqual(" ".join(faq_html().split()), FAQ_COMPLETA)

	# H-116 criterio 6 · el HTML y el JSON-LD dicen lo mismo (precios.feature · contenido.feature)
	def test_html_y_json_ld_coinciden(self):
		self.assertEqual(plano(faq_html()), faq_ld())

	# [H-V5] Cambia (superada H-116 criterio 6) · criterio 6: la respuesta nombra las industrias de PLANES como incluidas en One
	# y RR. HH. y nómina como parte de Next, sin «próximamente»
	def test_nombra_las_industrias_de_planes(self):
		texto = faq_ld().lower()
		for nombre in nombres():
			self.assertIn(nombre, texto)
		self.assertRegex(texto, r"one añade[^.]*incluye módulos por industria")
		self.assertRegex(texto, r"next agrega[^.]*recursos humanos y nómina")
		self.assertIsNone(EN_CAMINO.search(texto))
		self.assertIsNone(EN_CAMINO.search(faq_html()))

	# H-116 criterio 6 · H-68B: «¿Qué es Univia Tech…?» sigue sin sectores
	def test_que_es_univia_sin_sectores(self):
		m = re.search(r"<summary>¿Qué es Univia Tech y para qué tipo de empresa sirve\?</summary><p>(.*?)</p>", html("index.html"))
		self.assertIsNotNone(m)
		self.assertIsNone(INDUSTRIA.search(m.group(1)))


class Plataforma(unittest.TestCase):
	def tarjeta(self) -> str:
		m = ARTICULO_INDUSTRIA.search(html("plataforma/index.html"))
		self.assertIsNotNone(m, "Falta la tarjeta «Por industria» (article.mod, sin `mod-pronto`) en /plataforma/")
		return m.group(0)

	# [H-V5] Cambia (superada H-116 criterio 7) · criterio 7: cada industria de PLANES con la etiqueta «One» sin clase, en el mismo orden, y la nota aprobada
	def test_tarjeta_por_industria(self):
		t = self.tarjeta()
		self.assertRegex(t, rf"<p[^>]*>{re.escape(NOTA_PLATAFORMA)}</p>")
		items = re.findall(r"<li>(.*?)</li>", t, re.S)
		self.assertEqual(items, [f"{i} <i>{ETIQUETA_PLATAFORMA}</i>" for i in industrias_de_planes()])

	# H-116 criterio 7 · es la sexta y última tarjeta de la rejilla, después de «Datos e integraciones» (no cambia)
	def test_ultima_de_la_rejilla(self):
		mods = re.search(r'<div class="mods">(.*?)\n      </div>', html("plataforma/index.html"), re.S).group(1)
		# Ajustado con OK de Joy (2026-12-21, H-VIS-4): el h3 de cada módulo lleva su ícono SVG delante del nombre
		tarjetas = re.findall(r"<article class=\"mod[^\"]*\"><h3>(?:<svg\b(?:(?!</svg>).)*</svg>)?(.*?)</h3>", mods)
		self.assertEqual(tarjetas, ["Finanzas", "Operaciones", "Comercial", "Personas", "Datos e integraciones", "Por industria"])

	# [H-V5] Cambia (superada H-116 criterio 7) · criterio 7: la línea de #empresas sigue al final de la lista, sin clase y con el texto aprobado
	def test_linea_de_empresas(self):
		bloque = EMPRESAS_BLOQUE.search(html("plataforma/index.html")).group(1)
		items = re.findall(r'<li( class="[^"]*")?>\s*(.*?)</li>', bloque, re.S)
		self.assertEqual(len(items), 4, "La lista de #empresas debe tener 3 líneas de hoy y la de industrias")
		self.assertEqual(items[-1], ("", EMPRESAS))
		self.assertEqual([t for _, t in items[:3]], ["Gestión de proyectos", "Integraciones por API REST", "Webhooks y datos en tiempo real"])

	# [H-V5] Se invierte (superada H-116 criterio 7): la línea ya no va en gris, no queda la regla `.perfil li.pronto`
	def test_estilo_de_la_linea(self):
		css = (sitio.RAIZ / "assets" / "css" / "landing.css").read_text(encoding="utf-8")
		self.assertNotRegex(css, r"\.perfil li\.pronto")

	# H-116 criterio 7 · la lista de la tarjeta, la FAQ y #empresas nombran lo mismo que PLANES
	def test_empresas_nombra_las_de_planes(self):
		bloque = plano(EMPRESAS_BLOQUE.search(html("plataforma/index.html")).group(1)).lower()
		for nombre in nombres():
			self.assertIn(nombre, bloque)


class Diseno(unittest.TestCase):
	css = (sitio.RAIZ / "assets" / "css" / "landing.css").read_text(encoding="utf-8")

	# H-116 diseño · el sr-only de las celdas «—» exige un ancestro posicionado (si no, la página se desborda a 375 px) (no cambia)
	def test_tabla_contiene_el_sr_only(self):
		self.assertRegex(self.css, r"\.table-wrap\s*\{[^}]*position:\s*relative")

	# [H-V5] Sustituye a `test_cierre_con_su_regla` y `test_resumen_del_inicio_oculta_el_cierre` (superadas H-116, decisión de Joy
	# 2026-12-09) · criterio 10: no quedan reglas ni clases `pronto`, `mod-pronto`, `mod-nota` ni `ind-et` en el CSS, el inicio, las
	# páginas ni landing.js (la regla que oculta el bloque en el resumen del inicio usa las clases nuevas; lo cubre el navegador)
	def test_sin_clases_de_proximamente(self):
		fuentes = {"landing.css": self.css, "landing.js": sitio.landing_js()}
		fuentes.update({sitio.ruta(p): sitio.leer(p) for p in sitio.paginas()})
		malos = [f"{donde}: «{m.group(0)}»" for donde, c in fuentes.items()
			for m in re.finditer(r"[\w-]*pronto[\w-]*|mod-nota|ind-et\b", c)]
		self.assertEqual(malos, [])


if __name__ == "__main__":
	unittest.main()
