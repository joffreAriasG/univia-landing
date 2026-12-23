"""WhatsApp con etiqueta de origen (H-36, univia-landing#36 · ADR 0004) y con el número de CONTACTO (H-100 · RN-1).

Escenarios: specs/spec/escenarios/whatsapp.feature (repo privado univia-landing-specs).
"""

import re
import unittest
from urllib.parse import parse_qs, urlsplit

try:
	from playwright.sync_api import TimeoutError as TiempoAgotado
except ImportError:  # pragma: no cover  (sin Playwright, servidor.py salta estas pruebas)
	TiempoAgotado = TimeoutError

from tests.estaticas import sitio
from tests.navegador.servidor import PruebaEnNavegador

# [H-100] Páginas que cargan landing.js y cuántos `.js-wa` tiene cada una (flotante, «Abrir chat» y, en el inicio,
# «Escríbenos por WhatsApp»).
# Ajustado con OK de Joy (2026-12-21, H-VIS-1): inicio 4, planes 3, plataforma 3
CON_LANDING_JS = {"/": 4, "/planes/": 3, "/plataforma/": 3, "/nosotros/": 4}  # [H-NOS] suma /nosotros/


class PruebaWhatsApp(PruebaEnNavegador):
	def mensaje_al_tocar(self, selector: str) -> str:
		"""Toca el enlace y devuelve el texto con el que se abre WhatsApp (la petición a wa.me se bloquea y se anota)."""
		self.pagina.wait_for_selector(selector)
		self.externas.clear()  # si queda el wa.me de un toque anterior, esperar_externa no espera al de este
		self.pagina.locator(selector).first.click()
		self.esperar_externa(("wa.me", "api.whatsapp.com"))
		hacia_wa = [u for u in self.externas if urlsplit(u).netloc in ("wa.me", "api.whatsapp.com")]
		self.assertTrue(hacia_wa, f"No se abrió WhatsApp al tocar {selector}. Externas: {self.externas}")
		return parse_qs(urlsplit(hacia_wa[-1]).query).get("text", [""])[0]


class TestEtiquetaDeOrigen(PruebaWhatsApp):
	# RN-5 · ADR 0004 · H-36 criterio 1 · whatsapp.feature «el mensaje inicial lleva la etiqueta de origen»
	def test_blog_con_campana(self):
		self.abrir("/blog/que-es-el-ats/?utm_source=linkedin&utm_campaign=linkedin-ats")
		mensaje = self.mensaje_al_tocar("a[href*='wa.me/593']")  # contacto, no «compartir por WhatsApp»
		self.assertTrue(
			mensaje.endswith("[ref: blog/que-es-el-ats · linkedin-ats]"),
			f"El mensaje de WhatsApp no termina con la etiqueta de origen: {mensaje!r}",
		)


class TestEtiquetaEnInicioYPlanes(PruebaWhatsApp):
	# RN-5 · ADR 0004 · H-36 criterio 2 · whatsapp.feature «sin campaña el origen es directo»
	def test_inicio_sin_campana_boton_flotante(self):
		self.abrir("/")
		mensaje = self.mensaje_al_tocar(".wa-float")
		self.assertTrue(mensaje.endswith("[ref: inicio · directo]"), f"Mensaje: {mensaje!r}")

	# RN-5 · ADR 0004 · H-36 criterio 3 · whatsapp.feature «la campaña se conserva al navegar»
	def test_campana_se_conserva_al_navegar(self):
		self.abrir("/?utm_source=meta&utm_campaign=meta-dic")
		self.abrir("/planes/")
		mensaje = self.mensaje_al_tocar(".js-wa")
		self.assertTrue(mensaje.endswith("[ref: planes · meta-dic]"), f"Mensaje: {mensaje!r}")

	# ADR 0004 · H-36 (borde) · «compartir por WhatsApp» no lleva etiqueta
	def test_compartir_articulo_sin_etiqueta(self):
		self.abrir("/blog/que-es-el-ats/?utm_campaign=linkedin-ats")
		mensaje = self.mensaje_al_tocar("#sh-wa")
		self.assertNotIn("[ref:", mensaje)


