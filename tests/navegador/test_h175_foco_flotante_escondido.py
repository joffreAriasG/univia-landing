"""El WhatsApp flotante escondido reaparece con el foco por teclado (H-175, univia-landing#175 · CU-2).

Propuesta: specs/diseno/foco-flotante-escondido-2026-12-24.md (repo privado univia-landing-specs).
La red externa va bloqueada (ADR 0007).
"""

import re
import unittest
from pathlib import Path

from tests.navegador.servidor import PruebaEnNavegador

CSS = Path(__file__).resolve().parents[2] / "assets" / "css"
PAGINAS = ("/", "/planes/", "/blog/que-es-el-ats/")
ESTADO = """e => { const s = getComputedStyle(e), r = e.getBoundingClientRect();
	const arriba = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
	return {away: e.classList.contains('away'), opacity: s.opacity, transform: s.transform, puntero: s.pointerEvents,
		pulsable: !!arriba && e.contains(arriba), anillo: [s.outlineWidth, s.outlineStyle].join(' '),
		sombra: s.boxShadow, caja: [e.offsetWidth, e.offsetHeight], tab: e.tabIndex, inerte: !!e.closest('[inert]'),
		visibilidad: s.visibility}; }"""
# espera a que terminen las transiciones del botón
QUIETO = "() => document.querySelector('.wa-float').getAnimations().length === 0"
# el control con foco no queda debajo del botón (o el botón ya no está)
LIBRE = """() => { const a = document.activeElement, r = a.getBoundingClientRect();
	const arriba = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
	return !!arriba && !arriba.closest('.wa-float'); }"""


class TestFocoDelFlotanteEscondido(PruebaEnNavegador):
	def estado(self):
		self.pagina.wait_for_function(QUIETO)
		return self.pagina.eval_on_selector(".wa-float", ESTADO)

	def llegar_con_tab(self, camino):
		"""Deja el foco en el botón con Tab real y `.away` puesto. El `.away` se fija a mano para no depender
		del scroll: qué lo pone es asunto del JS, que no cambia."""
		self.abrir(camino)
		self.pagina.wait_for_load_state("load")
		# control anterior al botón en el orden de Tab
		self.pagina.focus(".wa-float")
		self.pagina.keyboard.press("Shift+Tab")
		self.pagina.evaluate("""() => { const f = document.querySelector('.wa-float');
			new MutationObserver(() => f.classList.contains('away') || f.classList.add('away'))
				.observe(f, {attributes: true, attributeFilter: ['class']});
			f.classList.add('away'); }""")
		self.pagina.keyboard.press("Tab")
		self.assertTrue(self.pagina.eval_on_selector(".wa-float", "e => e.matches(':focus-visible')"))

	# CU-2 · H-175 criterios 1, 2 y 5
	def test_con_foco_por_teclado_se_ve(self):
		self.pagina.set_viewport_size({"width": 375, "height": 667})
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.llegar_con_tab(camino)
				e = self.estado()
				self.assertTrue(e["away"])
				self.assertEqual((e["opacity"], e["transform"], e["puntero"], e["pulsable"]), ("1", "none", "auto", True))
				self.assertEqual((e["anillo"], e["caja"]), ("3px solid", [52, 52]))
				self.assertIn("0px 0px 0px 3px", e["sombra"])
				self.assertEqual((e["tab"], e["inerte"], e["visibilidad"]), (0, False, "visible"))

	# CU-2 · H-175 criterios 3, 4 y 5
	def test_sin_foco_sigue_escondido(self):
		self.pagina.set_viewport_size({"width": 375, "height": 667})
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.llegar_con_tab(camino)
				self.pagina.keyboard.press("Shift+Tab")
				e = self.estado()
				self.assertEqual((e["away"], e["opacity"], e["puntero"]), (True, "0", "none"))
				self.assertEqual((e["tab"], e["inerte"], e["visibilidad"]), (0, False, "visible"))
				self.pagina.wait_for_function(LIBRE)  # también tras el scroll suave

	# CU-2 · H-175 criterio 6
	def test_la_regla_es_identica_en_los_dos_css(self):
		reglas = {}
		for nombre in ("blog.css", "landing.css"):
			texto = (CSS / nombre).read_text(encoding="utf-8")
			reglas[nombre] = re.findall(r"^\.wa-float\.away:focus-visible\{[^}]*\}", texto, re.M)
			with self.subTest(css=nombre):
				self.assertEqual(len(reglas[nombre]), 1, f"Falta la regla de foco en {nombre}")
				self.assertGreater(texto.index(reglas[nombre][0]), texto.index(".wa-float.away{"))
		self.assertEqual(reglas["blog.css"], reglas["landing.css"])


if __name__ == "__main__":
	unittest.main()
