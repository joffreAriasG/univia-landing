"""«Costo de implementación $0,00» destacado y sin capacitación incluida (H-78 · H-79 · RN-1 · RN-2 · RN-8 · RN-12 · ADR 0003).

Historias: specs/spec/historias/H-78-implementacion-cero-destacada.md y H-79-quitar-la-capacitacion.md
(repo privado univia-landing-specs). Textos aprobados: specs/textos/planes-h78.md. Un solo PR para las dos historias.
Las tarjetas y la tabla se arman en landing.js: lo que se ve en pantalla lo prueban tests/navegador/.
"""

import re
import unittest

from tests.estaticas import sitio
from tests.estaticas.test_promesas import BLOQUES, ETIQUETAS, hallazgos, texto

PREGUNTA = "¿La implementación cuesta $0? ¿Entonces no pago nada al empezar?"
ANTERIOR = "¿Cuánto trabajo toma la activación?"
CERO = "$0,00"


def montos_de_activacion() -> str:
	"""«$280 en Start, $840 en Smart, $2.170 en Next y $3.500 en One», leído de PLANES (nunca escrito a mano)."""
	partes = [f"{sitio.usd(p['activacion']).removesuffix(',00')} en {i.capitalize()}" for i, p in sitio.planes().items()]
	return ", ".join(partes[:-1]) + " y " + partes[-1]


def respuesta() -> str:
	return (f"El costo de implementación es {CERO} en los cuatro planes. La activación, en cambio, sí se cobra: es un pago "
		f"único de {montos_de_activacion()}, todos + IVA. El valor y el plazo de la activación pueden variar si empiezas "
		"desde cero o migras información de otro sistema; los confirmamos al revisar tu información.")


def plano(camino: str) -> str:
	"""Texto visible de la página (sin scripts ni JSON-LD), con los espacios normalizados."""
	crudo = sitio.leer(sitio.RAIZ / camino)
	return " ".join(re.sub(r"&amp;", "&", ETIQUETAS.sub(" ", BLOQUES.sub(" ", crudo))).split())


def preguntas_ld(camino: str) -> dict[str, str]:
	"""{pregunta: respuesta} de las `Question` del JSON-LD de la página (FAQPage, suelto o dentro de `@graph`), en su orden."""
	encontradas = {}

	def recorrer(nodo):
		if isinstance(nodo, dict):
			if nodo.get("@type") == "Question":
				encontradas[nodo["name"]] = nodo["acceptedAnswer"]["text"]
			for v in nodo.values():
				recorrer(v)
		elif isinstance(nodo, list):
			for v in nodo:
				recorrer(v)

	for bloque in sitio.json_ld(sitio.RAIZ / camino):
		recorrer(bloque)
	if not encontradas:
		raise AssertionError(f"{camino} no tiene preguntas en el JSON-LD")
	return encontradas


def respuesta_html(camino: str, pregunta: str) -> str | None:
	m = re.search(r"<summary>" + re.escape(pregunta) + r"</summary>\s*<p>(.*?)</p>", sitio.leer(sitio.RAIZ / camino), re.S)
	return " ".join(ETIQUETAS.sub("", m.group(1)).split()) if m else None


class ImplementacionEnUnSoloLugar(unittest.TestCase):
	# H-78 criterio 1 · RN-1 · ADR 0003: el valor vive junto a PLANES y es 0
	def test_el_valor_se_declara_junto_a_planes(self):
		campos = re.findall(r"\b(\w*[Ii]mpl\w*)\s*[:=]\s*0(?:\.0+)?(?![\d.])", sitio.landing_js())
		self.assertIn(len(campos), (1, 4), f"Se esperaba el valor de implementación (0) declarado una vez o por plan: {campos}")

	# H-78 criterio 1: ningún HTML ni JS lo repite a mano
	def test_nadie_escribe_el_cero_a_mano(self):
		self.assertNotIn(CERO, sitio.landing_js(), "landing.js escribe «$0,00» a mano en vez de tomarlo del valor único")
		for pagina in sitio.paginas():
			# [H-156] sin el bloque que sincronizar_planes.py escribe desde la fuente única
			crudo = sitio.sin_planes_escritos(pagina, sitio.leer(pagina)).replace(respuesta(), "")  # el FAQ lo compara la prueba de abajo con PLANES
			with self.subTest(pagina=sitio.ruta(pagina)):
				self.assertNotIn(CERO, crudo)


