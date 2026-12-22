"""Pulido 2 (H-PUL2, sin issue) · imágenes para compartir, ilustración de la 404 y forma de pago (RN-1, RN-2, RN-9).

Historia: specs/spec/historias/H-PUL2-imagenes-404-y-forma-de-pago.md (repo privado univia-landing-specs).
Piezas: specs/grafico/h-vis/404.svg. Textos: specs/textos/pul2-forma-de-pago-2026-12-22.md (opción A).
El logo de las imágenes (criterio 1) y el comportamiento (3, 4 y 6) están en
tests/navegador/test_diseno_top10.py. La medida y el peso de los JPG y el build ya los cubre
test_vis3_marca.py; el noindex, las rutas y el WhatsApp con origen de la 404, test_vis5_404.py.
"""

import re
import unittest

from tests.estaticas import marca, sitio

PLANES_HTML = sitio.RAIZ / "planes" / "index.html"
ARTICULO = sitio.RAIZ / "blog" / "como-elegir-un-erp" / "index.html"
INICIO = sitio.RAIZ / "index.html"
NO_HALLADA = sitio.RAIZ / "404.html"

PAGO = [
	"Pago mensual: pagas hasta el quinto día hábil de cada mes.",
	"Pago anual: pagas el año por anticipado y obtienes el descuento de tu plan.",
]
RESPUESTA_INICIO = (
	"La mensualidad se paga hasta el quinto día hábil de cada mes y, si pagas el año por anticipado, tienes descuento: "
	"5 % en Start, 10 % en Smart, 12 % en Next y 15 % en One."
)

# `og:image:alt` de hoy (main): la historia pide que no cambie (el del inicio cambió con H-MED2, OK de Joy)
ALT = {
	"/": "Univia Tech: Todo bajo control, a la medida de tu negocio.",
	"/planes/": "Univia Tech: Planes y precios de Univia",
	"/plataforma/": "Univia Tech: El ERP que ordena tu operación desde la raíz.",
	"/nosotros/": "Univia Tech: Tu empresa bajo control, sin complicaciones.",
	"/blog/": "Univia Tech: Ideas para tener tu negocio bajo control.",
	"/politica-de-datos/": "Univia Tech: Política de protección de datos personales",
	**{
		f"/blog/{slug}/": f"Artículo del blog de Univia Tech: {titulo}"
		for slug, titulo in {
			"cierre-contable-mensual": "Cierre contable mensual: lista de control para pymes",
			"como-elegir-un-erp": "Cómo elegir un ERP en Ecuador: 10 preguntas antes de firmar",
			"control-de-inventario": "Cómo controlar el inventario de tu negocio y evitar faltantes",
			"excel-o-erp": "Excel o ERP: 7 señales de que tu pyme ya necesita un sistema",
			"notas-de-credito-y-retenciones": "Notas de crédito y retenciones electrónicas: cuándo y cómo emitirlas",
			"que-es-el-ats": "Qué es el ATS y cómo prepararlo sin errores",
			"que-es-un-erp": "Qué es un ERP y qué módulos necesita tu pyme en Ecuador",
		}.items()
	},
}


def plano(texto: str) -> str:
	return re.sub(r"\s+", " ", texto.replace("\xa0", " ")).strip()


def nodos(pagina) -> list:
	return list(marca.arbol(sitio.leer(pagina)).todos())


def nota_de_pago() -> list:
	cajas = [n for n in nodos(PLANES_HTML) if "pay-note" in n.clases]
	assert len(cajas) == 1, "Falta (o se repite) .pay-note en /planes/"
	return [n for n in cajas[0].todos() if n.tag == "p"]


class ImagenesParaCompartir(unittest.TestCase):
	# RN-2 · H-PUL2 criterio 2 (sin issue): el HTML de las imágenes no cambia (resguardo: hoy ya pasa)
	def test_mismo_nombre_y_mismo_alt(self):
		for p in sitio.paginas():
			ruta = sitio.ruta(p)
			with self.subTest(ruta):
				m = {n.a.get("property"): n.a.get("content") for n in nodos(p) if n.tag == "meta"}
				nombre = ruta.strip("/").replace("/", "-") or "inicio"
				self.assertEqual(m.get("og:image"), f"https://landing.univiatech.com/assets/img/og/{nombre}.jpg")
				self.assertEqual(m.get("og:image:alt"), ALT[ruta])


