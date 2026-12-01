"""Tarjetas de planes en el navegador (H-35, univia-landing#35).

Escenario: specs/spec/escenarios/precios.feature «la tarjeta de cada plan se arma desde PLANES».
"""

import unittest

from tests.estaticas import sitio
from tests.navegador.servidor import PruebaEnNavegador


class TestTarjetasDePlanes(PruebaEnNavegador):
	def tarjetas(self) -> list[dict]:
		self.pagina.wait_for_selector("#plans .plan")
		return self.pagina.eval_on_selector_all(
			"#plans .plan",
			"cs => cs.map(c => ({nombre: c.querySelector('h3').innerText, precio: c.querySelector('.price').innerText}))",
		)

	# RN-1 · RN-8 · H-35 criterio 3 · precios.feature «la tarjeta de cada plan se arma desde PLANES»
	def test_mensual_4_tarjetas_con_precio_de_planes_e_iva(self):
		self.abrir("/planes/")
		tarjetas = self.tarjetas()
		self.assertEqual([t["nombre"] for t in tarjetas], ["Univia Start", "Univia Smart", "Univia Next", "Univia One"])
		for t, plan in zip(tarjetas, sitio.planes().values()):
			with self.subTest(plan=t["nombre"]):
				self.assertIn(sitio.usd(plan["mensual"]), t["precio"])
				self.assertIn("+ IVA", t["precio"])

	# RN-8 · RN-10 · H-35 criterio 3 · con el interruptor de pago anual
	def test_anual_4_tarjetas_con_descuento_e_iva(self):
		self.abrir("/planes/")
		self.pagina.click("#bill-y")
		tarjetas = self.tarjetas()
		for t, plan in zip(tarjetas, sitio.planes().values()):
			anual = round(plan["mensual"] * 12 * (100 - plan["dto"])) / 100
			with self.subTest(plan=t["nombre"]):
				self.assertIn(sitio.usd(anual), t["precio"])
				self.assertIn("+ IVA", t["precio"])


class TestTablaComparativa(PruebaEnNavegador):
	# RN-8 · H-35 (extensión del criterio 3, propuesta en la parada 2) · tabla «Compara los planes» de /planes/
	def test_cada_fila_con_precios_dice_iva(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plan-table tr")
		filas = self.pagina.eval_on_selector_all("#plan-table tr", "trs => trs.map(tr => tr.innerText)")
		sin_iva = [" | ".join(f.split()) for f in filas if "$" in f and "IVA" not in f and "implementaci" not in f.lower()]
		self.assertEqual(sin_iva, [], "Filas de la tabla con precios sin «+ IVA»")

	# RN-3 · H-38 criterio 4 · Smart destacado sin el sello «Más elegido…»
	def test_smart_destacado_sin_sello(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan")
		destacadas = self.pagina.eval_on_selector_all(
			"#plans .plan.featured",
			"cs => cs.map(c => ({nombre: c.querySelector('h3').innerText, sello: c.querySelector('.tag')?.innerText || ''}))",
		)
		self.assertEqual([d["nombre"] for d in destacadas], ["Univia Smart"])
		self.assertEqual(destacadas[0]["sello"], "", "Smart todavía lleva un sello")


if __name__ == "__main__":
	unittest.main()