class PreguntaDeImplementacion(unittest.TestCase):
	# H-78 criterio 7 · RN-12: texto aprobado, con los montos de PLANES
	def test_html_del_inicio(self):
		self.assertEqual(respuesta_html("index.html", PREGUNTA), respuesta())

	def test_json_ld_del_inicio(self):
		self.assertEqual(preguntas_ld("index.html").get(PREGUNTA), respuesta())

	# Grupo «Implementación», justo después de «¿Cuánto trabajo toma la activación?» (HTML y JSON-LD, mismo orden)
	def test_posicion_en_html_y_json_ld(self):
		en_html = re.findall(r"<summary>(.*?)</summary>", sitio.leer(sitio.RAIZ / "index.html"))
		en_ld = list(preguntas_ld("index.html"))
		for donde, lista in (("HTML", en_html), ("JSON-LD", en_ld)):
			with self.subTest(donde=donde):
				self.assertIn(PREGUNTA, lista)
				self.assertEqual(lista.index(PREGUNTA), lista.index(ANTERIOR) + 1)

	# El $0 vive en una sola respuesta: «¿Cuánto cuesta?» no cambia
	def test_cuanto_cuesta_no_cambia(self):
		self.assertEqual(respuesta_html("index.html", "¿Cuánto cuesta?"),
			"Start cuesta $79,99 al mes, Smart $149,99, Next $274,99 y One $499,99, todos + IVA. "
			f"La activación se paga una sola vez: {montos_de_activacion()}, todos + IVA.")


class NoSePrometeLoQueNoEs(unittest.TestCase):
	# H-78 criterio 6 · RN-2 · resguardo: ni «gratis» ni «sin pago inicial» sobre el arranque
	def test_sin_gratis_ni_sin_pago_inicial(self):
		patrones = [r"(implementaci[oó]n|activaci[oó]n|arranque|empezar)[^.]{0,40}\bgratis", r"\bgratis\b[^.]{0,40}(implementaci|activaci)",
			r"sin pago inicial", r"sin costo inicial", r"sin costo de (implementaci|arranque|inicio)",
			r"implementaci[oó]n sin costo", r"no pagas nada"]
		self.assertEqual(hallazgos(patrones), [])

	# H-78 criterio 6: cada «$0,00» nombra «implementación» antes y cita la activación después, en la misma frase o bloque
	def test_el_cero_nombra_implementacion_y_cita_la_activacion(self):
		malos = []
		for pagina in sitio.paginas():
			contenido = " ".join(texto(pagina).split())
			for m in re.finditer(re.escape(CERO), contenido):
				antes, despues = contenido[max(0, m.start() - 60) : m.start()], contenido[m.end() : m.end() + 250]
				if "implementaci" not in antes.lower() or "activaci" not in despues.lower():
					malos.append(f"{sitio.ruta(pagina)}: «…{antes[-30:]}{CERO}{despues[:30]}…»")
		self.assertEqual(malos, [])


# H-79 criterio 4: la capacitación como beneficio incluido por plan, con horas o sin ellas. Las menciones genéricas
# (consejos de ERP, «Capacitación a usuarios» como uso de las bolsas, «capacitamos a tu equipo») se quedan.
CAPACITACION_INCLUIDA = [
	r"capacitaci[oó]n incluidas?",
	r"horas? de capacitaci[oó]n incluidas?",
	r"\bh de capacitaci[oó]n",
	r"incluy\w*\s+(?:horas de\s+)?capacitaci[oó]n",
	r"\bcapacitaci[oó]n:\s*\d",  # \b: no confunde horasCapacitacion de PLANES (H-84, OK de Joffre)
	r"\b4 (?:horas )?en Start, 8 en Smart, 14 en Next",
	r"horas de capacitaci[oó]n para tu equipo",
	r"\bcapacitacion\s*:",  # el campo de PLANES (JS)
]
SOPORTE = "¿Qué soporte incluye cada plan?"
TECNOLOGIA = "¿Necesito saber de tecnología para usarlo?"
SOPORTE_BLOG = "¿Cuánto soporte incluye Univia Tech?"


