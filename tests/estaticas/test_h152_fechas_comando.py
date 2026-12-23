"""`fechas_paginas.py --actualizar` no bendice una página cambiada con la fecha vieja (H-152, criterio 9).

Trabaja sobre copias temporales, como `test_h152_sitemap_lastmod.py`.
"""

import unittest

from tests.estaticas.test_h152_sitemap_lastmod import REGISTRO, Copia, correr

COMANDO = ("scripts/fechas_paginas.py", "--actualizar")


class TestActualizarExigeFechaNueva(Copia):
	# RN-2 · H-152 (criterio 9)
	def test_se_niega_nombra_la_pagina_y_no_escribe(self):
		self.fechar()
		self.assertEqual(correr(self.copia, *COMANDO).returncode, 0)
		antes = (self.copia / REGISTRO).read_bytes()
		pagina = self.copia / "nosotros" / "index.html"
		pagina.write_text(pagina.read_text(encoding="utf-8").replace("</main>", "<p>Cambio sembrado</p></main>", 1),
		                  encoding="utf-8", newline="\n")
		proceso = correr(self.copia, *COMANDO)
		salida = proceso.stdout + proceso.stderr
		self.assertNotEqual(proceso.returncode, 0, salida)
		self.assertNotIn("Traceback", salida)
		self.assertIn("nosotros/index.html:", salida)
		self.assertEqual((self.copia / REGISTRO).read_bytes(), antes)


if __name__ == "__main__":
	unittest.main()
