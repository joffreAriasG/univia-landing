"""Halo de foco por teclado en el WhatsApp flotante (H-173, univia-landing#173 · CU-2).

Propuesta: specs/diseno/foco-whatsapp-flotante-2026-12-24.md (repo privado univia-landing-specs).
La red externa va bloqueada (ADR 0007).
"""

import re
import unittest
from pathlib import Path

from tests.navegador.servidor import PruebaEnNavegador

CSS = Path(__file__).resolve().parents[2] / "assets" / "css"
PAGINAS = ("/blog/que-es-el-ats/", "/planes/")  # blog.css y landing.css
# (--bg, --ink)
COLORES = {"light": ("rgb(233, 229, 220)", "rgb(38, 38, 38)"), "dark": ("rgb(28, 28, 28)", "rgb(233, 229, 220)")}
SOMBRA = "rgba(0, 0, 0, 0.25) 0px 10px 24px 0px"  # la de hoy
ESTILO = """e => { const s = getComputedStyle(e);
	return {sombra: s.boxShadow, anillo: [s.outlineWidth, s.outlineStyle, s.outlineColor, s.outlineOffset].join(' '),
		radio: s.borderRadius, caja: [e.offsetWidth, e.offsetHeight, s.right, s.bottom]}; }"""


class TestFocoDelFlotante(PruebaEnNavegador):
	# CU-2 · H-173 criterios 1 a 4
	def test_halo_del_fondo_con_foco_por_teclado(self):
		self.pagina.set_viewport_size({"width": 375, "height": 667})
		for modo, (fondo, tinta) in COLORES.items():
			self.pagina.emulate_media(color_scheme=modo)
			for camino in PAGINAS:
				with self.subTest(pagina=camino, modo=modo):
					self.abrir(camino)
					self.pagina.wait_for_load_state("load")
					sin_foco = self.pagina.eval_on_selector(".wa-float", ESTILO)
					self.assertEqual(sin_foco["sombra"], SOMBRA)
					# Tab real y vuelta con Shift+Tab: así el navegador aplica :focus-visible
					self.pagina.focus(".wa-float")
					self.pagina.keyboard.press("Tab")
					self.pagina.keyboard.press("Shift+Tab")
					self.assertTrue(self.pagina.eval_on_selector(".wa-float", "e => e.matches(':focus-visible')"))
					self.pagina.wait_for_timeout(300)  # termina la transición del botón
					con_foco = self.pagina.eval_on_selector(".wa-float", ESTILO)
					self.assertEqual(con_foco["anillo"], f"3px solid {tinta} 3px")
					self.assertEqual(con_foco["radio"], "50%")
					self.assertEqual(con_foco["caja"], [52, 52, "14px", "14px"])
					self.assertEqual(con_foco["sombra"], f"{fondo} 0px 0px 0px 3px, {SOMBRA}")

	# CU-2 · H-173 criterio 5
	def test_la_regla_es_identica_en_los_dos_css(self):
		reglas = {}
		for nombre in ("blog.css", "landing.css"):
			texto = (CSS / nombre).read_text(encoding="utf-8")
			reglas[nombre] = re.findall(r"^\.wa-float:focus-visible\{[^}]*\}", texto, re.M)
			with self.subTest(css=nombre):
				self.assertEqual(len(reglas[nombre]), 1, f"Falta la regla de foco en {nombre}")
		self.assertEqual(reglas["blog.css"], reglas["landing.css"])


if __name__ == "__main__":
	unittest.main()