class SinCapacitacionIncluida(unittest.TestCase):
	# H-79 criterios 1, 4 y 8
	def test_no_queda_capacitacion_incluida_ni_sus_horas(self):
		self.assertEqual(hallazgos(CAPACITACION_INCLUIDA), [])

	# H-84 criterios 1, 3, 5 y 6 · RN-12 · la capacitación vive en landing.js solo en dos lugares: el campo
	# `horasCapacitacion` de PLANES y la fila de `renderTabla` (lista blanca de UNA fila; nunca tarjetas, FAQ ni blog)
	def test_capacitacion_en_landing_js_solo_en_el_campo_y_la_fila_de_la_tabla(self):
		js = sitio.landing_js()
		tabla = re.search(r"function renderTabla\(\)\{.*?\n    \}\n", js, re.S)
		self.assertIsNotNone(tabla, "No se encontró renderTabla en landing.js")
		filas = [l for l in tabla.group(0).splitlines() if re.search(r"capacitaci", l, re.I)]
		self.assertEqual(len(filas), 1, "renderTabla debe tener exactamente una fila de capacitación")
		self.assertIn("De esas horas, capacitación", filas[0])
		self.assertIn("horasCapacitacion", filas[0], "La fila debe leer las horas de PLANES, no escribirlas a mano")
		self.assertNotRegex(filas[0], r"(?i)incluid|gratis|extra|adicional|\$|usd\(")  # RN-2, RN-12: sin promesas ni dólares
		fuera = js.replace(sitio.bloque_planes(), "").replace(tabla.group(0), "")
		self.assertNotRegex(fuera, r"(?i)capacitaci", "landing.js menciona capacitación fuera de PLANES y de la fila de la tabla")
		self.assertEqual(len(re.findall(r"horasCapacitacion", sitio.bloque_planes())), 4)

	# H-79 criterio 5 · RN-2: la respuesta de soporte dice solo lo que se ofrece (inicio, HTML y JSON-LD)
	def test_soporte_del_inicio(self):
		respuestas = {"HTML": respuesta_html("index.html", SOPORTE), "JSON-LD": preguntas_ld("index.html").get(SOPORTE)}
		for donde, r in respuestas.items():
			with self.subTest(donde=donde):
				self.assertIsNotNone(r, f"No está «{SOPORTE}»")
				self.assertIn("Soporte local antes, durante y después de implementar", r)
				self.assertNotRegex(r, r"(?i)capacitaci")
				self.assertNotRegex(r, r"\b\d+ (horas )?en (Start|Smart|Next|One)\b")

	# H-79 criterio 5: la gemela del artículo (HTML y JSON-LD) y su mención de paquetes
	def test_soporte_del_articulo(self):
		blog = "blog/como-elegir-un-erp/index.html"
		respuestas = {"HTML": respuesta_html(blog, SOPORTE_BLOG), "JSON-LD": preguntas_ld(blog).get(SOPORTE_BLOG)}
		for donde, r in respuestas.items():
			with self.subTest(donde=donde):
				self.assertIsNotNone(r, f"No está «{SOPORTE_BLOG}»")
				self.assertNotRegex(r, r"(?i)capacitaci")
				self.assertIn("paquetes de 10 y 20 horas", r)  # H-79 propuesta 6: no se toca

	# H-79 criterio 6: se mantiene la idea de usarse sin ser experto, sin horas ni capacitación incluida
	def test_necesito_saber_de_tecnologia(self):
		respuestas = {"HTML": respuesta_html("index.html", TECNOLOGIA), "JSON-LD": preguntas_ld("index.html").get(TECNOLOGIA)}
		for donde, r in respuestas.items():
			with self.subTest(donde=donde):
				self.assertIsNotNone(r)
				self.assertIn("sin ser experto en tecnología", r)
				self.assertNotRegex(r, r"(?i)capacitaci|horas")

	# H-79 criterio 7: el texto de «Horas adicionales» no dice que cada plan ya incluye horas
	def test_horas_adicionales_no_dice_que_ya_incluye(self):
		self.assertNotRegex(plano("planes/index.html"), r"(?i)cada plan ya incluye")

	# H-79 propuesta 3: la fila «Soporte» del artículo ya no dice «con horas incluidas»
	def test_blog_sin_horas_incluidas_en_soporte(self):
		self.assertNotIn("con horas incluidas", plano("blog/como-elegir-un-erp/index.html"))

	# H-79 lista C (resguardo): las menciones genéricas aprobadas se quedan
	def test_menciones_genericas_se_quedan(self):
		self.assertIn("Capacitación a usuarios", plano("planes/index.html"))
		self.assertIn("horas de soporte o capacitación adicionales", plano("blog/como-elegir-un-erp/index.html"))
		self.assertIn("capacitamos a tu equipo", plano("plataforma/index.html"))


if __name__ == "__main__":
	unittest.main()
