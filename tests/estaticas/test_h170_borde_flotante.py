"""El borde del WhatsApp flotante es el mismo en las dos hojas de estilo (H-170 criterio 4, univia-landing#170)."""

import re
import unittest

from tests.estaticas import sitio


def borde(hoja: str) -> str:
	css = (sitio.RAIZ / "assets" / "css" / hoja).read_text(encoding="utf-8")
	regla = re.search(r"^\.wa-float\{([^}]*)\}", css, re.M).group(1)
	return re.search(r"(?:^|;)border:([^;]*)", regla).group(1)


class TestBordeIgualEnLasDosHojas(unittest.TestCase):
	# H-170 criterio 4 · sin escenario
	def test_blog_css_y_landing_css(self):
		self.assertEqual(borde("blog.css"), borde("landing.css"))


if __name__ == "__main__":
	unittest.main()
