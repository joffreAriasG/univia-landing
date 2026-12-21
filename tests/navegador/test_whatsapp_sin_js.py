"""WhatsApp sin JS en inicio, planes y plataforma (H-108, univia-landing#108 · RN-1 · RN-5 · ADR 0003 · ADR 0004).

Escenario: specs/spec/escenarios/whatsapp.feature «WhatsApp sin JS en inicio, planes y plataforma» (repo privado
univia-landing-specs). Sin JS los `.js-wa` abren WhatsApp en pestaña nueva y la tarjeta y el pie muestran el número;
con JS, `landing.js` deja el `href` y los textos idénticos a los del HTML (sin cambio visible).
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

# Cuántos `.js-wa` tiene cada página (como en test_whatsapp.py de H-100).
# [H-NOS] suma /nosotros/: intro, banda, tarjeta de contacto y flotante (4)
# Ajustado con OK de Joy (2026-12-21, H-VIS-1): inicio 4, planes 3, plataforma 3
PAGINAS = {"/": 4, "/planes/": 3, "/plataforma/": 3, "/nosotros/": 4}
SALUDO = re.compile(r"var saludo='([^']*)';")

DATOS = """() => ({
	hrefs: [...document.querySelectorAll('.js-wa')].map(a => a.getAttribute('href')),
	waVal: (document.getElementById('wa-val') || {}).textContent,
	pie: (document.getElementById('foot-contact') || {}).textContent,
})"""

# Los mismos datos, pero del HTML tal como lo sirve el servidor (DOMParser no corre scripts).
DATOS_DEL_HTML = """async () => {
	const d = new DOMParser().parseFromString(await (await fetch(location.href)).text(), 'text/html');
	return {
		hrefs: [...d.querySelectorAll('.js-wa')].map(a => a.getAttribute('href')),
		waVal: (d.getElementById('wa-val') || {}).textContent,
		pie: (d.getElementById('foot-contact') || {}).textContent,
	};
}"""


def saludo() -> str:
	m = SALUDO.search(sitio.landing_js())
	if not m:
		raise AssertionError("No se encontró `var saludo='...'` en assets/js/landing.js")
	return m.group(1)


class TestSinJS(PruebaEnNavegador):
	"""Contexto con `java_script_enabled=False`; el resto como la base (bloqueo de toda petición fuera de localhost)."""

	def setUp(self):
		self.externas = []
		self.contexto = self.navegador.new_context(
			viewport={"width": self.ancho, "height": self.alto}, java_script_enabled=False
		)
		self.addCleanup(self.contexto.close)
		self.contexto.route("**/*", self._solo_local)
		self.pagina = self.contexto.new_page()

	def hacia_wa(self) -> list[str]:
		return [u for u in self.externas if urlsplit(u).netloc in ("wa.me", "api.whatsapp.com")]

	# H-108 criterio 4 · control: de verdad no corre JS (landing.js reescribe #bill-y)
	def test_4_control_el_contexto_no_corre_js(self):
		html = sitio.leer(sitio.RAIZ / "index.html")
		esperado = re.search(r'id="bill-y"[^>]*>([^<]*)<', html).group(1)
		self.assertEqual(esperado, "Pago anual (con descuento)")
		self.abrir("/")
		self.pagina.wait_for_timeout(300)
		self.assertEqual(self.pagina.evaluate("document.getElementById('bill-y').textContent"), esperado)

	# H-108 criterio 4 · whatsapp.feature «WhatsApp sin JS…»: la tarjeta y el pie muestran el número
	def test_4_tarjeta_y_pie_muestran_el_numero_sin_js(self):
		c = sitio.contacto()
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.abrir(camino)
				datos = self.pagina.evaluate(DATOS)
				self.assertEqual((datos["waVal"] or "").strip(), c["whatsappVisible"], f"{camino}: #wa-val sin JS")
				self.assertTrue(self.pagina.locator("#wa-val").is_visible(), f"{camino}: #wa-val no se ve")
				self.assertEqual(
					(datos["pie"] or "").strip(), f"{c['whatsappVisible']} · {c['correo']}", f"{camino}: #foot-contact sin JS"
				)

	# H-108 criterio 4 · cada `.js-wa` abre wa.me/<CONTACTO.whatsapp> con el saludo, en pestaña nueva
	def test_4_cada_js_wa_abre_whatsapp_en_pestana_nueva_sin_js(self):
		numero, texto = sitio.contacto()["whatsapp"], saludo()
		for camino, cuantos in PAGINAS.items():
			self.abrir(camino)
			enlaces = self.pagina.locator(".js-wa")
			self.assertEqual(enlaces.count(), cuantos, f"{camino}: se esperaban {cuantos} .js-wa")
			for i in range(cuantos):
				with self.subTest(pagina=camino, enlace=i + 1):
					self.externas.clear()
					try:
						with self.contexto.expect_page(timeout=3000) as nueva:
							enlaces.nth(i).click(timeout=3000)
					except TiempoAgotado:
						self.fail(f"{camino}: el .js-wa n.º {i + 1} no abrió una pestaña nueva (o no se pudo tocar)")
					self.addCleanup(nueva.value.close)
					self.esperar_externa(("wa.me", "api.whatsapp.com"))
					hacia = self.hacia_wa()
					self.assertTrue(hacia, f"{camino}: el .js-wa n.º {i + 1} no abrió WhatsApp. Externas: {self.externas}")
					url = urlsplit(hacia[-1])
					self.assertEqual((url.netloc, url.path), ("wa.me", f"/{numero}"), f"{camino}: abrió {hacia[-1]!r}")
					self.assertEqual(parse_qs(url.query).get("text", [""])[0], texto, f"{camino}: saludo distinto")
					self.assertTrue(self.pagina.url.startswith(self.base + camino), f"{camino}: la página se fue a {self.pagina.url}")


class TestConJS(PruebaEnNavegador):
	# H-108 criterio 3 · con JS, landing.js deja el `href` y los textos iguales a los del HTML (sin cambio visible)
	def test_3_landing_js_no_cambia_href_ni_textos(self):
		correo = sitio.contacto()["correo"]
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.abrir(camino)
				try:  # landing.js ya pasó por el contacto (l. 182 pinta #mail-val después de los .js-wa)
					self.pagina.wait_for_function(
						f"() => (document.getElementById('mail-val') || {{}}).textContent === {correo!r}", timeout=5000
					)
				except TiempoAgotado:
					self.fail(f"{camino}: landing.js no pintó el contacto")
				despues = self.pagina.evaluate(DATOS)
				html = self.pagina.evaluate(DATOS_DEL_HTML)
				self.assertEqual(len(html["hrefs"]), PAGINAS[camino])
				for i, (h, d) in enumerate(zip(html["hrefs"], despues["hrefs"])):
					self.assertEqual(h, d, f"{camino}: el .js-wa n.º {i + 1} cambia al cargar landing.js")
				self.assertEqual(html["waVal"], despues["waVal"], f"{camino}: #wa-val cambia al cargar landing.js")
				self.assertEqual(html["pie"], despues["pie"], f"{camino}: #foot-contact cambia al cargar landing.js")


if __name__ == "__main__":
	unittest.main()
