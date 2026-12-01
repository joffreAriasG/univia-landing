"""H-82b · la clase `sr-only` existe para el aviso «se abre en una pestaña nueva» (univia-landing#82, criterio 5).

Escenario: whatsapp.feature «los enlaces de WhatsApp avisan que abren otra pestaña». Texto: specs/textos/h82b-pestana-nueva.md.
"""

import re
import unittest

from tests.estaticas import sitio

REGLA = re.compile(r"\.sr-only\s*\{([^}]*)\}")


def declaraciones() -> str:
	css = (sitio.RAIZ / "assets" / "css" / "landing.css").read_text(encoding="utf-8")
	reglas = REGLA.findall(css)
	return re.sub(r"\s+", "", ";".join(reglas)).lower()


class TestSrOnly(unittest.TestCase):
	# H-82b criterio 5 · el texto del aviso no se ve pero sí lo lee un lector de pantalla
	def test_existe_la_clase_sr_only_visualmente_oculta(self):
		d = declaraciones()
		self.assertTrue(d, "No existe la regla `.sr-only` en assets/css/landing.css")
		for pieza in ("position:absolute", "width:1px", "height:1px", "overflow:hidden", "white-space:nowrap"):
			self.assertIn(pieza, d, f"`.sr-only` no declara {pieza}")
		self.assertTrue("clip-path:inset(50%)" in d or "clip:rect(0,0,0,0)" in d, "`.sr-only` no recorta el contenido (clip-path o clip)")
		self.assertNotIn("display:none", d, "`.sr-only` con display:none lo esconde también del lector de pantalla")
		self.assertNotIn("visibility:hidden", d, "`.sr-only` con visibility:hidden lo esconde también del lector de pantalla")

	def test_la_regla_detecta_una_clase_incompleta(self):
		self.assertNotIn("width:1px", re.sub(r"\s+", "", ".sr-only{position:absolute}"))


if __name__ == "__main__":
	unittest.main()
