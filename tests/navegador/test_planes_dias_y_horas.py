"""Planes: cada tarjeta dice en cuánto queda lista y cuántas horas de soporte incluye (H-53, univia-landing#53 · RN-1 · ADR 0003).

Escenario: precios.feature «cada tarjeta muestra sus días de implementación y sus horas de soporte» (repo privado
univia-landing-specs). Textos aprobados: specs/textos/planes-h53.md. `dias` y `horas` salen de window.__univia.PLANES.
Se busca solo en el texto de cada tarjeta (#plans .plan), no en la tabla de detalle, que ya trae estos datos.
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

TARJETAS = """() => [...document.querySelectorAll('#plans .plan')].map((c, i) => { const p = window.__univia.PLANES[i];
	return {id: p.id, dias: p.dias, horas: p.horas, texto: c.innerText}; })"""


def linea_de_dias(dias: int) -> str:
	if dias == 0:
		return "Implementación inmediata"
	return "Lista en 1 día laborable" if dias == 1 else f"Lista en {dias} días laborables"


class TestDiasYHoras(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-53 criterio 7 · inicio y planes, mensual y anual
	def test_cada_tarjeta_muestra_sus_dias_y_sus_horas(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
				self.pagina.click(boton)
				tarjetas = self.pagina.evaluate(TARJETAS)
				self.assertEqual(len(tarjetas), 4)
				for t in tarjetas:
					lineas = t["texto"].split("\n")
					esperadas = (("dias", linea_de_dias(t["dias"])),
						("horas", f"{t['horas']} h de soporte y capacitación incluidas"))
					for nombre, esperada in esperadas:
						with self.subTest(pagina=camino, modo=modo, plan=t["id"], linea=nombre):
							self.assertIn(esperada, lineas)


if __name__ == "__main__":
	unittest.main()