class TestNumeroDeContacto(PruebaWhatsApp):
	"""H-100 criterio 6 · whatsapp.feature «un solo número…», «el número visible es el mismo», «WhatsApp desde el blog»."""

	def esperar(self, condicion: str, ms: int = 5000):
		"""Espera por condición; si vence, sigue y la aserción de la prueba dice qué quedó mal."""
		try:
			self.pagina.wait_for_function(condicion, timeout=ms)
		except TiempoAgotado:
			pass

	def assert_wa_me_de_contacto(self, href: str, que: str):
		numero = sitio.contacto()["whatsapp"]
		url = urlsplit(href or "")
		self.assertEqual((url.netloc, url.path), ("wa.me", f"/{numero}"), f"{que} apunta a {href!r}, no a wa.me/{numero}")

	# H-100 criterio 6 · cada .js-wa, #wa-val y #foot-contact en inicio, planes y plataforma
	def test_js_wa_numero_visible_y_pie_en_paginas_con_landing_js(self):
		c = sitio.contacto()
		for camino, cuantos in CON_LANDING_JS.items():
			with self.subTest(pagina=camino):
				self.abrir(camino)
				self.esperar("() => !document.querySelector('.js-wa[href=\"#\"]')")  # landing.js ya pintó los wa.me
				datos = self.pagina.evaluate(
					"""() => ({
						hrefs: [...document.querySelectorAll('.js-wa')].map(a => a.getAttribute('href')),
						waVal: (document.getElementById('wa-val') || {}).textContent,
						pie: (document.getElementById('foot-contact') || {}).textContent,
					})"""
				)
				self.assertEqual(len(datos["hrefs"]), cuantos, f"{camino}: se esperaban {cuantos} .js-wa")
				self.assertNotIn("#", datos["hrefs"], f"{camino}: quedó un .js-wa en href=\"#\"")
				for i, href in enumerate(datos["hrefs"]):
					self.assert_wa_me_de_contacto(href, f"{camino}: .js-wa n.º {i + 1}")
				wa_val = (datos["waVal"] or "").strip()
				self.assertEqual(wa_val, c["whatsappVisible"], f"{camino}: #wa-val muestra {wa_val!r}")
				self.assertEqual(re.sub(r"\D", "", wa_val), c["whatsapp"], f"{camino}: #wa-val no es CONTACTO.whatsapp")
				pie = (datos["pie"] or "").split("·")[0].strip()
				self.assertEqual(pie, c["whatsappVisible"], f"{camino}: #foot-contact muestra {datos['pie']!r}")
				self.assertEqual(re.sub(r"\D", "", pie), c["whatsapp"], f"{camino}: #foot-contact no es CONTACTO.whatsapp")

	# H-100 criterios 6 y 8 · en el blog: .wa-float y banda final al número de CONTACTO; #sh-wa sin número
	def test_blog_flotante_y_banda_final_al_numero_de_contacto(self):
		paginas = [sitio.ruta(p) for p in sitio.paginas() if sitio.ruta(p).startswith("/blog/")]
		self.assertEqual(len(paginas), 8, "Se esperaban el índice del blog y 7 artículos")
		for camino in paginas:
			with self.subTest(pagina=camino):
				self.abrir(camino)
				datos = self.pagina.evaluate(
					"""() => ({
						flotante: [...document.querySelectorAll('.wa-float')].map(a => a.getAttribute('href')),
						banda: [...document.querySelectorAll('.cta-band a[href*="wa.me"], .cta-band a[href*="whatsapp"]')]
							.map(a => a.getAttribute('href')),
					})"""
				)
				self.assertTrue(datos["flotante"], f"{camino}: no hay .wa-float")
				self.assertTrue(datos["banda"], f"{camino}: la banda final no tiene enlace a WhatsApp")
				for href in datos["flotante"]:
					self.assert_wa_me_de_contacto(href, f"{camino}: .wa-float")
				for href in datos["banda"]:
					self.assert_wa_me_de_contacto(href, f"{camino}: banda final")
				if camino != "/blog/":  # articulo.js arma «compartir por WhatsApp»
					self.esperar("() => { const a = document.getElementById('sh-wa'); return !!a && a.href.includes('wa.me'); }")
					href = self.pagina.evaluate("() => { const a = document.getElementById('sh-wa'); return a && a.getAttribute('href'); }")
					self.assertIsNotNone(href, f"{camino}: no hay #sh-wa")
					compartir = urlsplit(href)
					self.assertEqual((compartir.netloc, compartir.path), ("wa.me", "/"), f"{camino}: #sh-wa lleva número")


if __name__ == "__main__":
	unittest.main()
