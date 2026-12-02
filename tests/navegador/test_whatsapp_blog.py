"""WhatsApp siempre a mano en el blog y los artículos (H-46, univia-landing#46 · RN-5 · ADR 0004).

Escenario: whatsapp.feature «WhatsApp desde el blog» (repo privado univia-landing-specs).
"""

import unittest

try:
	from playwright.sync_api import TimeoutError as TiempoAgotado
except ImportError:  # pragma: no cover  (sin Playwright, servidor.py salta estas pruebas)
	TiempoAgotado = TimeoutError

from tests.estaticas import sitio
from tests.navegador.test_whatsapp import PruebaWhatsApp

FLOTANTE = ".wa-float"
# #97: el flotante ya terminó de esconderse (la misma opacidad que mide `medir_flotante`).
SE_ESCONDIO = "() => { const f = document.querySelector('.wa-float'); return !f || +getComputedStyle(f).opacity <= .5; }"


def paginas_del_blog() -> list[str]:
	return [sitio.ruta(p) for p in sitio.paginas() if sitio.ruta(p).startswith("/blog/")]


class TestFlotanteEnBlogMovil(PruebaWhatsApp):
	ancho, alto = 375, 812

	def esperar_flotante(self, condicion: str, ms: int = 3000):
		"""Espera por condición hasta `ms` (#97); si vence, sigue y la aserción de la prueba decide."""
		try:
			self.pagina.wait_for_function(condicion, timeout=ms)
		except TiempoAgotado:
			pass

	def medir_flotante(self) -> dict | None:
		return self.pagina.evaluate(
			"""(sel) => {
				const f = document.querySelector(sel);
				if (!f) return null;
				const r = f.getBoundingClientRect(), s = getComputedStyle(f);
				return {visible: r.width > 0 && s.display !== 'none' && s.visibility !== 'hidden' && +s.opacity > .5,
					ancho: r.width, alto: r.height, derecha: r.right, abajo: r.bottom};
			}""",
			FLOTANTE,
		)

	# H-46 criterio 1 · el botón flotante en el blog y los 7 artículos
	def test_flotante_visible_en_todo_el_blog(self):
		paginas = paginas_del_blog()
		self.assertEqual(len(paginas), 8, "Se esperaban el índice del blog y 7 artículos")
		for camino in paginas:
			with self.subTest(pagina=camino):
				self.abrir(camino)
				f = self.medir_flotante()
				self.assertIsNotNone(f, "La página no tiene el botón flotante de WhatsApp")
				self.assertTrue(f["visible"], "El botón flotante está oculto al abrir la página")
				self.assertGreaterEqual(min(f["ancho"], f["alto"]), 44)
				self.assertLessEqual(f["derecha"], self.ancho)
				self.assertLessEqual(f["abajo"], self.alto)

	# H-46 criterio 2 · RN-5 · ADR 0004 · el flotante lleva la etiqueta de origen
	def test_flotante_con_etiqueta_de_origen(self):
		self.abrir("/blog/que-es-el-ats/?utm_source=meta&utm_campaign=meta-dic")
		self.assertEqual(self.pagina.locator(FLOTANTE).count(), 1, "La página no tiene el botón flotante de WhatsApp")
		mensaje = self.mensaje_al_tocar(FLOTANTE)
		self.assertTrue(mensaje.endswith("[ref: blog/que-es-el-ats · meta-dic]"), f"Mensaje: {mensaje!r}")

	# H-46 criterio 3 · no se duplica con la banda final
	def test_flotante_se_esconde_con_la_banda_final(self):
		self.abrir("/blog/que-es-el-ats/")
		self.assertEqual(self.pagina.locator(FLOTANTE).count(), 1, "La página no tiene el botón flotante de WhatsApp")
		self.pagina.locator(".cta-band").scroll_into_view_if_needed()
		self.esperar_flotante(SE_ESCONDIO)
		f = self.medir_flotante()
		self.assertFalse(f["visible"], "El botón flotante sigue a la vista junto a la banda final")


class TestFlotanteEnBlogEscritorio(TestFlotanteEnBlogMovil):
	ancho, alto = 1440, 900


if __name__ == "__main__":
	unittest.main()
