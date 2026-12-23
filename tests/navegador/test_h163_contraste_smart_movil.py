"""La tarjeta Smart se lee en el inicio móvil (H-163, univia-landing#163 · RN-11 · CU-1).

Historia: specs/spec/historias/H-163-contraste-tarjeta-smart.md (repo privado univia-landing-specs), criterios 1 a 3.
Diseño: specs/diseno/h163-contraste-tarjeta-smart-2026-12-23.md. El contraste se mide como en
`test_vis_navegador.py` (`CONTRASTE_SMART`), que solo mira a 1440 px. La red externa va bloqueada (ADR 0007).
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador
from tests.navegador.test_vis_navegador import CONTRASTE_SMART

GRIS_EN_SMART = "rgb(191, 191, 189)"  # #bfbfbd
GRIS_APAGADO = "rgb(85, 84, 79)"  # --muted en modo claro
MODOS = (("mensual", "#bill-m"), ("anual", "#bill-y"))

# Color de cada tramo de texto de la línea de usuarios y empresa (primer elemento de `ul.datos`) de cada tarjeta
LINEAS = """() => [...document.querySelectorAll('#plans .plan')].map(c => {
	const li = c.querySelector('ul.datos li');
	const tramos = [li, ...li.querySelectorAll('*')].filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
	return {plan: c.querySelector('h3').textContent.trim(), destacada: c.classList.contains('featured'),
		texto: li.textContent.trim(), visible: li.getClientRects().length > 0,
		colores: [...new Set(tramos.map(e => getComputedStyle(e).color))]}; })"""


class _Base(PruebaEnNavegador):
	def cargar(self, camino: str, ancho: int):
		self.pagina.set_viewport_size({"width": ancho, "height": 812})
		self.abrir(camino)
		self.pagina.wait_for_function("document.querySelectorAll('#plans .plan').length === 4")

	def cada_modo(self):
		for modo, boton in MODOS:
			self.pagina.click(boton)
			yield modo

	def linea_de_smart(self) -> dict:
		destacadas = [l for l in self.pagina.evaluate(LINEAS) if l["destacada"]]
		self.assertEqual(len(destacadas), 1, destacadas)
		linea = destacadas[0]
		self.assertEqual(linea["plan"], "Univia Smart")
		self.assertIn("usuarios · 1 empresa (RUC)", linea["texto"])
		self.assertTrue(linea["visible"], "La línea de usuarios de Smart no se ve")
		return linea

	def revisar_linea_de_smart(self, ancho: int):
		self.cargar("/", ancho)
		for modo in self.cada_modo():
			linea = self.linea_de_smart()
			medidas = self.pagina.evaluate(CONTRASTE_SMART)
			ratios = [t["ratio"] for t in medidas["textos"] if "usuarios" in t["texto"]]
			with self.subTest(ancho=ancho, modo=modo, dato="color"):
				self.assertEqual(linea["colores"], [GRIS_EN_SMART], f"«{linea['texto']}» no sale en #bfbfbd")
			with self.subTest(ancho=ancho, modo=modo, dato="contraste"):
				self.assertTrue(ratios, f"CONTRASTE_SMART no midió la línea de usuarios: {medidas}")
				self.assertGreaterEqual(min(ratios), 4.5, f"«{linea['texto']}» queda bajo AA (4,5:1)")

	def revisar_todos_los_textos(self, camino: str):
		self.cargar(camino, 375)
		for modo in self.cada_modo():
			medidas = self.pagina.evaluate(CONTRASTE_SMART)
			with self.subTest(pagina=camino, modo=modo):
				self.assertEqual(medidas["fondoTarjeta"][:3], [38, 38, 38], "La tarjeta Smart no es grafito #262626")
				self.assertTrue(medidas["textos"])
				self.assertEqual([t for t in medidas["textos"] if t["ratio"] < 4.5], [], "Textos de Smart bajo AA (4,5:1)")


class TestLineaDeUsuariosDeSmart(_Base):
	# RN-11 · H-163 (criterio 1)
	def test_criterio_1_a_375(self):
		self.revisar_linea_de_smart(375)

	# RN-11 · H-163 (criterio 1): 760 px es el último ancho del resumen de celular
	def test_criterio_1_a_760(self):
		self.revisar_linea_de_smart(760)

	# RN-11 · H-163 (criterio 4): guarda, pasa también hoy; en escritorio ya sale en #bfbfbd
	def test_criterio_4_en_escritorio_sigue_igual(self):
		self.revisar_linea_de_smart(1440)


class TestTodosLosTextosDeSmart(_Base):
	# RN-11 · H-163 (criterio 2)
	def test_criterio_2_inicio_a_375(self):
		self.revisar_todos_los_textos("/")

	# RN-11 · H-163 (criterio 2): guarda, pasa también hoy
	def test_criterio_2_planes_a_375(self):
		self.revisar_todos_los_textos("/planes/")


class TestLasOtrasTarjetas(_Base):
	# RN-11 · H-163 (criterio 3): guarda, pasa también hoy
	def test_criterio_3_start_next_y_one_siguen_en_el_gris_de_hoy(self):
		self.cargar("/", 375)
		for modo in self.cada_modo():
			otras = [l for l in self.pagina.evaluate(LINEAS) if not l["destacada"]]
			self.assertEqual([l["plan"] for l in otras], ["Univia Start", "Univia Next", "Univia One"])
			for linea in otras:
				with self.subTest(modo=modo, plan=linea["plan"]):
					self.assertTrue(linea["visible"])
					self.assertEqual(linea["colores"], [GRIS_APAGADO])


if __name__ == "__main__":
	unittest.main()
