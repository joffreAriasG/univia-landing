"""SEO: precisiones que no se ven (H-165, univia-landing#165 · RN-1, RN-2, RN-7, RN-8 · CU-4).

Historia: specs/spec/historias/H-165-seo-precisiones-invisibles.md (repo privado univia-landing-specs), criterios 1 y 3 a 6.
El criterio 2 lo cubre `test_h157_datos_estructurados.py` y el 7, `test_h152_sitemap_lastmod.py`.
"""

import json
import re
import tempfile
import unittest
from pathlib import Path

from tests.estaticas import sitio
from tests.estaticas.test_h152_sitemap_lastmod import REGISTRO, construir, es_articulo, rutas, sitemap, texto_de
from tests.estaticas.test_h154_fechas_articulos import (
	ACTUALIZADOS, MODIFICADO, PUBLICADO, PUBLICADOS, blog_posting)
from tests.estaticas.test_h157_datos_estructurados import INICIO, PLANES, archivo, de_tipo

# Día (en Ecuador) en que cambió por última vez el texto de los dos artículos: commits 8f8d497 y ba06509
FECHA_DEL_TEXTO = "2026-12-21"
UN_MES = {"@type": "QuantitativeValue", "value": 1, "unitCode": "MON"}
AUTOR = {"@type": "Organization", "name": "Equipo Univia Tech", "url": "https://univiatech.com/nosotros/"}
HTML = re.compile(r"<html\b[^>]*>")


class TestPrecioMensual(unittest.TestCase):
	# RN-1 · H-165 (criterio 1)
	def test_criterio_1_cada_oferta_dice_que_el_precio_es_por_un_mes(self):
		for ruta in (INICIO, PLANES):
			aplicaciones = de_tipo(ruta, "SoftwareApplication")
			self.assertEqual(len(aplicaciones), 1)
			ofertas = aplicaciones[0]["offers"]
			self.assertEqual(len(ofertas), 4)
			for oferta in ofertas:
				with self.subTest(pagina=ruta, oferta=oferta["name"]):
					self.assertEqual(oferta["priceSpecification"].get("referenceQuantity"), UN_MES)


class TestIdioma(unittest.TestCase):
	# H-165 (criterio 3)
	def test_criterio_3_las_13_paginas_y_la_404_declaran_es_ec(self):
		paginas = [*sitio.paginas(), sitio.RAIZ / "404.html"]
		self.assertEqual(len(paginas), 14)
		for pagina in paginas:
			nombre = pagina.relative_to(sitio.RAIZ).as_posix()
			with self.subTest(pagina=nombre):
				etiquetas = HTML.findall(sitio.leer(pagina))
				self.assertEqual(len(etiquetas), 1)
				self.assertEqual(re.findall(r'\slang="([^"]*)"', etiquetas[0]), ["es-EC"])


class TestAutor(unittest.TestCase):
	# RN-2 · H-165 (criterio 4)
	def test_criterio_4_el_autor_de_los_7_articulos_enlaza_a_nosotros(self):
		articulos = list(filter(es_articulo, rutas()))
		self.assertEqual(len(articulos), 7)
		for ruta in articulos:
			with self.subTest(pagina=ruta):
				self.assertEqual(blog_posting(texto_de(sitio.RAIZ, ruta))["author"], AUTOR)


class TestFechaDelTexto(unittest.TestCase):
	# RN-2 · H-165 (criterio 5)
	def test_criterio_5_dateModified_y_meta_son_el_dia_del_texto(self):
		for ruta in ACTUALIZADOS:
			texto = texto_de(sitio.RAIZ, ruta)
			with self.subTest(pagina=ruta, dato="dateModified"):
				self.assertGreaterEqual(blog_posting(texto)["dateModified"], FECHA_DEL_TEXTO)
			with self.subTest(pagina=ruta, dato="article:modified_time"):
				self.assertEqual(MODIFICADO.findall(texto), [blog_posting(texto)["dateModified"]])

	# RN-2 · H-165 (criterio 5)
	def test_criterio_5_el_registro_anota_el_dia_del_texto(self):
		registro = json.loads((sitio.RAIZ / REGISTRO).read_text(encoding="utf-8"))
		for ruta in ACTUALIZADOS:
			with self.subTest(pagina=ruta):
				modificado = blog_posting(texto_de(sitio.RAIZ, ruta))["dateModified"]
				self.assertGreaterEqual(modificado, FECHA_DEL_TEXTO)
				self.assertEqual(registro[ruta]["fecha"], modificado)

	# RN-2 · H-165 (criterio 5): guarda, pasa también hoy
	def test_criterio_5_la_fecha_de_publicacion_no_cambia(self):
		for ruta in ACTUALIZADOS:
			with self.subTest(pagina=ruta):
				texto = texto_de(sitio.RAIZ, ruta)
				self.assertEqual(blog_posting(texto)["datePublished"], PUBLICADOS[ruta][0])
				self.assertEqual(PUBLICADO.findall(texto), [PUBLICADOS[ruta][0]])

	# RN-7 · H-165 (criterio 6)
	def test_criterio_6_el_sitemap_de_lanzamiento_lleva_el_dia_del_texto(self):
		with tempfile.TemporaryDirectory() as temporal:
			salida = Path(temporal) / "dist"
			proceso = construir(sitio.RAIZ, salida)
			self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
			publicado = sitemap(salida)
		for ruta in ACTUALIZADOS:
			with self.subTest(pagina=ruta):
				modificado = blog_posting(texto_de(sitio.RAIZ, ruta))["dateModified"]
				self.assertGreaterEqual(modificado, FECHA_DEL_TEXTO)
				self.assertEqual(publicado[ruta], modificado)


if __name__ == "__main__":
	unittest.main()
