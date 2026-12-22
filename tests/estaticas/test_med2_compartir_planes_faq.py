"""H-MED2 · Compartir el inicio sin el SRI, desarrollos a medida junto a los planes y su pregunta (RN-1, RN-2, RN-3, RN-5).

Historia: specs/spec/historias/H-MED2-compartir-planes-y-faq-a-medida.md (repo privado univia-landing-specs; sin issue).
Sin navegador: lee el HTML, el CSS, el JS y la imagen del repo. Lo que se ve a tamaño real y lo que pasa al tocar el
botón está en tests/navegador/test_med2_compartir_planes_faq.py. El botón de la fila lleva su mensaje en `data-saludo`
y NO la clase `js-wa`: esa clase marca los enlaces con el saludo general (pruebas de H-100 y H-108).
"""

import functools
import hashlib
import re
import unittest
from urllib.parse import quote

from tests.estaticas import marca, sitio
from tests.estaticas.test_med_portada import BAJADA, meta, texto_de
from tests.estaticas.test_vis1_estructura import css, pagina, reglas_base

TITULO = "Univia Tech: todo bajo control, a la medida de tu negocio"
ALT = "Univia Tech: Todo bajo control, a la medida de tu negocio."
DESCRIPCION = ("ERP para pymes ecuatorianas: contabilidad, facturación electrónica SRI, ATS, compras, ventas e "
	"inventario con soporte local. Desde $79,99 + IVA al mes.")
IMAGEN_ANTERIOR = "52b0147a5159a161901eceb2a851faadbf22aa993be029ec3f65cb36507cd427"
PREGUNTA_FILA = "¿Necesitas un desarrollo a medida?"
CONDICION = "En cualquier plan: nos cuentas qué necesitas, lo analizamos y lo cotizamos aparte."
BOTON = "Escríbenos por WhatsApp"
SALUDO = "Hola, quiero cotizar un desarrollo a medida para mi empresa."
COTIZAN = ("Se cotizan aparte", "Desarrollos a medida, desde cualquier plan: nos cuentas qué necesitas, lo analizamos y "
	"lo cotizamos. También van aparte las integraciones complejas, los proyectos nuevos y los rediseños estructurales.")
FAQ = "¿Hacen desarrollos a medida para mi empresa?"
RESPUESTA = ("Sí, desde cualquier plan. Nos cuentas qué necesitas, lo analizamos y lo cotizamos aparte de la "
	"mensualidad.")
NO_PROMETER = r"(?i)incluid|incluy|gratis|\$|%|\d+\s*(días?|semanas?|meses|horas?)"
PAGINAS_FILA = ("index.html", "planes/index.html")


@functools.cache  # una sola lectura por página: fila() y nodos() comparan nodos del mismo árbol (OK de Joy, 2026-12-22)
def nodos(camino: str) -> list:
	arbol = marca._Arbol()
	arbol.feed(pagina(camino))
	return list(arbol.raiz.todos())


def uno(lista: list, que: str, condicion):
	hallados = [n for n in lista if condicion(n)]
	assert len(hallados) == 1, f"Se esperaba un solo {que}; hay {len(hallados)}"
	return hallados[0]


def fila(camino: str):
	return uno(nodos(camino), f".cta-fila.cta-fila--medida en {camino}",
		lambda n: {"cta-fila", "cta-fila--medida"} <= set(n.clases))


def boton(camino: str):
	enlaces = [n for n in fila(camino).todos() if n.tag == "a"]
	assert len(enlaces) == 1, f"{camino}: la fila debe tener un solo enlace; hay {len(enlaces)}"
	return enlaces[0]


def visible(nodo) -> str:
	"""Texto del nodo sin lo que es solo para lectores de pantalla."""
	if "sr-only" in nodo.clases:
		return ""
	return " ".join("".join(t if isinstance(t, str) else visible(t) for t in nodo.textos).split())


