"""WhatsApp con etiqueta de origen (H-36, univia-landing#36 · ADR 0004).

Escenarios: specs/spec/escenarios/whatsapp.feature (repo privado univia-landing-specs).
"""

import unittest
from urllib.parse import parse_qs, urlsplit

from tests.navegador.servidor import PruebaEnNavegador


class PruebaWhatsApp(PruebaEnNavegador):
	def mensaje_al_tocar(self, selector: str) -> str:
		"""Toca el enlace y devuelve el texto con el que se abre WhatsApp (la petición a wa.me se bloquea y se anota)."""
		self.pagina.wait_for_selector(selector)
		self.pagina.locator(selector).first.click()
		self.esperar_externa(("wa.me", "api.whatsapp.com"))
		hacia_wa = [u for u in self.externas if urlsplit(u).netloc in ("wa.me", "api.whatsapp.com")]
		self.assertTrue(hacia_wa, f"No se abrió WhatsApp al tocar {selector}. Externas: {self.externas}")
		return parse_qs(urlsplit(hacia_wa[-1]).query).get("text", [""])[0]


class TestEtiquetaDeOrigen(PruebaWhatsApp):
	# RN-5 · ADR 0004 · H-36 criterio 1 · whatsapp.feature «el mensaje inicial lleva la etiqueta de origen»
	def test_blog_con_campana(self):
		self.abrir("/blog/que-es-el-ats/?utm_source=linkedin&utm_campaign=linkedin-ats")
		mensaje = self.mensaje_al_tocar("a[href*='wa.me/593']")  # contacto, no «compartir por WhatsApp»
		self.assertTrue(
			mensaje.endswith("[ref: blog/que-es-el-ats · linkedin-ats]"),
			f"El mensaje de WhatsApp no termina con la etiqueta de origen: {mensaje!r}",
		)


class TestEtiquetaEnInicioYPlanes(PruebaWhatsApp):
	# RN-5 · ADR 0004 · H-36 criterio 2 · whatsapp.feature «sin campaña el origen es directo»
	def test_inicio_sin_campana_boton_flotante(self):
		self.abrir("/")
		mensaje = self.mensaje_al_tocar(".wa-float")
		self.assertTrue(mensaje.endswith("[ref: inicio · directo]"), f"Mensaje: {mensaje!r}")

	# RN-5 · ADR 0004 · H-36 criterio 3 · whatsapp.feature «la campaña se conserva al navegar»
	def test_campana_se_conserva_al_navegar(self):
		self.abrir("/?utm_source=meta&utm_campaign=meta-dic")
		self.abrir("/planes/")
		mensaje = self.mensaje_al_tocar(".js-wa")
		self.assertTrue(mensaje.endswith("[ref: planes · meta-dic]"), f"Mensaje: {mensaje!r}")

	# ADR 0004 · H-36 (borde) · «compartir por WhatsApp» no lleva etiqueta
	def test_compartir_articulo_sin_etiqueta(self):
		self.abrir("/blog/que-es-el-ats/?utm_campaign=linkedin-ats")
		mensaje = self.mensaje_al_tocar("#sh-wa")
		self.assertNotIn("[ref:", mensaje)


if __name__ == "__main__":
	unittest.main()
