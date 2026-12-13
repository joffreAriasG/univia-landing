"""La demo siempre a mano en el celular (H-44, univia-landing#44 · CU-1).

Escenario: agendar_demo.feature «agendar desde cualquier página» (repo privado univia-landing-specs).
"""

import unittest

from tests.estaticas import sitio
from tests.navegador.servidor import PruebaEnNavegador


class TestDemoEnMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	# H-44 criterio 1 · botón «Demo» en la cabecera de las 13 páginas
	def test_cabecera_con_boton_demo(self):
		for p in sitio.paginas():
			camino = sitio.ruta(p)
			with self.subTest(pagina=camino):
				self.abrir(camino)
				boton = self.pagina.evaluate(
					"""() => {
						const b = document.querySelector('.nav-right a.btn-primary');
						if (!b) return null;
						const r = b.getBoundingClientRect();
						return {visible: r.width > 0 && getComputedStyle(b).display !== 'none', alto: r.height,
							derecha: r.right, texto: b.innerText.trim(), href: b.getAttribute('href'),
							ancho_doc: document.documentElement.scrollWidth};
					}"""
				)
				self.assertIsNotNone(boton, "No hay botón principal en la cabecera")
				self.assertTrue(boton["visible"], "El botón de demo está oculto en la cabecera")
				self.assertGreaterEqual(boton["alto"], 44)
				self.assertIn("Demo", boton["texto"])
				self.assertTrue(boton["href"].endswith("#agenda"), boton["href"])
				self.assertLessEqual(boton["derecha"], self.ancho)
				self.assertLessEqual(boton["ancho_doc"], self.ancho, "La página se desborda a lo ancho")

	# H-44 criterio 3 · el calendario antes que WhatsApp y correo
	def test_calendario_antes_que_canales(self):
		for camino in ("/", "/planes/", "/plataforma/", "/nosotros/"):  # [H-NOS] suma /nosotros/
			with self.subTest(pagina=camino):
				self.abrir(camino)
				y = self.pagina.evaluate(
					"() => ({agenda: document.querySelector('#agenda').getBoundingClientRect().top + scrollY,"
					" canales: document.querySelector('#contacto .direct').getBoundingClientRect().top + scrollY})"
				)
				self.assertLess(y["agenda"], y["canales"], "El calendario va después de WhatsApp y correo")

	# H-44 criterio 4 · tocar «Demo» deja el calendario a la vista
	def test_tocar_demo_muestra_calendario(self):
		self.abrir("/planes/")
		self.assertTrue(self.pagina.is_visible(".nav-right a.btn-primary"), "No hay botón «Demo» visible que tocar")
		self.pagina.click(".nav-right a.btn-primary")
		self.pagina.wait_for_timeout(1200)
		top = self.pagina.evaluate("() => document.querySelector('#agenda').getBoundingClientRect().top")
		self.assertGreaterEqual(top, 0)
		self.assertLess(top, self.alto / 2, "El calendario no queda a la vista tras tocar «Demo»")


if __name__ == "__main__":
	unittest.main()
