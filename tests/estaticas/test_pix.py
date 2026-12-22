"""H-PIX criterio 1 · los IDs del Pixel de Meta y del Insight Tag solo van al build de producción (univiatech.com).

Historia: specs/spec/historias/H-PIX-pixel-meta-e-insight-linkedin.md (repo privado; parada 1 aprobada por Joy el
2026-12-22, «cargar desde ya»). El repo y la copia de prueba (landing.univiatech.com) quedan sin IDs.
"""

import re
import unittest

from tests.estaticas import sitio
from tests.estaticas.test_publicacion import PruebaDeBuild

META_PIXEL = "2254797408582361"
LINKEDIN = "10331594"


def ids(js: str) -> dict[str, str]:
	return {clave: m.group(1) for clave in ("META_PIXEL", "LINKEDIN", "GA4")
	        for m in [re.search(rf"\b{clave}:\s*'([^']*)'", js)] if m}


class TestRepoSinIds(unittest.TestCase):
	# H-PIX criterio 1: el seguimiento.js del repo no lleva IDs (la vista local y la copia de prueba no miden)
	def test_seguimiento_del_repo_sin_ids(self):
		self.assertEqual(ids((sitio.RAIZ / "seguimiento.js").read_text(encoding="utf-8")),
		                 {"META_PIXEL": "", "LINKEDIN": "", "GA4": ""})


class TestBuildDeProduccionConIds(PruebaDeBuild):
	# H-PIX criterio 1: el build de Cloudflare (univiatech.com) escribe los IDs, aun sin LANZAMIENTO (decisión de Joy)
	def test_dist_lleva_los_ids(self):
		self.construyo_13_paginas()
		js = (self.salida / "seguimiento.js").read_text(encoding="utf-8")
		self.assertEqual(ids(js), {"META_PIXEL": META_PIXEL, "LINKEDIN": LINKEDIN, "GA4": ""})


class TestCopiaDePruebaSinIds(PruebaDeBuild):
	args = ("--landing",)

	# H-PIX criterio 1: la copia de prueba (GitHub Pages) sigue sin IDs
	def test_landing_sin_ids(self):
		self.construyo_13_paginas()
		js = (self.salida / "seguimiento.js").read_text(encoding="utf-8")
		self.assertEqual(ids(js), {"META_PIXEL": "", "LINKEDIN": "", "GA4": ""})


if __name__ == "__main__":
	unittest.main()
