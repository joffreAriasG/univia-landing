"""Los artículos del blog declaran cuándo cambió su texto (H-154, univia-landing#154, criterios 1, 2, 3 y 5 · opción A).

Nada visible cambia: en los dos artículos cuyo texto cambió solo se mueven `dateModified` y `article:modified_time`;
la fecha de publicación se queda como estaba.

El `lastmod` del sitemap de lanzamiento (criterio 6) sale del `dateModified` y ya lo cubre
`test_h152_sitemap_lastmod.py`; la huella de `<main>` (criterio 4) también. Aquí no se repiten.
"""

import json
import re
import unittest

from tests.estaticas import sitio
from tests.estaticas.test_h152_sitemap_lastmod import REGISTRO, es_articulo, rutas, texto_de

FECHA_DEL_CAMBIO = "2026-12-21"
ACTUALIZADOS = ("/blog/como-elegir-un-erp/", "/blog/que-es-un-erp/")
# {ruta: (fecha de publicación, la misma como se lee en la página)}
PUBLICADOS = {
	"/blog/cierre-contable-mensual/": ("2026-11-15", "15 de noviembre de 2026"),
	"/blog/como-elegir-un-erp/": ("2026-11-06", "6 de noviembre de 2026"),
	"/blog/control-de-inventario/": ("2026-11-15", "15 de noviembre de 2026"),
	"/blog/excel-o-erp/": ("2026-11-06", "6 de noviembre de 2026"),
	"/blog/notas-de-credito-y-retenciones/": ("2026-11-15", "15 de noviembre de 2026"),
	"/blog/que-es-el-ats/": ("2026-11-15", "15 de noviembre de 2026"),
	"/blog/que-es-un-erp/": ("2026-11-06", "6 de noviembre de 2026"),
}
PUBLICADO = re.compile(r'<meta property="article:published_time" content="([^"]*)">')
MODIFICADO = re.compile(r'<meta property="article:modified_time" content="([^"]*)">')
TIME = re.compile(r'<time datetime="([^"]*)">([^<]*)</time>')


def blog_posting(texto: str) -> dict:
	"""El único nodo `BlogPosting` del JSON-LD (va dentro de `@graph`)."""
	bloques = [json.loads(b) for b in sitio.JSON_LD.findall(texto)]
	nodos = [n for b in bloques for n in b.get("@graph", [b]) if n.get("@type") == "BlogPosting"]
	if len(nodos) != 1:
		raise AssertionError(f"se esperaba un solo BlogPosting, hay {len(nodos)}")
	return nodos[0]


def incoherencias(texto: str) -> list[str]:
	"""Lo que no cuadra entre las fechas de un artículo (criterio 3)."""
	nodo = blog_posting(texto)
	publicado, modificado = nodo["datePublished"], nodo["dateModified"]
	problemas = []
	if modificado < publicado:
		problemas.append(f"dateModified {modificado} es anterior a datePublished {publicado}")
	metas = MODIFICADO.findall(texto)
	if metas and metas != [modificado]:
		problemas.append(f"article:modified_time {metas} no es igual a dateModified {modificado}")
	if PUBLICADO.findall(texto) != [publicado]:
		problemas.append(f"article:published_time {PUBLICADO.findall(texto)} no es igual a datePublished {publicado}")
	return problemas


class TestFechasDeLosArticulos(unittest.TestCase):
	# RN-2 · H-154 (criterio 1)
	def test_los_dos_articulos_con_texto_nuevo_declaran_la_fecha_del_cambio(self):
		for ruta in ACTUALIZADOS:
			texto = texto_de(sitio.RAIZ, ruta)
			with self.subTest(pagina=ruta, dato="dateModified"):
				self.assertEqual(blog_posting(texto)["dateModified"], FECHA_DEL_CAMBIO)
			with self.subTest(pagina=ruta, dato="article:modified_time"):
				self.assertEqual(MODIFICADO.findall(texto), [FECHA_DEL_CAMBIO])
				self.assertEqual(texto.count("article:modified_time"), 1)

	# RN-2 · H-154 (criterio 2): guarda, pasa también hoy
	def test_la_fecha_de_publicacion_y_la_visible_no_cambian(self):
		self.assertEqual(sorted(filter(es_articulo, rutas())), sorted(PUBLICADOS))
		for ruta, (fecha, visible) in PUBLICADOS.items():
			with self.subTest(pagina=ruta):
				texto = texto_de(sitio.RAIZ, ruta)
				self.assertEqual(blog_posting(texto)["datePublished"], fecha)
				self.assertEqual(PUBLICADO.findall(texto), [fecha])
				self.assertEqual(TIME.findall(texto), [(fecha, visible)])

	# RN-2 · H-154 (criterio 2): guarda, pasa también hoy
	def test_los_otros_cinco_articulos_no_declaran_modificacion(self):
		otros = [r for r in PUBLICADOS if r not in ACTUALIZADOS]
		self.assertEqual(len(otros), 5)
		for ruta in otros:
			with self.subTest(pagina=ruta):
				texto = texto_de(sitio.RAIZ, ruta)
				self.assertEqual(blog_posting(texto)["dateModified"], PUBLICADOS[ruta][0])
				self.assertNotIn("article:modified_time", texto)

	# RN-2 · H-154 (criterio 3): guarda, pasa también hoy
	def test_las_fechas_de_cada_articulo_son_coherentes(self):
		for ruta in filter(es_articulo, rutas()):
			with self.subTest(pagina=ruta):
				self.assertEqual(incoherencias(texto_de(sitio.RAIZ, ruta)), [])

	# RN-2 · H-154 (criterio 3): casos sembrados en memoria, para que la guarda de arriba no pase sin mirar
	def test_la_revision_de_coherencia_detecta_fechas_sembradas(self):
		texto = texto_de(sitio.RAIZ, "/blog/excel-o-erp/")
		casos = {
			"dateModified anterior": re.sub(r'("dateModified":\s*")[^"]*', r"\g<1>2001-01-01", texto),
			"meta distinta": texto.replace("</head>", '<meta property="article:modified_time" content="2001-01-01">\n</head>'),
			"published_time distinta": PUBLICADO.sub('<meta property="article:published_time" content="2001-01-01">', texto),
		}
		for nombre, sembrado in casos.items():
			with self.subTest(caso=nombre):
				self.assertNotEqual(sembrado, texto)
				self.assertEqual(len(incoherencias(sembrado)), 1, incoherencias(sembrado))

	# RN-2 · H-154 (criterio 5)
	def test_el_registro_anota_la_fecha_del_cambio(self):
		registro = json.loads((sitio.RAIZ / REGISTRO).read_text(encoding="utf-8"))
		for ruta in ACTUALIZADOS:
			with self.subTest(pagina=ruta):
				self.assertEqual(registro[ruta]["fecha"], FECHA_DEL_CAMBIO)


if __name__ == "__main__":
	unittest.main()
