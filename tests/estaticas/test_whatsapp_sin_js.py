"""Inicio, planes y plataforma traen el WhatsApp en el HTML (H-108, univia-landing#108 · RN-1 · RN-5 · ADR 0003).

Escenario: specs/spec/escenarios/whatsapp.feature «WhatsApp sin JS en inicio, planes y plataforma» (repo privado
univia-landing-specs). Sin JS (o si `landing.js` falla antes de pintar el contacto) los `.js-wa` deben abrir WhatsApp
y la tarjeta y el pie deben mostrar el número: todo eso tiene que venir ya escrito en el HTML.

El número y el saludo se leen de `landing.js` (`CONTACTO` y `var saludo`), nunca se escriben aquí. Las pruebas de
H-100 (`test_whatsapp.py`) siguen sin cambios.
"""

import html
import re
import unittest
from urllib.parse import quote

from tests.estaticas import sitio

# Cuántos `.js-wa` tiene cada página: «Escríbenos por WhatsApp» (solo inicio), «Abrir chat» y el flotante.
# [H-NOS] suma /nosotros/: intro, banda, tarjeta de contacto («Abrir chat») y flotante (4)
# Ajustado con OK de Joy (2026-12-21, H-VIS-1): inicio 4, planes 3, plataforma 3
PAGINAS = {"/": 4, "/planes/": 3, "/plataforma/": 3, "/nosotros/": 4}
ETIQUETA_A = re.compile(r"<a\b[^>]*>", re.S)
CLASE = re.compile(r'\bclass="([^"]*)"')
HREF = re.compile(r'\bhref="([^"]*)"')
SALUDO = re.compile(r"var saludo='([^']*)';")


def pagina(camino: str):
	hallada = next((p for p in sitio.paginas() if sitio.ruta(p) == camino), None)
	if hallada is None:  # [H-NOS] falla con aserción (no StopIteration) si la página aún no existe
		raise AssertionError(f"No existe la página {camino}")
	return hallada


def hrefs_js_wa(camino: str) -> list[str]:
	"""`href` de cada `<a>` con la clase `js-wa`, en orden, tal como viene en el HTML (entidades resueltas)."""
	salida = []
	for etiqueta in ETIQUETA_A.findall(sitio.leer(pagina(camino))):
		clase = CLASE.search(etiqueta)
		if clase and "js-wa" in clase.group(1).split():
			href = HREF.search(etiqueta)
			salida.append(html.unescape(href.group(1)) if href else None)
	return salida


def texto_de(camino: str, id_: str) -> str | None:
	"""Texto del elemento con ese id (sin etiquetas internas, entidades resueltas); None si no existe."""
	m = re.search(rf'<(\w+)\b[^>]*\bid="{id_}"[^>]*>(.*?)</\1>', sitio.leer(pagina(camino)), re.S)
	return html.unescape(re.sub(r"<[^>]+>", "", m.group(2))) if m else None


def saludo() -> str:
	"""El saludo con el que `landing.js` arma los `.js-wa` (H-108 criterios 1 y 6: se lee, no se copia)."""
	m = SALUDO.search(sitio.landing_js())
	if not m:
		raise AssertionError("No se encontró `var saludo='...'` en assets/js/landing.js")
	return m.group(1)


def encode_uri_component(texto: str) -> str:
	"""Lo mismo que `encodeURIComponent` de JS (deja sin codificar A-Z a-z 0-9 - _ . ! ~ * ' ( ))."""
	return quote(texto, safe="-_.!~*'()")


class TestEnlacesSinJS(unittest.TestCase):
	# H-108 criterio 1 · los 7 `.js-wa` llevan en el HTML el mismo `href` que les pone landing.js
	def test_1_js_wa_con_numero_y_saludo_en_el_html(self):
		esperado = f"https://wa.me/{sitio.contacto()['whatsapp']}?text={encode_uri_component(saludo())}"
		for camino, cuantos in PAGINAS.items():
			with self.subTest(pagina=camino):
				hrefs = hrefs_js_wa(camino)
				self.assertEqual(len(hrefs), cuantos, f"{camino}: se esperaban {cuantos} .js-wa en el HTML")
				malos = [f"n.º {i + 1}: {h!r}" for i, h in enumerate(hrefs) if h != esperado]
				self.assertEqual(malos, [], f"{camino}: .js-wa sin el enlace a WhatsApp en el HTML (esperado {esperado!r})")

	# H-108 criterio 6 · el `?text=` del HTML es encodeURIComponent(saludo) de landing.js (M3 y M7 lo rompen)
	def test_6_text_del_html_es_el_saludo_de_landing_js(self):
		esperado = encode_uri_component(saludo())
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				textos = [(h or "").partition("?text=")[2] for h in hrefs_js_wa(camino)]
				self.assertTrue(textos)
				malos = [f"n.º {i + 1}: {t!r}" for i, t in enumerate(textos) if t != esperado]
				self.assertEqual(malos, [], f"{camino}: el ?text= del HTML no es el saludo de landing.js ({esperado!r})")

	# H-108 criterio 6 · control: la codificación de la prueba es la de encodeURIComponent
	def test_6_control_encode_uri_component(self):
		self.assertEqual(encode_uri_component("Hola, más (demo)! ~*'"), "Hola%2C%20m%C3%A1s%20(demo)!%20~*'")


class TestTextosSinJS(unittest.TestCase):
	# H-108 criterio 2 · whatsapp.feature «el número visible es el mismo»: #wa-val ya trae el número en el HTML
	def test_2_wa_val_con_el_numero_visible(self):
		visible = sitio.contacto()["whatsappVisible"]
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				texto = texto_de(camino, "wa-val")
				self.assertIsNotNone(texto, f"{camino}: no hay #wa-val")
				self.assertEqual(texto.strip(), visible, f"{camino}: #wa-val dice {texto!r} en el HTML")

	# H-108 criterio 2 · #foot-contact = «whatsappVisible · correo», el mismo texto que pone landing.js
	def test_2_pie_con_numero_y_correo(self):
		c = sitio.contacto()
		esperado = f"{c['whatsappVisible']} · {c['correo']}"
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				texto = texto_de(camino, "foot-contact")
				self.assertIsNotNone(texto, f"{camino}: no hay #foot-contact")
				self.assertEqual(texto.strip(), esperado, f"{camino}: #foot-contact dice {texto!r} en el HTML")


if __name__ == "__main__":
	unittest.main()
