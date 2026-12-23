"""El contacto no ofrece sin JavaScript un formulario que no envía (H-161, univia-landing#161 · RN-4, RN-5).

Historia: specs/spec/historias/H-161-contacto-sin-javascript.md (repo privado univia-landing-specs), criterio 6 y la
parte estática del criterio 10. Escenarios propuestos A y C de la historia. El comportamiento está en
tests/navegador/test_h161_contacto_sin_javascript.py.
"""

import re
import unittest
from html.parser import HTMLParser

from tests.estaticas import sitio

PAGINAS = {
	"/": "index.html",
	"/planes/": "planes/index.html",
	"/plataforma/": "plataforma/index.html",
	"/nosotros/": "nosotros/index.html",
}


class Contacto(HTMLParser):
	"""Los `<style>` que están dentro de un `<noscript>` del `<head>`, y los atributos de `form#lead`."""

	def __init__(self):
		super().__init__(convert_charrefs=True)
		self.pila, self.estilos, self.formularios = [], [], []

	def handle_starttag(self, tag, attrs):
		if tag == "form" and dict(attrs).get("id") == "lead":
			self.formularios.append(dict(attrs))
		if tag in ("head", "noscript", "style"):
			self.pila.append(tag)

	def handle_endtag(self, tag):
		if tag in self.pila:
			while self.pila.pop() != tag:
				pass

	def handle_data(self, data):
		if self.pila[-3:] == ["head", "noscript", "style"]:
			self.estilos.append(data)


def leer(archivo: str) -> Contacto:
	lector = Contacto()
	lector.feed(sitio.leer(sitio.RAIZ / archivo))
	return lector


def oculta_el_formulario(css: str) -> bool:
	"""Alguna regla que esconde el formulario (`#lead` o `form.lead`): `display:none` o `visibility:hidden`.

	Se aceptan las dos porque con `display:none` el `#agenda` de dentro no tiene caja y el salto del criterio 3 no se
	mueve; lo que se ve, recibe foco o se anuncia lo comprueba la prueba de navegador.
	"""
	for selectores, cuerpo in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
		if re.search(r"(display\s*:\s*none|visibility\s*:\s*hidden)", cuerpo):
			if any(re.search(r"(#lead|form\.lead)(?![\w-])\s*$", s.strip()) for s in selectores.split(",")):
				return True
	return False


class TestContactoSinJavaScript(unittest.TestCase):
	# RN-4 · H-161 criterio 6 · la regla va en el <head>, dentro de <noscript>: solo actúa sin JavaScript y antes de pintar
	def test_6_las_4_paginas_ocultan_el_formulario_sin_javascript_desde_el_head(self):
		for camino, archivo in PAGINAS.items():
			with self.subTest(pagina=camino):
				self.assertTrue(oculta_el_formulario("\n".join(leer(archivo).estilos)),
					f"{camino}: falta en el <head> un <noscript><style> que esconda form#lead")

	# RN-4 · H-161 criterio 10 (parte estática) · un envío nativo nunca pone los campos en la dirección
	def test_10_las_4_paginas_declaran_method_post(self):
		for camino, archivo in PAGINAS.items():
			with self.subTest(pagina=camino):
				formularios = leer(archivo).formularios
				self.assertEqual(len(formularios), 1, f"{camino}: debe haber un solo form#lead")
				self.assertEqual((formularios[0].get("method") or "").lower(), "post",
					f'{camino}: form#lead no declara method="post" (un envío nativo iría por GET)')


if __name__ == "__main__":
	unittest.main()
