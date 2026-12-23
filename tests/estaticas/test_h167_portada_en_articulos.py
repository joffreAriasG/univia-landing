"""Cada artículo del blog tiene su imagen (H-167, univia-landing#167 · RN-2, RN-3, RN-6, RN-7 · CU-4).

Historia: specs/spec/historias/H-167-imagen-en-cada-articulo.md (repo privado univia-landing-specs), criterios 1, 2, 3 y
10 a 12, con el ancho de la columna de texto. Los `alt` se copian de specs/textos/h167-alt-portadas-articulos-2026-12-23.md
(el repo privado no está en la CI). Los criterios 4 a 9 están en tests/navegador/test_h167_portada_en_articulos.py.
"""

import hashlib
import json
import re
import struct
import unittest

from tests.estaticas import sitio
from tests.estaticas.marca import arbol
from tests.estaticas.test_h152_sitemap_lastmod import REGISTRO, es_articulo, rutas, texto_de
from tests.estaticas.test_h154_fechas_articulos import MODIFICADO, blog_posting

ALT = {
	"que-es-un-erp": "Sigla ERP en lima bajo cinco hilos plata que se funden, como las áreas de una empresa en un sistema",
	"excel-o-erp": "Sigla XLS en lima y cinco hilos plata sobre grafito: el paso de las hojas de cálculo a un sistema",
	"como-elegir-un-erp": "Hilos plata que convergen sobre 10P en lima: preguntas para comparar sistemas ERP antes de contratar",
	"que-es-el-ats": "Cinco hilos plata se juntan sobre ATS en lima: el anexo de compras, ventas y retenciones para el SRI",
	"control-de-inventario": "Sigla INV en lima e hilos plata sobre grafito: saber qué hay en bodega y cuándo volver a pedir",
	"cierre-contable-mensual": "Hilos plata que se unen sobre CIE en lima, por los pasos para dejar en orden las cuentas de cada mes",
	"notas-de-credito-y-retenciones": "Cinco hilos plata y NC en lima: comprobantes electrónicos para corregir una venta o retener impuestos",
}
# dateModified que tiene cada artículo antes de H-167: tras el cambio es esa o una posterior
FECHA_ANTERIOR = {
	"que-es-un-erp": "2026-12-21",
	"excel-o-erp": "2026-11-06",
	"como-elegir-un-erp": "2026-12-21",
	"que-es-el-ats": "2026-11-15",
	"control-de-inventario": "2026-11-15",
	"cierre-contable-mensual": "2026-11-15",
	"notas-de-credito-y-retenciones": "2026-11-15",
}
VERSION_ANTERIOR_CSS = "2026-12-01"  # ?v= de articulo.css antes de H-167
IMAGENES = sitio.RAIZ / "assets" / "img" / "articulos"
PESO_MAXIMO = 40 * 1024
OG_IMAGE = re.compile(r'<meta property="og:image" content="([^"]*)">')
CSS = re.compile(r'href="\.\./\.\./assets/css/articulo\.css(?:\?v=([^"]*))?"')


def html(slug: str) -> str:
	return texto_de(sitio.RAIZ, f"/blog/{slug}/")


def medida_webp(datos: bytes) -> tuple[int, int]:
	"""Ancho y alto de la cabecera RIFF de un WebP (VP8, VP8L o VP8X)."""
	if datos[:4] != b"RIFF" or datos[8:12] != b"WEBP":
		raise AssertionError("no es un WebP (cabecera RIFF/WEBP)")
	bloque = datos[12:16]
	if bloque == b"VP8 " and datos[23:26] == b"\x9d\x01\x2a":
		ancho, alto = struct.unpack("<HH", datos[26:30])
		return ancho & 0x3FFF, alto & 0x3FFF
	if bloque == b"VP8L" and datos[20] == 0x2F:
		bits = int.from_bytes(datos[21:25], "little")
		return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
	if bloque == b"VP8X":
		return int.from_bytes(datos[24:27], "little") + 1, int.from_bytes(datos[27:30], "little") + 1
	raise AssertionError(f"WebP con bloque no reconocido: {bloque!r}")


