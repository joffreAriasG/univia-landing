"""Planes: en «Pago anual» cada tarjeta mantiene su implementación (H-53, univia-landing#53 · RN-1 · ADR 0003).

Escenario: precios.feature «el pago anual muestra la implementación y el ahorro» (repo privado univia-landing-specs).
Texto aprobado: specs/textos/planes-h53.md. Los montos se leen de PLANES en la página; no se escriben aquí.
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

# Por tarjeta: id y texto del plan según PLANES, y todo el texto visible de la tarjeta.
TARJETAS = """() => { const u = window.__univia;
	return [...document.querySelectorAll('#plans .plan')].map((c, i) => ({
		id: u.PLANES[i].id, impl: u.PLANES[i].impl, usdImpl: u.usd(u.PLANES[i].impl), texto: c.innerText})); }"""


class TestAnualMantieneImplementacion(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-53 criterio 4
	def test_cada_tarjeta_anual_muestra_su_implementacion(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan")
		self.pagina.click("#bill-y")
		tarjetas = self.pagina.evaluate(TARJETAS)
		self.assertEqual(len(tarjetas), 4)
		for t in tarjetas:
			with self.subTest(plan=t["id"]):
				esperado = (f"implementación de {t['usdImpl']} + IVA (pago único)" if t["impl"]
					else "Sin costo de implementación")
				self.assertIn(esperado, t["texto"], f"En Pago anual, la tarjeta {t['id']} no dice «{esperado}»")


if __name__ == "__main__":
	unittest.main()
