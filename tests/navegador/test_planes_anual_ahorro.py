"""Planes: en «Pago anual» cada tarjeta dice cuánto se ahorra (H-53, univia-landing#53 · RN-1 · RN-8 · RN-10 · ADR 0003).

Escenario: precios.feature «el pago anual muestra la implementación y el ahorro» (repo privado univia-landing-specs).
Texto aprobado: specs/textos/planes-h53.md «Ahorras {usd(mensual×12 − anual)} al año + IVA». El ahorro se calcula
con anual() y usd() de landing.js (expuestos en window.__univia), en centavos para que cuadre con el total mostrado.
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

TARJETAS = """() => { const u = window.__univia;
	return [...document.querySelectorAll('#plans .plan')].map((c, i) => { const p = u.PLANES[i];
		const centavos = Math.round(p.mensual * 12 * 100) - Math.round(u.anual(p) * 100);
		return {id: p.id, esperado: 'Ahorras ' + u.usd(centavos / 100) + ' al año + IVA', texto: c.innerText}; }); }"""


class TestAnualMuestraAhorro(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-53 criterio 5
	def test_cada_tarjeta_anual_dice_cuanto_se_ahorra(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan")
		self.pagina.click("#bill-y")
		tarjetas = self.pagina.evaluate(TARJETAS)
		self.assertEqual(len(tarjetas), 4)
		for t in tarjetas:
			with self.subTest(plan=t["id"]):
				self.assertIn(t["esperado"], t["texto"], f"En Pago anual, la tarjeta {t['id']} no dice «{t['esperado']}»")

	# H-53 criterio 5 · sin fecha de vigencia (RN-9)
	def test_el_ahorro_no_lleva_fecha_de_vigencia(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan")
		self.pagina.click("#bill-y")
		for t in self.pagina.evaluate(TARJETAS):
			with self.subTest(plan=t["id"]):
				linea = next((l for l in t["texto"].split("\n") if l.startswith("Ahorras")), "")
				self.assertTrue(linea, f"La tarjeta {t['id']} no tiene línea «Ahorras…»")
				self.assertNotRegex(linea, r"hasta|vigente|vence|20\d\d")


if __name__ == "__main__":
	unittest.main()
