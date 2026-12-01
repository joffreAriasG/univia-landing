"""Planes: el botón anual dice hasta cuánto se ahorra (H-53, univia-landing#53 · RN-10 · ADR 0003).

Escenario: precios.feature «el pago anual muestra la implementación y el ahorro» (repo privado univia-landing-specs).
Texto aprobado: specs/textos/planes-h53.md «Pago anual (hasta {maxDto} % menos)», con maxDto = mayor dto de PLANES
leído de window.__univia, sin cifra a mano.
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

DATOS = """() => ({max: Math.max(...window.__univia.PLANES.map(p => p.dto)),
	texto: document.getElementById('bill-y').textContent.trim()})"""


PAGINAS = ("/", "/planes/")  # el inicio comparte el selector con /planes/


class TestSelectorAnual(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-53 criterio 6
	def test_el_boton_anual_dice_hasta_cuanto_se_ahorra(self):
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.abrir(camino)
				self.pagina.wait_for_selector("#plans .plan")
				datos = self.pagina.evaluate(DATOS)
				self.assertEqual(datos["texto"], f"Pago anual (hasta {datos['max']} % menos)")

	# H-53 criterio 6 · el texto no cambia al elegir el pago anual
	def test_el_texto_del_boton_se_mantiene_al_elegirlo(self):
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.abrir(camino)
				self.pagina.wait_for_selector("#plans .plan")
				self.pagina.click("#bill-y")
				datos = self.pagina.evaluate(DATOS)
				self.assertEqual(datos["texto"], f"Pago anual (hasta {datos['max']} % menos)")


if __name__ == "__main__":
	unittest.main()
