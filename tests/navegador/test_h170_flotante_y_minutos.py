"""WhatsApp flotante visible y minutos de lectura iguales (H-170, univia-landing#170 · CU-2, CU-4).

Historia: specs/spec/historias/H-170-whatsapp-flotante-y-minutos-de-lectura.md y specs/diseno/h170-borde-whatsapp-2026-12-23.md
(repo privado univia-landing-specs). La red externa va bloqueada (ADR 0007).
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

ARTICULOS = (
	"cierre-contable-mensual", "como-elegir-un-erp", "control-de-inventario", "excel-o-erp",
	"notas-de-credito-y-retenciones", "que-es-el-ats", "que-es-un-erp",
)
PAGINAS = ("/blog/que-es-el-ats/", "/planes/")  # blog.css y landing.css
VENTANAS = {375: 667, 1440: 900}
FONDO = {"light": "rgb(233, 229, 220)", "dark": "rgb(28, 28, 28)"}  # --bg
# ancho: (lado, separación derecha e inferior), los de hoy
CAJA = {375: (52, "14px"), 1440: (58, "20px")}
BOTON = """e => { const s = getComputedStyle(e);
	return {bordes: ['Top', 'Right', 'Bottom', 'Left'].map(l => [s['border' + l + 'Width'], s['border' + l + 'Style'],
		s['border' + l + 'Color']].join(' ')), caja: [e.offsetWidth, e.offsetHeight, s.right, s.bottom]}; }"""
# minutos que da el artículo sin las palabras del índice del celular, a 200 por minuto
MINUTOS_SIN_INDICE = """() => { const i = document.querySelector('#prose .toc-mobile'), antes = i.style.display;
	i.style.display = 'none';
	const n = document.getElementById('prose').innerText.trim().split(/\\s+/).length;
	i.style.display = antes;
	return Math.max(1, Math.round(n / 200)) + ' min de lectura'; }"""


class TestBordeDelFlotante(PruebaEnNavegador):
	# CU-2, CU-4 · H-170 criterios 1, 2 y 3
	def test_borde_del_color_del_fondo_sin_cambiar_la_caja(self):
		for modo, color in FONDO.items():
			self.pagina.emulate_media(color_scheme=modo)
			for ancho, alto in VENTANAS.items():
				self.pagina.set_viewport_size({"width": ancho, "height": alto})
				for camino in PAGINAS:
					with self.subTest(pagina=camino, modo=modo, ancho=ancho):
						self.abrir(camino)
						self.pagina.wait_for_load_state("load")
						boton = self.pagina.eval_on_selector(".wa-float", BOTON)
						lado, margen = CAJA[ancho]
						self.assertEqual(boton["caja"], [lado, lado, margen, margen])
						self.assertEqual(boton["bordes"], [f"2px solid {color}"] * 4)


class TestMinutosDeLectura(PruebaEnNavegador):
	# CU-4 · H-170 criterios 6 y 7
	def test_mismos_minutos_en_celular_y_escritorio_sin_contar_el_indice(self):
		for slug in ARTICULOS:
			with self.subTest(articulo=slug):
				minutos, esperados = {}, {}
				for ancho, alto in VENTANAS.items():
					self.pagina.set_viewport_size({"width": ancho, "height": alto})
					self.abrir(f"/blog/{slug}/")
					self.pagina.wait_for_load_state("load")
					minutos[ancho] = self.pagina.inner_text("#rt")
					esperados[ancho] = self.pagina.evaluate(MINUTOS_SIN_INDICE)
				self.assertEqual(minutos[375], minutos[1440], "Los minutos cambian con el ancho")
				self.assertEqual(minutos, esperados, "El índice cuenta en los minutos")


if __name__ == "__main__":
	unittest.main()
