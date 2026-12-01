"""Planes: un solo encabezado «Planes y precios» y la nota de IVA bajo el H1 (H-53, univia-landing#53 · RN-8).

Escenario: precios.feature «el precio de entrada se ve sin bajar» (repo privado univia-landing-specs).
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

NOTA = "Precios en dólares + IVA. Cada plan incluye todo lo del anterior."

# Textos de encabezados (h1 a h3) y de etiquetas de sección (.eyebrow) que contienen «Planes y precios»
# (el H1 «Planes y precios de Univia» cuenta como la única aparición).
TITULOS = """() => [...document.querySelectorAll('main h1, main h2, main h3, main .eyebrow')]
	.map(e => e.textContent.trim()).filter(t => t.toLowerCase().includes('planes y precios'))"""

SIGUIENTE_AL_H1 = "() => { const s = document.querySelector('main h1').nextElementSibling; return s ? s.textContent.trim() : null; }"


class TestEncabezadoPlanes(PruebaEnNavegador):
	ancho, alto = 375, 812

	# H-53 criterio 2
	def test_planes_y_precios_aparece_una_sola_vez_como_encabezado(self):
		self.abrir("/planes/")
		self.assertEqual(len(self.pagina.evaluate(TITULOS)), 1,
			"«Planes y precios» debe aparecer una sola vez como encabezado o etiqueta de sección")

	# H-53 criterio 2
	def test_la_nota_de_iva_va_justo_bajo_el_h1(self):
		self.abrir("/planes/")
		self.assertEqual(self.pagina.evaluate(SIGUIENTE_AL_H1), NOTA)


if __name__ == "__main__":
	unittest.main()
