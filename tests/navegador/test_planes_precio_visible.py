"""Planes: el precio de entrada se ve sin bajar (H-53, univia-landing#53 · RN-1 · RN-8).

Escenario: precios.feature «el precio de entrada se ve sin bajar» (repo privado univia-landing-specs).
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

# Posición en coordenadas del documento (scroll incluido), sin hacer scroll.
FONDOS = """() => { const y = window.scrollY, f = e => Math.round(e.getBoundingClientRect().bottom + y);
	const start = document.querySelector('#plans .plan');
	return {precio: f(start.querySelector('.price')), selector: f(document.querySelector('.billing'))}; }"""


class TestPrecioVisibleMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	# H-53 criterio 1
	def test_precio_de_start_y_selector_en_el_primer_pantallazo(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan .price")
		fondos = self.pagina.evaluate(FONDOS)
		for nombre, fondo in fondos.items():
			with self.subTest(elemento=nombre):
				self.assertLessEqual(fondo, self.alto,
					f"El {nombre} de Start termina en {fondo} px y el pantallazo mide {self.alto} px")


if __name__ == "__main__":
	unittest.main()
