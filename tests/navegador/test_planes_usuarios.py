"""Planes: usuarios incluidos y 1 empresa (RUC) por plan (H-RN11 · RN-11 · RN-1 · ADR 0003).

Escenarios propuestos E2 y E3 de la historia H-RN11 (repo privado univia-landing-specs). Textos aprobados:
specs/textos/planes-usuarios-rn11.md. `usuarios` sale de window.__univia.PLANES, nunca escrito en la prueba.
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

TARJETAS = """() => [...document.querySelectorAll('#plans .plan')].map((c, i) => { const p = window.__univia.PLANES[i];
	return {id: p.id, usuarios: p.usuarios, texto: c.innerText}; })"""
FILAS = """() => [...document.querySelectorAll('#plan-table tr')].map(tr =>
	[...tr.querySelectorAll('th, td')].map(c => c.innerText.trim()))"""


class TestUsuariosEnTarjetas(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-RN11 criterio 2 · inicio y planes, mensual y anual
	def test_cada_tarjeta_muestra_usuarios_y_una_empresa(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
				self.pagina.click(boton)
				tarjetas = self.pagina.evaluate(TARJETAS)
				self.assertEqual(len(tarjetas), 4)
				for t in tarjetas:
					with self.subTest(pagina=camino, modo=modo, plan=t["id"]):
						self.assertIsInstance(t["usuarios"], int, "PLANES no declara `usuarios`")
						self.assertIn(f"{t['usuarios']} usuarios incluidos · 1 empresa (RUC)", t["texto"].split("\n"))


class TestUsuariosEnLaTabla(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-RN11 criterio 3
	def test_filas_de_usuarios_y_empresas(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plan-table tr")
		filas = {f[0]: f[1:] for f in self.pagina.evaluate(FILAS)}
		usuarios = self.pagina.evaluate("() => window.__univia.PLANES.map(p => String(p.usuarios))")
		self.assertEqual(filas.get("Usuarios incluidos"), usuarios)
		self.assertEqual(filas.get("Empresas (RUC) incluidas"), ["1"] * 4)


if __name__ == "__main__":
	unittest.main()
