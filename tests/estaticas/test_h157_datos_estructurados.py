"""Los datos estructurados que faltaban (H-157, univia-landing#157, criterios 1 a 8).

Nada visible cambia: solo JSON-LD. El criterio 9 (textos, precios, diseño y `noindex` sin cambios) lo cubren las
pruebas existentes y el diff.

El JSON-LD ya escribe `https://univiatech.com/…`; el `canonical` usa el dominio de la copia de prueba y el build lo
cambia (`SITIO_PRUEBA` → `SITIO` en `scripts/build_produccion.py`).
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.estaticas import sitio

SITIO = "https://univiatech.com"
SITIO_PRUEBA = "https://landing.univiatech.com"
ORG = f"{SITIO}/#org"
INICIO = "/"
PLANES = "/planes/"
NOSOTROS = "/nosotros/"
# {ruta: nombre de la segunda miga}
MIGAS = {
	PLANES: "Planes",
	"/plataforma/": "Plataforma",
	NOSOTROS: "Nosotros",
	"/politica-de-datos/": "Política de datos",
}
TOCADAS = (INICIO, *MIGAS)
CON_FAQ = (
	INICIO,
	"/blog/cierre-contable-mensual/",
	"/blog/como-elegir-un-erp/",
	"/blog/control-de-inventario/",
	"/blog/excel-o-erp/",
	"/blog/notas-de-credito-y-retenciones/",
	"/blog/que-es-el-ats/",
	"/blog/que-es-un-erp/",
)
PROHIBIDOS = {"VideoObject", "Product", "Review", "AggregateRating"}
CAMPOS_DE_LA_APLICACION = (
	"name", "applicationCategory", "operatingSystem", "inLanguage", "description", "publisher", "offers",
)
CANONICAL = re.compile(r'<link rel="canonical" href="([^"]*)">')


def archivo(ruta: str) -> Path:
	return sitio.RAIZ / ruta.strip("/") / "index.html"


def nodos(valor):
	"""Todos los objetos del JSON-LD, a cualquier profundidad (`@graph`, `breadcrumb`, `mainEntity`, …)."""
	if isinstance(valor, dict):
		yield valor
		valor = list(valor.values())
	if isinstance(valor, list):
		for hijo in valor:
			yield from nodos(hijo)


def tipos(nodo: dict) -> set[str]:
	tipo = nodo.get("@type", [])
	return set(tipo if isinstance(tipo, list) else [tipo])


def de_tipo(ruta: str, tipo: str) -> list[dict]:
	return [n for n in nodos(sitio.json_ld(archivo(ruta))) if tipo in tipos(n)]


def mensualidades(texto_landing_js: str) -> dict[str, float]:
	"""{nombre del plan: mensual} leído del `var PLANES=[...]` del texto de `landing.js` que se le dé."""
	bloque = re.search(r"var PLANES=\[(.*?)\n\s*\];", texto_landing_js, re.S)
	if not bloque:
		raise AssertionError("No se encontró `var PLANES=[...]` en landing.js")
	return {n: float(m) for n, m in re.findall(r"nombre:'([^']*)'.*?\bmensual:([\d.]+)", bloque.group(1))}


def desfases(ofertas: list[dict], texto_landing_js: str) -> list[str]:
	"""Lo que no cuadra entre las ofertas del JSON-LD y `PLANES` (criterio 5)."""
	planes = mensualidades(texto_landing_js)
	nombres = sorted(o.get("name", "") for o in ofertas)
	if nombres != sorted(planes):
		return [f"las ofertas son {nombres} y los planes {sorted(planes)}"]
	problemas = []
	for oferta in ofertas:
		nombre = oferta["name"]
		if float(oferta.get("price", "nan")) != planes[nombre]:
			problemas.append(f"{nombre}: price {oferta.get('price')} no es la mensual {planes[nombre]} de PLANES")
		if oferta.get("priceCurrency") != "USD":
			problemas.append(f"{nombre}: priceCurrency {oferta.get('priceCurrency')} no es USD")
	return problemas


class TestDatosEstructurados(unittest.TestCase):
	def aplicacion(self, ruta: str) -> dict:
		"""El único `SoftwareApplication` de la página; si no lo hay, falla con una aserción."""
		halladas = de_tipo(ruta, "SoftwareApplication")
		self.assertEqual(len(halladas), 1, f"{ruta}: se esperaba un SoftwareApplication, hay {len(halladas)}")
		return halladas[0]

	def miga_final(self, ruta: str) -> list[dict]:
		"""Los elementos del único `BreadcrumbList` de la página."""
		halladas = de_tipo(ruta, "BreadcrumbList")
		self.assertEqual(len(halladas), 1, f"{ruta}: se esperaba un BreadcrumbList, hay {len(halladas)}")
		elementos = halladas[0].get("itemListElement", [])
		self.assertEqual(len(elementos), 2, f"{ruta}: las migas deben tener 2 elementos")
		return elementos

	# RN-2 · H-157 (criterio 1)
	def test_criterio_1_el_inicio_declara_un_solo_website(self):
		halladas = de_tipo(INICIO, "WebSite")
		self.assertEqual(len(halladas), 1, f"el inicio debe tener un WebSite, hay {len(halladas)}")
		web = halladas[0]
		esperado = {
			"@id": f"{SITIO}/#website",
			"name": "Univia Tech",
			"url": f"{SITIO}/",
			"inLanguage": "es-EC",
			"publisher": {"@id": ORG},
		}
		self.assertEqual({k: web.get(k) for k in esperado}, esperado)

	# RN-2 · H-157 (criterio 2)
	def test_criterio_2_las_paginas_interiores_declaran_sus_migas(self):
		for ruta, nombre in MIGAS.items():
			with self.subTest(pagina=ruta):
				elementos = self.miga_final(ruta)
				self.assertEqual([e.get("@type") for e in elementos], ["ListItem", "ListItem"])
				self.assertEqual(
					[(e.get("position"), e.get("name")) for e in elementos], [(1, "Inicio"), (2, nombre)]
				)
				self.assertEqual(elementos[0].get("item"), f"{SITIO}/")
				self.assertEqual(elementos[1].get("item"), f"{SITIO}{ruta}")

	# RN-7 · H-157 (criterio 3)
	def test_criterio_3_la_ultima_miga_es_la_url_canonica_en_el_repo_y_en_el_build(self):
		with tempfile.TemporaryDirectory() as temporal:
			salida = Path(temporal) / "dist"
			entorno = {k: v for k, v in os.environ.items() if k != "LANZAMIENTO"}
			build = subprocess.run(
				[sys.executable, str(sitio.RAIZ / "scripts" / "build_produccion.py"), "--salida", str(salida)],
				env=entorno, capture_output=True, text=True,
			)
			self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
			for ruta in MIGAS:
				with self.subTest(pagina=ruta):
					item = self.miga_final(ruta)[1].get("item", "")
					canonical = CANONICAL.findall(sitio.leer(archivo(ruta)))
					self.assertEqual(len(canonical), 1)
					# En el repo cambia el dominio (copia de prueba), no la ruta.
					self.assertEqual(item.replace(SITIO, SITIO_PRUEBA), canonical[0])
					construida = (salida / ruta.strip("/") / "index.html").read_text(encoding="utf-8")
					bloques = [json.loads(b) for b in sitio.JSON_LD.findall(construida)]
					listas = [n for n in nodos(bloques) if "BreadcrumbList" in tipos(n)]
					self.assertEqual(len(listas), 1)
					final = listas[0]["itemListElement"][1]["item"]
					self.assertEqual(CANONICAL.findall(construida), [final])
					self.assertEqual(final, f"{SITIO}{ruta}")

	# RN-1 · H-157 (criterio 4)
	def test_criterio_4_planes_declara_la_misma_aplicacion_que_el_inicio(self):
		inicio = self.aplicacion(INICIO)
		planes = self.aplicacion(PLANES)
		self.assertEqual(len(inicio["offers"]), 4)
		for campo in CAMPOS_DE_LA_APLICACION:
			with self.subTest(campo=campo):
				self.assertEqual(planes.get(campo), inicio[campo])

	# RN-1 · H-157 (criterio 5)
	def test_criterio_5_las_ofertas_de_inicio_y_planes_salen_de_planes(self):
		landing = sitio.landing_js()
		# El lector de nombres y el de `sitio.planes()` ven las mismas mensualidades.
		self.assertEqual(sorted(mensualidades(landing).values()), sorted(p["mensual"] for p in sitio.planes().values()))
		self.assertEqual(len(mensualidades(landing)), 4)
		for ruta in (INICIO, PLANES):
			with self.subTest(pagina=ruta):
				ofertas = self.aplicacion(ruta)["offers"]
				self.assertEqual(len(ofertas), 4)
				self.assertEqual(desfases(ofertas, landing), [])

	# RN-1 · H-157 (criterio 5): con una copia temporal de PLANES con un precio cambiado, el desfase se detecta
	def test_criterio_5_un_precio_cambiado_en_una_copia_de_planes_se_detecta(self):
		original = sitio.landing_js()
		nombre, mensual = next(iter(mensualidades(original).items()))
		cambiado, veces = re.subn(r"(\bmensual:)([\d.]+)", lambda m: f"{m[1]}{float(m[2]) + 1:.2f}", original, count=1)
		self.assertEqual(veces, 1)
		with tempfile.TemporaryDirectory() as temporal:
			copia = Path(temporal) / "landing.js"
			copia.write_text(cambiado, encoding="utf-8")
			problemas = desfases(self.aplicacion(INICIO)["offers"], copia.read_text(encoding="utf-8"))
		self.assertEqual(len(problemas), 1, problemas)
		self.assertIn(nombre, problemas[0])
		self.assertIn(str(round(mensual + 1, 2)), problemas[0])

	# RN-8 · H-157 (criterio 6)
	def test_criterio_6_las_ofertas_declaran_que_no_incluyen_iva(self):
		for ruta in (INICIO, PLANES):
			with self.subTest(pagina=ruta):
				ofertas = self.aplicacion(ruta)["offers"]
				self.assertEqual(len(ofertas), 4)
				for oferta in ofertas:
					with self.subTest(oferta=oferta.get("name")):
						detalle = oferta.get("priceSpecification")
						self.assertIsInstance(detalle, dict, "falta priceSpecification")
						self.assertEqual(detalle.get("price"), oferta["price"])
						self.assertEqual(detalle.get("priceCurrency"), oferta["priceCurrency"])
						self.assertIs(detalle.get("valueAddedTaxIncluded"), False)

	# RN-2 · H-157 (criterio 7)
	def test_criterio_7_nosotros_identifica_la_organizacion_y_conserva_sus_datos(self):
		paginas = de_tipo(NOSOTROS, "AboutPage")
		self.assertEqual(len(paginas), 1)
		organizacion = dict(paginas[0]["mainEntity"])
		self.assertEqual(organizacion.pop("@id", None), ORG)
		self.assertEqual(organizacion, {
			"@type": "Organization",
			"name": "Univia Tech",
			"sameAs": [
				"https://www.linkedin.com/company/univiatech/",
				"https://www.facebook.com/univiatech/",
				"https://www.instagram.com/univiatech/",
			],
			"url": f"{SITIO}/",
			"logo": f"{SITIO}/media/logo-mask.png",
			"slogan": "Todo bajo control",
			"description": "ERP para pymes ecuatorianas: centraliza finanzas, operaciones y gestión comercial en un solo "
			               "sistema, con implementación consultiva y soporte local.",
			"areaServed": "EC",
		})

	# RN-3 · H-157 (criterio 8): guarda, pasa también hoy
	def test_criterio_8_json_valido_sin_faq_nuevas_ni_tipos_prohibidos(self):
		for ruta in TOCADAS:
			for numero, bloque in enumerate(sitio.JSON_LD.findall(sitio.leer(archivo(ruta))), 1):
				with self.subTest(pagina=ruta, bloque=numero):
					try:
						json.loads(bloque)
					except ValueError as error:
						self.fail(f"JSON no válido: {error}")
		con_faq = [sitio.ruta(p) for p in sitio.paginas() for n in nodos(sitio.json_ld(p)) if "FAQPage" in tipos(n)]
		self.assertEqual(sorted(con_faq), sorted(CON_FAQ))
		for pagina in sitio.paginas():
			with self.subTest(pagina=sitio.ruta(pagina)):
				presentes = {t for n in nodos(sitio.json_ld(pagina)) for t in tipos(n)}
				self.assertEqual(presentes & PROHIBIDOS, set())


if __name__ == "__main__":
	unittest.main()