class CompartirElInicio(unittest.TestCase):
	# RN-2 · H-MED2 criterio 1
	def test_og_title(self):
		self.assertEqual(meta("property", "og:title"), TITULO)

	# RN-2 · H-MED2 criterio 2
	def test_og_description_es_la_bajada_del_hero_sin_sri(self):
		lead = re.search(r'<p class="lead">(.*?)</p>', pagina("index.html"), re.S)
		self.assertIsNotNone(lead, "El hero no tiene p.lead")
		descripcion = meta("property", "og:description")
		self.assertEqual(descripcion, texto_de(lead.group(1)))
		self.assertEqual(descripcion, BAJADA)
		self.assertNotIn("SRI", descripcion)

	# RN-2, RN-3 · H-MED2 criterio 3: la imagen se regenera (variante B), con la misma medida y poco peso
	def test_imagen_para_compartir_regenerada(self):
		jpg = sitio.RAIZ / "assets" / "img" / "og" / "inicio.jpg"
		self.assertNotEqual(hashlib.sha256(jpg.read_bytes()).hexdigest(), IMAGEN_ANTERIOR,
			"assets/img/og/inicio.jpg sigue siendo la imagen con el lema viejo")
		self.assertEqual(marca.medida_jpg(jpg), (1200, 630))
		self.assertLess(jpg.stat().st_size, 150 * 1024)

	# RN-2 · H-MED2 criterio 4
	def test_og_image_alt(self):
		self.assertEqual(meta("property", "og:image:alt"), ALT)

	# RN-1, RN-8 · H-MED2 criterio 5
	def test_meta_description_corta(self):
		descripcion = meta("name", "description")
		self.assertEqual(descripcion, DESCRIPCION)
		self.assertLessEqual(len(descripcion), 155)


class FilaDeLaMedida(unittest.TestCase):
	# RN-2 · H-MED2 criterio 6
	def test_en_el_inicio_cierra_la_seccion_de_planes(self):
		todos = nodos("index.html")
		seccion = uno(todos, "#planes", lambda n: n.a.get("id") == "planes")
		la_fila = fila("index.html")
		orden = list(seccion.todos())
		marcas = [
			uno(orden, "#plans", lambda n: n.a.get("id") == "plans"),
			uno(orden, "#nota-activacion", lambda n: n.a.get("id") == "nota-activacion"),
			uno(orden, "p.ver-detalle", lambda n: n.tag == "p" and "ver-detalle" in n.clases),
			uno(orden, "fila dentro de #planes", lambda n: n is la_fila),
		]
		posiciones = [orden.index(m) for m in marcas]
		self.assertEqual(posiciones, sorted(posiciones), "Orden: tarjetas, nota, comparativa, fila")
		self.assertEqual(posiciones[-1] + len(list(la_fila.todos())), len(orden) - 1, "La fila no cierra la sección")

	# RN-2 · H-MED2 criterio 11
	def test_en_planes_va_entre_mas_empresas_y_la_nota_de_pago(self):
		todos = nodos("planes/index.html")
		la_fila = fila("planes/index.html")
		marcas = [
			uno(todos, "p.mas-empresas", lambda n: "mas-empresas" in n.clases),
			la_fila,
			uno(todos, ".pay-note", lambda n: "pay-note" in n.clases),
		]
		posiciones = [todos.index(m) for m in marcas]
		self.assertEqual(posiciones, sorted(posiciones), "Orden: más empresas, fila, nota de pago")

	# RN-2 · H-MED2 criterios 7 y 11
	def test_pregunta_condicion_y_boton_de_contorno(self):
		for camino in PAGINAS_FILA:
			with self.subTest(pagina=camino):
				p = uno(list(fila(camino).todos()), "p", lambda n: n.tag == "p")
				self.assertEqual([h.tag for h in p.hijos], ["strong", "span"])
				self.assertEqual([h.texto() for h in p.hijos], [PREGUNTA_FILA, CONDICION])
				a = boton(camino)
				self.assertTrue({"btn", "btn-ghost"} <= set(a.clases), f"Clases: {a.clases}")
				self.assertNotIn("btn-primary", a.clases)
				self.assertEqual(visible(a), BOTON)
				self.assertEqual([n.a.get("href") for n in a.todos() if n.tag == "use"], ["#i-wa"])

	# RN-1, RN-5 · ADR 0003 · H-MED2 criterios 8 y 11: sin JS ya abre WhatsApp con el mensaje propio
	def test_enlace_con_mensaje_propio_en_el_html(self):
		numero = sitio.contacto()["whatsapp"]
		esperado = f"https://wa.me/{numero}?text={quote(SALUDO, safe=chr(45) + '_.!~*()' + chr(39))}"
		for camino in PAGINAS_FILA:
			with self.subTest(pagina=camino):
				a = boton(camino)
				self.assertEqual(a.a.get("data-saludo"), SALUDO)
				self.assertEqual(a.a.get("href"), esperado)
				self.assertEqual(a.a.get("target"), "_blank")
				self.assertIn("noopener", a.a.get("rel", "").split())
				avisos = [n.texto() for n in a.todos() if "sr-only" in n.clases]
				self.assertEqual(avisos, ["(se abre en una pestaña nueva)"])

	# ADR 0003 · H-MED2 criterio 8: landing.js arma el enlace con `data-saludo` y el número de CONTACTO
	def test_landing_js_usa_el_saludo_del_enlace(self):
		js = sitio.landing_js()
		self.assertRegex(js, r"\[data-saludo\]", "landing.js no busca los enlaces con data-saludo")
		self.assertRegex(js, r"encodeURIComponent\([^)]*(dataset\.saludo|getAttribute\('data-saludo'\))",
			"landing.js no arma el mensaje con el texto de data-saludo")

	# H-MED2 criterio 10 (diseño, hallazgos 2 y 3): la condición en su renglón y el botón a la derecha en escritorio
	def test_css_del_modificador(self):
		hoja = css("landing.css")
		span = " ".join(reglas_base(hoja, ".cta-fila--medida p span"))
		for regla in (r"display\s*:\s*block", r"font-weight\s*:\s*400", r"color\s*:\s*var\(--muted\)"):
			with self.subTest(regla=regla):
				self.assertRegex(span, regla)
		self.assertRegex(" ".join(reglas_base(hoja, ".cta-fila--medida p")), r"flex\s*:\s*1 1 520px")

	# H-MED2 criterio 17: si cambian el CSS y el JS, sube la versión en todas las páginas que los cargan
	def test_sube_la_version_de_css_y_js(self):
		for archivo, anterior in (("landing.css", "2026-12-21b"), ("landing.js", "2026-12-21a")):
			with self.subTest(archivo=archivo):
				versiones = {v for p in sitio.paginas()
					for v in re.findall(rf'{re.escape(archivo)}\?v=([^"]+)"', sitio.leer(p))}
				self.assertEqual(len(versiones), 1, f"Versiones distintas de {archivo}: {versiones}")
				self.assertNotIn(anterior, versiones, f"{archivo} sigue con ?v={anterior}")


