"""Planes: lo que aún no se entrega aparece como «Próximamente» (H-MOD criterio 2 · RN-2).

Escenario: precios.feature «lo que aún no se entrega se marca "Próximamente"» (repo privado univia-landing-specs).
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

TARJETAS = """() => [...document.querySelectorAll('#plans .plan')].map((c, i) => ({
	id: window.__univia.PLANES[i].id,
	titulo: c.querySelector('.pronto-titulo')?.innerText.trim() ?? null,
	pronto: [...c.querySelectorAll('ul.pronto li')].map(li => li.innerText.trim()),
	incluidos: [...c.querySelectorAll('ul:not(.pronto) li')].map(li => li.innerText.trim())}))"""
ESPERADO = ["RR. HH.: reclutamiento, asistencia, turnos y evaluaciones", "Nómina"]


class TestProximamente(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-MOD criterio 2 · inicio y planes, mensual y anual
	def test_next_separa_lo_que_viene(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
				self.pagina.click(boton)
				for t in self.pagina.evaluate(TARJETAS):
					es_next = t["id"] == "next"
					with self.subTest(pagina=camino, modo=modo, plan=t["id"]):
						self.assertEqual(t["pronto"], ESPERADO if es_next else [])
						self.assertEqual((t["titulo"] or "").lower(), "próximamente, sin costo extra en next" if es_next else "")
						self.assertEqual(set(t["incluidos"]) & set(ESPERADO), set())


if __name__ == "__main__":
	unittest.main()
