"""Sin peticiones a terceros antes de aceptar cookies (H-48, univia-landing#48 · RN-4 · ADR 0008).

Escenario: cookies_y_medicion.feature «sin peticiones a terceros antes de aceptar» (repo privado univia-landing-specs).
"""

import unittest
from urllib.parse import urlsplit

from tests.estaticas import sitio
from tests.navegador.servidor import PruebaEnNavegador


def es_del_erp(url: str) -> bool:
	"""La agenda y lead.js vienen del ERP de Univia (subdominios de univiatech.com): permitido."""
	return urlsplit(url).netloc.endswith("univiatech.com")


class TestSinTercerosAntesDeAceptar(PruebaEnNavegador):
	# H-48 criterio 2 · RN-4
	def test_ninguna_peticion_a_terceros(self):
		for p in sitio.paginas():
			camino = sitio.ruta(p)
			with self.subTest(pagina=camino):
				self.externas.clear()
				self.abrir(camino)
				self.pagina.wait_for_load_state("load")
				terceros = sorted({urlsplit(u).netloc for u in self.externas if not es_del_erp(u)})
				self.assertEqual(terceros, [], "Peticiones a terceros sin consentimiento")

	# H-48 criterio 3 · Space Grotesk cargada desde el sitio
	def test_space_grotesk_cargada(self):
		for camino in ("/", "/planes/", "/blog/que-es-el-ats/"):
			with self.subTest(pagina=camino):
				self.abrir(camino)
				self.pagina.wait_for_load_state("load")
				cargadas = self.pagina.evaluate(
					"""async () => { await document.fonts.ready;
						return [...document.fonts].filter(f => f.family.replace(/["']/g, '') === 'Space Grotesk'
							&& f.status === 'loaded').length; }"""
				)
				self.assertGreater(cargadas, 0, "Space Grotesk no se cargó")


if __name__ == "__main__":
	unittest.main()
