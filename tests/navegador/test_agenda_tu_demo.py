"""H-CTA criterio 6 · los botones de plataforma no se parten en el celular (hallazgo del disenador, 2026-12-01).

Revisión: specs/diseno/cta-agenda-tu-demo-2026-12-01.md (repo privado univia-landing-specs).
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador


class TestBotonesDePerfilesMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	def test_una_sola_linea_y_centrados(self):
		p = self.abrir("/plataforma/")
		botones = p.evaluate(
			"""[...document.querySelectorAll('#perfiles .btn')].map(b => {
				const s = getComputedStyle(b), lineas = Math.round(b.getBoundingClientRect().height / parseFloat(s.lineHeight || 24));
				return {texto: b.textContent.trim(), alto: b.getBoundingClientRect().height, desborda: b.scrollWidth > b.clientWidth + 1,
					rango: (() => { const r = document.createRange(); r.selectNodeContents(b); return r.getClientRects().length; })(),
					alineado: s.textAlign};
			})"""
		)
		self.assertEqual(len(botones), 2)
		for b in botones:
			with self.subTest(boton=b["texto"]):
				self.assertEqual(b["rango"], 1, f"«{b['texto']}» se parte en {b['rango']} líneas")
				self.assertFalse(b["desborda"])
				self.assertIn(b["alineado"], ("center", "-webkit-center"))


if __name__ == "__main__":
	unittest.main()
