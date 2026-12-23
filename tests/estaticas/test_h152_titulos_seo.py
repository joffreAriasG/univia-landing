"""Títulos de página para el posicionamiento (H-152, criterios 1 a 3 · RN-2 · CU-4 · univia-landing#152).

Historia: specs/spec/historias/H-152-seo-titulos-y-sitemap.md · textos: specs/textos/h152-titulos-seo-2026-12-23.md
(repo privado univia-landing-specs). Escenarios propuestos para `contenido.feature`: «los títulos de las páginas dicen
lo que busca el prospecto» y «cada página tiene un título propio y corto». Sin navegador: lee el HTML del repo.
"""

import html
import re
import unittest

from tests.estaticas import sitio

TITULOS = {
	"/planes/": "Planes y precios del ERP en Ecuador · Univia Tech",
	"/plataforma/": "Plataforma ERP para pymes en Ecuador · Univia Tech",
	"/blog/": "Blog para pymes en Ecuador: SRI, ATS y ERP · Univia Tech",
	"/blog/que-es-un-erp/": "Qué es un ERP para pymes en Ecuador · Univia Tech",
	"/blog/como-elegir-un-erp/": "Cómo elegir un ERP en Ecuador: 10 preguntas · Univia Tech",
	"/blog/excel-o-erp/": "Excel o ERP: 7 señales para tu pyme · Univia Tech",
	"/blog/que-es-el-ats/": "Qué es el ATS y cómo prepararlo sin errores · Univia Tech",
	"/blog/notas-de-credito-y-retenciones/": "Notas de crédito y retenciones electrónicas · Univia Tech",
	"/blog/control-de-inventario/": "Cómo controlar el inventario de tu negocio · Univia Tech",
	"/blog/cierre-contable-mensual/": "Cierre contable mensual: lista de control · Univia Tech",
}
# Guarda: la historia no toca estos títulos.
SIN_CAMBIO = {
	"/": "Univia Tech · ERP para pymes ecuatorianas",
	"/nosotros/": "Nosotros · Univia Tech · ERP para pymes en Ecuador",
	"/politica-de-datos/": "Protección de datos Univia",
}
LARGO_MAXIMO = 60

# Los `<title>` de un SVG incrustado no son el título de la página.
AJENO = re.compile(r"<!--.*?-->|<(script|style|svg)\b[^>]*>.*?</\1>", re.S | re.I)
TITLE = re.compile(r"<title\b[^>]*>(.*?)</title>", re.S | re.I)
OG_TITLE = re.compile(r'<meta\s+property="og:title"\s+content="([^"]*)"')


def pagina_de(ruta_publica: str):
	return sitio.RAIZ / ruta_publica.strip("/") / "index.html"


def titulos(pagina) -> list[str]:
	return [html.unescape(t) for t in TITLE.findall(AJENO.sub("", sitio.leer(pagina)))]


class TitulosSeo(unittest.TestCase):
	# RN-2 · H-152 (criterio 1)
	def test_cada_pagina_lleva_su_titulo_aprobado(self):
		for ruta_publica, esperado in TITULOS.items():
			with self.subTest(pagina=ruta_publica):
				self.assertEqual(titulos(pagina_de(ruta_publica)), [esperado])

	# RN-2 · H-152 (criterio 2)
	def test_cada_pagina_tiene_un_solo_titulo_corto_y_distinto(self):
		paginas = [*sitio.paginas(), sitio.RAIZ / "404.html"]
		self.assertEqual(len(paginas), 14, "se esperaban las 13 páginas y el 404")
		vistos: dict[str, str] = {}
		for pagina in paginas:
			nombre = pagina.relative_to(sitio.RAIZ).as_posix()
			with self.subTest(pagina=nombre):
				encontrados = titulos(pagina)
				self.assertEqual(len(encontrados), 1, f"{nombre}: debe tener un solo <title>")
				titulo = encontrados[0]
				self.assertLessEqual(len(titulo), LARGO_MAXIMO, f"{nombre}: «{titulo}» mide {len(titulo)}")
				self.assertNotIn(titulo, vistos, f"{nombre} repite el <title> de {vistos.get(titulo)}")
				vistos[titulo] = nombre

	# RN-2 · H-152 (criterio 3)
	def test_og_title_de_planes_y_plataforma_es_igual_al_titulo(self):
		for ruta_publica in ("/planes/", "/plataforma/"):
			with self.subTest(pagina=ruta_publica):
				og = [html.unescape(t) for t in OG_TITLE.findall(sitio.leer(pagina_de(ruta_publica)))]
				# contra el texto aprobado: hoy `og:title` y `<title>` podrían coincidir en un valor viejo
				self.assertEqual(og, [TITULOS[ruta_publica]])
				self.assertEqual(og, titulos(pagina_de(ruta_publica)))

	# RN-2 · H-152 (guarda: ya pasa hoy)
	def test_inicio_nosotros_y_politica_conservan_su_titulo(self):
		for ruta_publica, esperado in SIN_CAMBIO.items():
			with self.subTest(pagina=ruta_publica):
				self.assertEqual(titulos(pagina_de(ruta_publica)), [esperado])


if __name__ == "__main__":
	unittest.main()