class IlustracionDe404(unittest.TestCase):
	def svg(self):
		hallados = [n for n in nodos(NO_HALLADA) if n.tag == "svg" and "e404" in n.clases]
		self.assertEqual(len(hallados), 1, "Falta la ilustración .e404")
		return hallados[0]

	# RN-2 · H-PUL2 criterio 5 (sin issue): dos nodos iguales y a distinta altura (no son ojos)
	def test_dos_nodos_iguales_a_distinta_altura(self):
		circulos = [n.a for n in self.svg().todos() if n.tag == "circle"]
		self.assertEqual(len(circulos), 2)
		a, b = circulos
		self.assertEqual((a.get("class"), a.get("r")), (b.get("class"), b.get("r")), "Los dos nodos no son iguales")
		self.assertNotEqual(a.get("cy"), b.get("cy"), "Los dos nodos están a la misma altura: se leen como ojos")

	# RN-2 · H-PUL2 criterio 5 (sin issue): la pieza aprobada (specs/grafico/h-vis/404.svg), en línea y decorativa
	def test_es_la_pieza_aprobada(self):
		svg = self.svg()
		self.assertEqual(svg.a.get("aria-hidden"), "true")
		self.assertEqual(
			[plano(n.a.get("d", "")) for n in svg.todos() if n.tag == "path"],
			["M8 140H472", "M8 84H156C180 84 192 92 204 100M472 84H324C300 84 288 76 276 68"],
			"Los hilos no son los de la pieza aprobada (sigue la curva bajo los nodos)",
		)
		self.assertEqual(
			[(n.a.get("cx"), n.a.get("cy"), n.a.get("r"), n.a.get("class")) for n in svg.todos() if n.tag == "circle"],
			[("204", "100", "8", "e4-a"), ("276", "68", "8", "e4-a")],
		)


class FormaDePago(unittest.TestCase):
	# RN-2 · H-PUL2 criterio 8 (sin issue): opción A aprobada
	def test_planes_dice_la_opcion_a(self):
		self.assertEqual([plano(p.texto()) for p in nota_de_pago()], PAGO)
		self.assertNotIn("proveedor más", sitio.leer(PLANES_HTML))

	# RN-1, RN-9 · H-PUL2 criterio 9 · precios.feature «no se promete lo que no está decidido» (resguardo: hoy ya pasa)
	def test_la_nota_no_promete_medios_de_pago_ni_cifras(self):
		texto = plano(" ".join(p.texto() for p in nota_de_pago()))
		self.assertNotRegex(texto, r"\d|[%$]", "Lleva cifras escritas a mano")
		self.assertNotRegex(
			texto.lower(),
			r"tarjeta|transferencia|cheque|efectivo|débito|crédito|depósito|payphone|en línea|online|cuota|promoci|oferta|"
			r"por tiempo|solo hasta|gratis",
		)


class PreguntaComoSePaga(unittest.TestCase):
	# RN-2 · H-PUL2 criterio 10 · contenido.feature «las preguntas frecuentes del HTML y del JSON-LD coinciden»
	def test_respuesta_del_html(self):
		respuestas = []
		for d in (n for n in nodos(INICIO) if n.tag == "details"):
			if any(h.tag == "summary" and h.texto() == "¿Cómo se paga?" for h in d.hijos):
				respuestas += [plano(h.texto()) for h in d.hijos if h.tag == "p"]
		self.assertEqual(respuestas, [RESPUESTA_INICIO])

	# RN-2 · H-PUL2 criterio 10
	def test_respuesta_del_json_ld(self):
		respuestas = [
			plano(q["acceptedAnswer"]["text"])
			for bloque in sitio.json_ld(INICIO) if bloque.get("@type") == "FAQPage"
			for q in bloque["mainEntity"] if q["name"] == "¿Cómo se paga?"
		]
		self.assertEqual(respuestas, [RESPUESTA_INICIO])


class ArticuloDelBlog(unittest.TestCase):
	# RN-1, RN-10 · H-PUL2 criterio 11 · precios.feature «los precios escritos coinciden con PLANES»
	def test_pregunta_8_con_los_descuentos_de_planes(self):
		dtos = [int(p["dto"]) for p in sitio.planes().values()]
		m = re.search(r"<h3>8\. ¿Cómo se paga\?</h3>\s*<p>(.*?)</p>", sitio.leer(ARTICULO), re.S)
		self.assertIsNotNone(m, "No está la pregunta 8")
		parrafo = plano(marca.arbol(m.group(1)).texto())
		self.assertIn(
			"En Univia Tech, por ejemplo, la mensualidad se paga hasta el quinto día hábil de cada mes, y el pago anual "
			f"anticipado tiene entre {min(dtos)} % y {max(dtos)} % de descuento según el plan.",
			parrafo,
		)
		self.assertNotIn("flujo de caja", sitio.leer(ARTICULO))


if __name__ == "__main__":
	unittest.main()