class CotizanAparteYPreguntaFrecuente(unittest.TestCase):
	# RN-2 · H-MED2 criterio 12
	def test_parrafo_se_cotizan_aparte(self):
		parrafos = [n for n in nodos("planes/index.html") if n.tag == "p" and n.texto().startswith(COTIZAN[0])]
		self.assertEqual(len(parrafos), 1, "Debe seguir siendo un solo párrafo")
		p = parrafos[0]
		self.assertEqual([h.texto() for h in p.hijos if h.tag == "strong"], [COTIZAN[0]])
		self.assertEqual(" ".join(p.texto().removeprefix(COTIZAN[0]).split()), COTIZAN[1])

	# RN-2 · H-MED2 criterio 13
	def test_pregunta_cuarta_en_el_html(self):
		grupos = [n for n in nodos("index.html") if "faq-group" in n.clases]
		self.assertTrue(grupos, "El inicio no tiene grupos de preguntas")
		detalles = [n for n in grupos[0].todos() if n.tag == "details"]
		preguntas = [next(h.texto() for h in d.hijos if h.tag == "summary") for d in detalles]
		self.assertEqual(preguntas[2:5], ["¿Qué plan me conviene?", FAQ, "¿Se conecta con otros sistemas?"])
		self.assertEqual([h.texto() for h in detalles[3].hijos if h.tag == "p"], [RESPUESTA])

	# RN-2 · H-MED2 criterio 13 · contenido.feature «…del HTML y del JSON-LD coinciden»
	def test_pregunta_cuarta_en_el_json_ld(self):
		preguntas = [q for b in sitio.json_ld(sitio.RAIZ / "index.html") if b.get("@type") == "FAQPage"
			for q in b["mainEntity"]]
		nombres = [q["name"] for q in preguntas]
		self.assertEqual(nombres[2:5], ["¿Qué plan me conviene?", FAQ, "¿Se conecta con otros sistemas?"])
		self.assertEqual(preguntas[3]["acceptedAnswer"]["text"], RESPUESTA)

	# RN-2, RN-3 · H-MED2 criterio 16: lo a medida no se ofrece como incluido ni con precio, porcentaje o plazo
	def test_lo_nuevo_no_promete_precio_ni_plazo(self):
		textos = {f"fila de {c}": fila(c).texto() for c in PAGINAS_FILA}
		textos["párrafo de /planes/"] = next((n.texto() for n in nodos("planes/index.html")
			if n.tag == "p" and n.texto().startswith(COTIZAN[0])), "")
		respuesta = re.search(rf"{re.escape(FAQ)}</summary><p>(.*?)</p>", pagina("index.html"), re.S)
		self.assertIsNotNone(respuesta, "Falta la pregunta sobre desarrollos a medida")
		textos["pregunta frecuente"] = f"{FAQ} {texto_de(respuesta.group(1))}"
		for donde, texto in textos.items():
			with self.subTest(donde=donde):
				self.assertIn("medida", texto)
				self.assertNotRegex(texto, NO_PROMETER)


if __name__ == "__main__":
	unittest.main()
