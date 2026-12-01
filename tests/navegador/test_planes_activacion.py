"""Planes: activación, tiempo y capacitación en tarjetas y tabla (H-ACT criterios 3 y 4 · RN-1 · RN-12).

Reemplaza las pruebas de H-53 sobre implementación anual y días y horas. Las cifras se leen de PLANES en la página.
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

TARJETAS = """() => { const u = window.__univia;
	return [...document.querySelectorAll('#plans .plan')].map((c, i) => { const p = u.PLANES[i];
		return {id: p.id, activacion: p.activacion === undefined ? null : u.usd(p.activacion),
			horas: p.horasActivacion ?? null, capacitacion: p.capacitacion ?? null, texto: c.innerText}; }); }"""
FILAS = """() => [...document.querySelectorAll('#plan-table tr')].map(tr =>
	[...tr.querySelectorAll('th, td')].map(c => c.innerText.replaceAll('\u00a0', ' ').trim()))"""


class TestTarjetas(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-ACT criterio 3 · inicio y planes, mensual y anual
	def test_cada_tarjeta_muestra_activacion_tiempo_y_capacitacion(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
				self.pagina.click(boton)
				tarjetas = self.pagina.evaluate(TARJETAS)
				self.assertEqual(len(tarjetas), 4)
				for t in tarjetas:
					with self.subTest(pagina=camino, modo=modo, plan=t["id"]):
						self.assertIsNotNone(t["activacion"], "PLANES no declara `activacion`")
						lineas = t["texto"].split("\n")
						self.assertIn(f"+ activación {t['activacion']} + IVA*, pago único", lineas)  # H-TAR
						self.assertIn(f"{t['horas']} h de activación", lineas)  # H-TAR
						self.assertIn(f"{t['capacitacion']} h de capacitación incluidas", lineas)


class TestTabla(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-ACT criterio 4
	def test_filas_de_activacion_y_total_anual_sin_activacion(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plan-table tr")
		filas = {f[0]: f[1:] for f in self.pagina.evaluate(FILAS)}
		esperado = self.pagina.evaluate("""() => { const u = window.__univia, P = u.PLANES; return {
			'Activación (pago único, + IVA)': P.map(p => u.usd(p.activacion ?? 0)),
			'Horas de activación': P.map(p => p.horasActivacion + ' horas'),
			'Capacitación incluida': P.map(p => p.capacitacion + ' horas'),
			'Total anual con descuento (+ IVA)': P.map(p => u.usd(u.anual(p)))}; }""")
		for nombre, valores in esperado.items():
			with self.subTest(fila=nombre):
				self.assertEqual(filas.get(nombre), valores)


if __name__ == "__main__":
	unittest.main()
