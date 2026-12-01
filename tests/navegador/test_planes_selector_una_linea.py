"""Planes: en móvil cada botón del selector de pago se lee en una sola línea (H-53, univia-landing#53 · RN-10).

Defecto visto a 375 px: «Pago anual (hasta 15 % menos)» se parte en dos líneas. Las líneas se cuentan sobre el texto
pintado (Range.getClientRects): el alto del botón no sirve porque el selector estira los dos por igual.
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

# Por botón: líneas reales del texto. Del selector: bordes en la pantalla y contenido que se salga de él.
SELECTOR = """async () => { await document.fonts.ready;
	const lineas = b => { const r = document.createRange(); r.selectNodeContents(b);
		return new Set([...r.getClientRects()].filter(c => c.width > 0).map(c => Math.round(c.top))).size; };
	const s = document.querySelector('.billing'), caja = s.getBoundingClientRect();
	return {botones: ['bill-m', 'bill-y'].map(id => { const b = document.getElementById(id), c = b.getBoundingClientRect();
			return {id, texto: b.textContent.trim(), lineas: lineas(b), sale: c.left < caja.left - 0.5 || c.right > caja.right + 0.5}; }),
		izquierda: caja.left, derecha: caja.right, pantalla: document.documentElement.clientWidth,
		sobra: s.scrollWidth - s.clientWidth}; }"""


class TestSelectorEnUnaLinea375(PruebaEnNavegador):
	ancho, alto = 375, 812

	# H-53 criterio 6 · cada botón en una línea y el selector dentro de la pantalla, con cada modo activo
	def test_botones_en_una_linea_sin_desbordar(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
				self.pagina.click(boton)
				s = self.pagina.evaluate(SELECTOR)
				for b in s["botones"]:
					with self.subTest(pagina=camino, modo=modo, boton=b["id"]):
						self.assertEqual(b["lineas"], 1,
							f"«{b['texto']}» se pinta en {b['lineas']} líneas a {self.ancho} px")
				with self.subTest(pagina=camino, modo=modo, que="desborde"):
					self.assertGreaterEqual(s["izquierda"], 0)
					self.assertLessEqual(s["derecha"], s["pantalla"] + 0.5, "El selector se sale de la pantalla")
					self.assertLessEqual(s["sobra"], 0, "El contenido no cabe dentro del selector")
					self.assertFalse(any(b["sale"] for b in s["botones"]), "Un botón se sale del selector")


class TestSelectorEnUnaLinea320(TestSelectorEnUnaLinea375):
	ancho, alto = 320, 640


if __name__ == "__main__":
	unittest.main()
