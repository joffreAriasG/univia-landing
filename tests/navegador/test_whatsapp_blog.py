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
SE_VE = "() => { const f = document.querySelector('.wa-float'); return !!f && !f.classList.contains('away') && +getComputedStyle(f).opacity >= .99; }"
# H-46 criterio 1: el flotante ya no se mueve (cargada, sin transición; visible con opacidad final o con `away`).
ESTABLE = (
	"() => { const f = document.querySelector('.wa-float'); if (!f) return true;"
	" if (document.readyState !== 'complete' || f.getAnimations().length) return false;"
	" return f.classList.contains('away') || +getComputedStyle(f).opacity >= .99; }"
)
# El mismo criterio de H-DET que assets/js/wa-flotante.js (CONTROLES, MARGEN, GRANDE).
CONTROLES = "a[href],button,summary,select,input,textarea,[role=button]"
MARGEN, GRANDE = 8, 120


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

	def estado_estable(self) -> dict | None:
		"""Espera (por condición, hasta 3 s) a que el flotante quede quieto y devuelve su estado.

		Quieto = página cargada, sin transición en curso y, si no tiene `away`, con la opacidad final.
		Tamaño y posición salen de la caja de diseño (offset*), que no cambia con el `scale(.8)` de `away`.
		`cruza_control` repite, de forma independiente, el criterio H-DET de assets/js/wa-flotante.js
		(controles visibles de menos de 120 px de alto, margen de 8 px, mismos selectores).
		H-PUL: el enlace estirado de una tarjeta del blog se mide por la tarjeta.
		"""
		self.esperar_flotante(ESTABLE)
		return self.pagina.evaluate(
			"""([sel, controles, margen, grande]) => {
				const f = document.querySelector(sel);
				if (!f) return null;
				const a = {left: f.offsetLeft, top: f.offsetTop, right: f.offsetLeft + f.offsetWidth,
					bottom: f.offsetTop + f.offsetHeight};
				const m = margen;
				const cruza = [...document.querySelectorAll(controles)].some(b => {
					if (b === f || f.contains(b)) return false;
					let r = b.getBoundingClientRect();
					// H-PUL, OK de Joy 2026-12-21: solo el enlace estirado de una tarjeta se mide por la tarjeta
					const despues = getComputedStyle(b, '::after');
					if (b.matches('.card.post h3 a') && despues.position === 'absolute' && despues.content !== 'none')
						r = b.closest('.card.post').getBoundingClientRect();
					if (!r.width || !r.height || r.height >= grande) return false;
					if (!(r.left < a.right + m && r.right > a.left - m && r.top < a.bottom + m && r.bottom > a.top - m)) return false;
					return getComputedStyle(b).visibility !== 'hidden';
				});
				const s = getComputedStyle(f);
				return {oculto: f.classList.contains('away') || s.display === 'none' || s.visibility === 'hidden' || +s.opacity <= .5,
					cruza_control: cruza, ancho: f.offsetWidth, alto: f.offsetHeight, derecha: a.right, abajo: a.bottom};
			}""",
			[FLOTANTE, CONTROLES, MARGEN, GRANDE],
		)

	# H-46 criterio 1 con la decisión de Joffre 2026-12-02: manda H-DET.
	# El flotante puede abrir oculto solo si cruza un control (H-DET); oculto sin cruzar ninguno es un error.
	# A 1440 px (H-DET criterio 4) no cruza ningún control: ahí se exige visible (`puede_ocultarse_por_control`).
	puede_ocultarse_por_control = True

	def test_flotante_visible_en_todo_el_blog(self):
		paginas = paginas_del_blog()
		self.assertEqual(len(paginas), 8, "Se esperaban el índice del blog y 7 artículos")
		for camino in paginas:
			with self.subTest(pagina=camino):
				self.abrir(camino)
				f = self.estado_estable()
				self.assertIsNotNone(f, f"{camino}: la página no tiene el botón flotante de WhatsApp")
				self.assertGreaterEqual(min(f["ancho"], f["alto"]), 44, f"{camino}: el flotante mide menos de 44 px")
				self.assertLessEqual(f["derecha"], self.ancho, f"{camino}: el flotante se sale por la derecha")
				self.assertLessEqual(f["abajo"], self.alto, f"{camino}: el flotante se sale por abajo")
				if not f["oculto"]:
					continue
				if not self.puede_ocultarse_por_control:
					self.fail(f"{camino}: el flotante está oculto al abrir a {self.ancho} px (H-DET criterio 4: aquí no cruza controles)")
				self.assertTrue(f["cruza_control"], f"{camino}: el flotante está oculto al abrir sin cruzar ningún control (H-DET)")

	# H-46 criterio 2 · RN-5 · ADR 0004 · el flotante lleva la etiqueta de origen
	def test_flotante_con_etiqueta_de_origen(self):
		self.abrir("/blog/que-es-el-ats/?utm_source=meta&utm_campaign=meta-dic")
		self.assertEqual(self.pagina.locator(FLOTANTE).count(), 1, "La página no tiene el botón flotante de WhatsApp")
		if self.puede_ocultarse_por_control:  # móvil (H-167): al abrir puede cruzar un control; se baja un poco
			self.pagina.evaluate("window.scrollBy(0, 200)")
			self.esperar_flotante(SE_VE)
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
	puede_ocultarse_por_control = False  # H-DET criterio 4


if __name__ == "__main__":
	unittest.main()