class TestPortadaEnElArticulo(unittest.TestCase):
	def portada(self, slug: str):
		"""El único `img.art-portada` de la página."""
		portadas = [n for n in arbol(html(slug)).todos() if n.tag == "img" and "art-portada" in n.clases]
		self.assertEqual(len(portadas), 1, f"{slug}: debe haber un solo <img class=\"art-portada\">")
		return portadas[0]

	# H-167 · criterio 1: la lista de la prueba es la de los artículos del sitio (guarda)
	def test_criterio_1_son_los_7_articulos(self):
		self.assertEqual(sorted(filter(es_articulo, rutas())), sorted(f"/blog/{s}/" for s in ALT))

	# H-167 · criterio 1
	def test_criterio_1_un_solo_img_primer_hijo_de_prose(self):
		for slug in ALT:
			with self.subTest(articulo=slug):
				img = self.portada(slug)
				self.assertEqual(img.padre.a.get("id"), "prose", "La portada no está dentro de #prose")
				self.assertIs(img.padre.hijos[0], img, "La portada no es el primer elemento de #prose")
				mains = [n for n in arbol(html(slug)).todos() if n.tag == "main"]
				self.assertEqual(sum(n.tag == "img" for n in mains[0].todos()), 1, "Hay más de un <img> en <main>")

	# H-167 · criterio 1
	def test_criterio_1_atributos(self):
		for slug in ALT:
			with self.subTest(articulo=slug):
				a = self.portada(slug).a
				self.assertEqual(a.get("src"), f"../../assets/img/articulos/{slug}.webp")
				self.assertEqual((a.get("width"), a.get("height")), ("1680", "720"))
				self.assertEqual(a.get("fetchpriority"), "high")
				self.assertNotEqual(a.get("loading"), "lazy")
				self.assertNotIn("srcset", a)
				self.assertNotRegex(html(slug), r'<link\b[^>]*rel="preload"[^>]*assets/img/articulos')

	# RN-2, RN-3 · H-167 (criterio 3)
	def test_criterio_3_alt_exacto(self):
		for slug, alt in ALT.items():
			with self.subTest(articulo=slug):
				self.assertEqual(self.portada(slug).a.get("alt"), alt)


class TestArchivosDeImagen(unittest.TestCase):
	def leer(self, slug: str) -> bytes:
		archivo = IMAGENES / f"{slug}.webp"
		self.assertTrue(archivo.is_file(), f"No existe assets/img/articulos/{slug}.webp")
		return archivo.read_bytes()

	# H-167 · criterio 2
	def test_criterio_2_webp_de_1680_por_720(self):
		for slug in ALT:
			with self.subTest(articulo=slug):
				self.assertEqual(medida_webp(self.leer(slug)), (1680, 720))

	# H-167 · criterio 2
	def test_criterio_2_pesa_40_kb_como_mucho(self):
		for slug in ALT:
			with self.subTest(articulo=slug):
				self.assertLessEqual(len(self.leer(slug)), PESO_MAXIMO)

	# H-167 · criterio 2
	def test_criterio_2_las_7_son_distintas(self):
		huellas = {hashlib.sha256(self.leer(slug)).hexdigest() for slug in ALT}
		self.assertEqual(len(huellas), 7)


class TestEstilos(unittest.TestCase):
	# H-167 · criterio 10
	def test_criterio_10_no_quedan_reglas_hero_cover(self):
		for css in sorted((sitio.RAIZ / "assets" / "css").glob("*.css")):
			with self.subTest(css=css.name):
				reglas = re.findall(r"\.hero-cover[^{]*\{[^}]*\}", css.read_text(encoding="utf-8"))
				self.assertEqual(reglas, [])

	# H-167 · criterio 10
	def test_criterio_10_los_7_piden_un_v_nuevo_de_articulo_css(self):
		versiones = {slug: CSS.findall(html(slug)) for slug in ALT}
		for slug, v in versiones.items():
			with self.subTest(articulo=slug):
				self.assertEqual(len(v), 1)
				self.assertNotIn(v[0], ("", VERSION_ANTERIOR_CSS), "articulo.css sigue con el ?v= de antes")
		self.assertEqual(len({tuple(v) for v in versiones.values()}), 1, versiones)


class TestLoQueNoCambia(unittest.TestCase):
	# RN-7 · H-167 (criterio 11): guarda, pasa también hoy
	def test_criterio_11_blogposting_y_og_image_siguen_con_el_jpg(self):
		for slug in ALT:
			with self.subTest(articulo=slug):
				nombre = f"assets/img/og/blog-{slug}.jpg"
				self.assertEqual(blog_posting(html(slug))["image"], f"https://univiatech.com/{nombre}")
				self.assertEqual(OG_IMAGE.findall(html(slug)), [f"https://landing.univiatech.com/{nombre}"])


class TestFechas(unittest.TestCase):
	# H-167 · criterio 12 (regla H-152): sin día exacto; cambió el <main>, así que las 7 declaran modificación
	def test_criterio_12_fecha_de_modificacion_y_registro(self):
		registro = json.loads((sitio.RAIZ / REGISTRO).read_text(encoding="utf-8"))
		for slug, anterior in FECHA_ANTERIOR.items():
			with self.subTest(articulo=slug):
				nodo = blog_posting(html(slug))
				modificado = nodo["dateModified"]
				self.assertGreaterEqual(modificado, anterior)
				self.assertGreater(modificado, nodo["datePublished"], "No declara que el artículo cambió")
				self.assertEqual(MODIFICADO.findall(html(slug)), [modificado])
				self.assertEqual(registro[f"/blog/{slug}/"]["fecha"], modificado)


if __name__ == "__main__":
	unittest.main()
