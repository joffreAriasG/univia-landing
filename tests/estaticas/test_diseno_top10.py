"""Top 10 de la revisión de diseño 2026-12-01 (univia-landing#61 a #65): lo que se comprueba sin navegador.

Revisión: specs/diseno/paginas-2026-12-01.md (repo privado univia-landing-specs), hallazgos 2, 7, 13 y 18.
"""

import re
import unittest

from tests.estaticas import sitio


def pagina(camino: str) -> str:
	for p in sitio.paginas():
		if sitio.ruta(p) == camino:
			return sitio.leer(p)
	raise AssertionError(f"No existe la página {camino}")


def articulos() -> list:
	return [p for p in sitio.paginas() if sitio.ruta(p).startswith("/blog/") and sitio.ruta(p) != "/blog/"]


class TestBlogSinPromesas(unittest.TestCase):
	"""#61 · RN-2: el blog no presenta la nómina como disponible ni a One por sectores (hallazgo 2)."""

	def test_nomina_no_se_suma_como_modulo(self):
		for camino in ("/blog/", "/blog/que-es-un-erp/"):
			with self.subTest(pagina=camino):
				texto = pagina(camino)
				self.assertNotIn("CRM, nómina", texto)
				self.assertNotIn("nómina o comercio electrónico", texto)

	def test_one_sin_sectores(self):
		texto = pagina("/blog/que-es-un-erp/")
		self.assertNotIn("Sector con normativa propia", texto)
		self.assertNotIn("Salud, educación o agricultura", texto)
		self.assertNotIn("desarrollos a medida</strong>", texto)

	def test_tabla_nombra_los_planes(self):
		tabla = re.search(r"<tbody>(.*?)</tbody>", pagina("/blog/que-es-un-erp/"), re.S).group(1)
		for plan in ("Start", "Smart", "Next", "One"):
			self.assertIn(plan, tabla, f"La tabla de etapas no nombra el plan {plan}")


class TestCompartirComoIconos(unittest.TestCase):
	"""#64 · los botones de compartir no dicen «WhatsApp» y llevan etiqueta accesible (hallazgo 7)."""

	def test_compartir_con_etiqueta(self):
		for p in articulos():
			with self.subTest(pagina=sitio.ruta(p)):
				texto = sitio.leer(p)
				compartir = re.search(r'<div class="share">(.*?)</div>', texto, re.S).group(1)
				self.assertNotRegex(compartir, r">\s*WhatsApp\s*</a>", "El botón de compartir dice «WhatsApp»")
				# H-82b: el de WhatsApp abre otra pestaña y lo avisa en su nombre (obligatorio)
				for id_, etiqueta in (("sh-wa", r"Compartir por WhatsApp \(se abre en una pestaña nueva\)"), ("sh-li", "Compartir en LinkedIn"), ("sh-copy", "Copiar enlace")):
					self.assertRegex(compartir, rf'id="{id_}"[^>]*aria-label="{etiqueta}"')


class TestTituloYSaltar(unittest.TestCase):
	"""#65 · el inicio dice qué es en su título y cada página tiene «Saltar al contenido» (hallazgo 18)."""

	def test_titulo_del_inicio(self):
		titulo = re.search(r"<title>(.*?)</title>", pagina("/")).group(1)
		self.assertIn("ERP", titulo)
		self.assertIn("pymes", titulo)

	def test_saltar_al_contenido(self):
		for p in sitio.paginas():
			with self.subTest(pagina=sitio.ruta(p)):
				texto = sitio.leer(p)
				m = re.search(r'<a class="saltar" href="#([\w-]+)">Saltar al contenido</a>', texto)
				self.assertIsNotNone(m, "Falta el enlace «Saltar al contenido»")
				self.assertIn(f'id="{m.group(1)}"', texto, "El enlace salta a un id que no existe")


if __name__ == "__main__":
	unittest.main()
