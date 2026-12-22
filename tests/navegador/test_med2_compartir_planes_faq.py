"""H-MED2 · La fila de desarrollos a medida y su pregunta frecuente, a tamaño real (RN-1, RN-4, RN-5 · CU-1, CU-4).

Historia: specs/spec/historias/H-MED2-compartir-planes-y-faq-a-medida.md (criterios 8 a 11 y 15, repo privado
univia-landing-specs). Toda petición fuera de localhost se bloquea: no se abre WhatsApp ni se toca el ERP.
"""

import unittest
from urllib.parse import parse_qs, urlsplit

from tests.estaticas import sitio
from tests.navegador.servidor import PruebaEnNavegador
from tests.navegador.test_medicion import IDS, PruebaDeMedicion

BOTON = ".cta-fila--medida a[data-saludo]"
SALUDO = "Hola, quiero cotizar un desarrollo a medida para mi empresa."
FAQ = "¿Hacen desarrollos a medida para mi empresa?"
FACTURAS = "¿Puedo emitir facturas electrónicas con Univia?"


class PruebaDeLaFila(PruebaEnNavegador):
	def boton(self):
		self.assertEqual(self.pagina.locator(BOTON).count(), 1, "No está el botón de la fila de desarrollos a medida")
		return self.pagina.locator(BOTON)

	def tocar(self) -> str:
		"""Toca el botón y devuelve el mensaje con el que se abre WhatsApp (la petición se bloquea y se anota)."""
		self.externas.clear()
		with self.contexto.expect_page() as nueva:
			self.boton().click()
		self.addCleanup(nueva.value.close)
		self.esperar_externa(("wa.me",))
		hacia = [urlsplit(u) for u in self.externas if urlsplit(u).netloc == "wa.me"]
		self.assertTrue(hacia, f"No se abrió WhatsApp. Externas: {self.externas}")
		self.assertEqual(hacia[-1].path, f"/{sitio.contacto()['whatsapp']}")
		return parse_qs(hacia[-1].query).get("text", [""])[0]


class TestMensajeYOrigen(PruebaDeLaFila):
	# RN-1, RN-5 · ADR 0004 · H-MED2 criterio 8
	def test_inicio_mensaje_propio_con_etiqueta_directa(self):
		self.abrir("/")
		self.assertEqual(self.tocar(), f"{SALUDO} [ref: inicio · directo]")

	# RN-5 · ADR 0004 · H-MED2 criterio 11
	def test_planes_mensaje_propio_con_la_campana(self):
		self.abrir("/planes/")
		self.assertEqual(self.tocar(), f"{SALUDO} [ref: planes · directo]")
		self.abrir("/?utm_source=meta&utm_campaign=meta-dic")
		self.abrir("/planes/")
		self.assertEqual(self.tocar(), f"{SALUDO} [ref: planes · meta-dic]")


class TestSinJS(PruebaDeLaFila):
	def setUp(self):
		super().setUp()
		self.contexto = self.navegador.new_context(java_script_enabled=False)
		self.addCleanup(self.contexto.close)
		self.contexto.route("**/*", self._solo_local)
		self.pagina = self.contexto.new_page()

	# RN-1 · H-MED2 criterio 8 · whatsapp.feature «WhatsApp sin JS…»
	def test_sin_js_abre_whatsapp_con_el_mensaje_propio(self):
		for camino in ("/", "/planes/"):
			with self.subTest(pagina=camino):
				self.abrir(camino)
				self.assertEqual(self.tocar(), SALUDO)


class TestMedicion(PruebaDeMedicion):
	def tocar(self):
		self.abrir("/")
		self.assertEqual(self.pagina.locator(BOTON).count(), 1, "No está el botón de la fila de desarrollos a medida")

	# RN-4 · ADR 0005 · H-MED2 criterio 9
	def test_con_cookies_aceptadas_es_whatsapp_click(self):
		self.tocar()
		self.decidir(acepta=True)
		self.pagina.locator(BOTON).click()
		self.pagina.wait_for_timeout(300)
		ev = self.eventos()
		self.assertEqual(len([n for n, _ in ev["ga"] if n == "whatsapp_click"]), 1, ev["ga"])
		self.assertIn(["track", "Contact"], ev["fb"])
		self.assertIn(["track", {"conversion_id": int(IDS["LINKEDIN_WHATSAPP"])}], ev["li"])

	# RN-4 · H-MED2 criterio 9
	def test_con_cookies_rechazadas_no_mide(self):
		self.tocar()
		self.decidir(acepta=False)
		self.pagina.locator(BOTON).click()
		self.pagina.wait_for_timeout(300)
		self.assertEqual(self.a_rastreadores(), [])
		self.assertEqual(self.nombres_ga(), [])


class TestFilaEnEscritorio(PruebaDeLaFila):
	# H-MED2 criterios 10 y 11: el botón a la derecha del texto y centrado en vertical
	def test_boton_a_la_derecha(self):
		for camino in ("/", "/planes/"):
			for ancho in (1440, 1024):
				with self.subTest(pagina=camino, ancho=ancho):
					self.pagina.set_viewport_size({"width": ancho, "height": 900})
					self.abrir(camino)
					b = self.boton().bounding_box()
					t = self.pagina.locator(".cta-fila--medida p").bounding_box()
					self.assertGreaterEqual(b["x"], t["x"] + t["width"], "El botón no está a la derecha del texto")
					self.assertAlmostEqual(b["y"] + b["height"] / 2, t["y"] + t["height"] / 2, delta=4)


class TestFilaYPreguntasEnMovil(PruebaDeLaFila):
	ancho, alto = 375, 812

	# H-MED2 criterio 10: a 375 px el botón va debajo del texto, a todo el ancho de la fila
	def test_boton_a_todo_el_ancho(self):
		for camino in ("/", "/planes/"):
			with self.subTest(pagina=camino):
				self.abrir(camino)
				b = self.boton().bounding_box()
				t = self.pagina.locator(".cta-fila--medida p").bounding_box()
				fila = self.pagina.locator(".cta-fila--medida").bounding_box()
				self.assertGreaterEqual(b["y"], t["y"] + t["height"])
				self.assertGreaterEqual(b["width"], fila["width"] - 44)

	# CU-4 · H-MED2 criterio 15 (parada 1, d): cinco visibles, con la nueva y sin la de facturas
	def test_cinco_preguntas_visibles_con_la_nueva(self):
		self.abrir("/")
		visibles = lambda: self.pagina.evaluate(
			"[...document.querySelectorAll('.faq-list details')].filter(d => d.offsetParent)"
			".map(d => d.querySelector('summary').textContent.trim())")
		self.assertEqual(len(visibles()), 5)
		self.assertIn(FAQ, visibles())
		self.assertNotIn(FACTURAS, visibles())
		self.pagina.get_by_role("button", name="Ver todas las preguntas").click()
		self.assertIn(FACTURAS, visibles())


if __name__ == "__main__":
	unittest.main()
