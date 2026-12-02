"""H-94 · errores del formulario accesibles: lo estático (univia-landing#94 · RN-5).

Cada página con formulario (`/`, `/planes/` y `/plataforma/`) debe tener un `.err` con id propio por cada campo
validado y la región viva oculta del anuncio. El comportamiento se prueba en `tests/navegador/test_errores_accesibles.py`.
"""

import re
import unittest

from tests.estaticas import sitio

CON_FORMULARIO = ("/", "/planes/", "/plataforma/")
VALIDADOS = ("f-nombre", "f-empresa", "f-tel", "f-correo", "f-consent")
REGION = re.compile(r'<[a-z]+\b(?=[^>]*\bclass="[^"]*\bsr-only\b[^"]*")(?=[^>]*\brole="alert")(?![^>]*\bid="err")[^>]*>')


def _paginas():
	return [p for p in sitio.paginas() if sitio.ruta(p) in CON_FORMULARIO]


def _err_de(html: str, campo: str) -> str:
	"""La etiqueta de apertura del `.err` que sigue al campo (dentro de su `.field`)."""
	desde = html.index(f'id="{campo}"')
	m = re.search(r'<span\b[^>]*\bclass="err"[^>]*>', html[desde:])
	return m.group(0) if m else ""


class TestErroresAccesibles(unittest.TestCase):
	def test_las_tres_paginas_tienen_formulario(self):
		self.assertEqual(sorted(sitio.ruta(p) for p in _paginas()), sorted(CON_FORMULARIO))

	def test_cada_campo_validado_tiene_un_err_con_id(self):
		for pagina in _paginas():
			html = sitio.leer(pagina)
			for campo in VALIDADOS:
				with self.subTest(pagina=sitio.ruta(pagina), campo=campo):
					self.assertRegex(_err_de(html, campo), r'\bid="[^"]+"', "El `.err` del campo debe tener id")

	def test_los_ids_de_los_err_no_se_repiten_en_la_pagina(self):
		for pagina in _paginas():
			html = sitio.leer(pagina)
			ids = [re.search(r'\bid="([^"]+)"', _err_de(html, c)).group(1) for c in VALIDADOS
			       if re.search(r'\bid="([^"]+)"', _err_de(html, c))]
			with self.subTest(pagina=sitio.ruta(pagina)):
				self.assertEqual(len(ids), len(VALIDADOS))
				self.assertEqual(len(set(ids)), len(ids))
				for i in ids:
					self.assertEqual(html.count(f'id="{i}"'), 1, f"id repetido: {i}")

	def test_cada_pagina_tiene_una_sola_region_viva_oculta_distinta_del_err_global(self):
		for pagina in _paginas():
			with self.subTest(pagina=sitio.ruta(pagina)):
				self.assertEqual(len(REGION.findall(sitio.leer(pagina))), 1,
				                 'Falta la región `.sr-only` con role="alert" (distinta de `#err`)')

	def test_la_region_viva_no_lleva_texto_en_el_html(self):
		for pagina in _paginas():
			html = sitio.leer(pagina)
			m = REGION.search(html)
			with self.subTest(pagina=sitio.ruta(pagina)):
				self.assertIsNotNone(m, "Falta la región viva")
				resto = html[m.end():m.end() + 80]
				self.assertTrue(resto.startswith("</"), "La región debe estar vacía al cargar")
