"""H-MED · Desarrollos a la medida como diferenciador en la portada del inicio (RN-2, RN-3, RN-12 · CU-1, CU-4).

Historia: specs/spec/historias/H-MED-desarrollos-a-medida-en-portada.md (criterios 1 a 8), repo privado
univia-landing-specs. Sin navegador: lee el HTML y el CSS del repo. El criterio 2 (textos de los rasgos) va en
`test_vis1_estructura.py::RasgosDelHero`; el 6 (375 y 1440 px) lo revisan a mano `disenador` y `qa`.
"""

import html
import re
import unittest

from tests.estaticas import sitio
from tests.estaticas.test_vis1_estructura import css, pagina, reglas_base

BAJADA = ("Un solo sistema para contabilidad, ventas e inventario, que ajustamos a tu forma de trabajar. "
	"Con facturación electrónica y soporte local.")
PREGUNTA = "¿Se conecta con otros sistemas?"
RESPUESTA = ("Sí. Smart incluye tableros de BI, Next incluye integración con plataformas de pago y One incluye "
	"integraciones por API REST y webhooks con datos en tiempo real. Los desarrollos a medida y las integraciones "
	"complejas se revisan aparte.")


def texto_de(fragmento: str) -> str:
	return " ".join(html.unescape(re.sub(r"<[^>]+>", "", fragmento)).split())


def hero() -> str:
	m = re.search(r'<section class="hero">(.*?)</section>', pagina("index.html"), re.S)
	assert m, "El inicio no tiene la sección .hero"
	return m.group(1)


def meta(atributo: str, nombre: str) -> str | None:
	m = re.search(rf'<meta {atributo}="{re.escape(nombre)}" content="([^"]*)"', pagina("index.html"))
	return m.group(1) if m else None


class TitularYBajada(unittest.TestCase):
	# RN-2 · H-MED criterio 1
	def test_titulo_a_la_medida_con_el_lema_resaltado(self):
		m = re.search(r"<h1\b[^>]*>(.*?)</h1>", hero(), re.S)
		self.assertIsNotNone(m, "El hero no tiene h1")
		self.assertEqual(texto_de(m.group(1)), "Todo bajo control, a la medida de tu negocio.")
		self.assertEqual([texto_de(e) for e in re.findall(r"<em>(.*?)</em>", m.group(1), re.S)], ["Todo bajo control,"])

	# RN-2 · H-MED criterio 1
	def test_bajada_dice_que_ajustamos_el_sistema(self):
		m = re.search(r'<p class="lead">(.*?)</p>', hero(), re.S)
		self.assertIsNotNone(m, "El hero no tiene p.lead")
		self.assertEqual(texto_de(m.group(1)), BAJADA)

	# RN-2 · H-MED criterio 1
	def test_hero_ya_no_dice_alineado_al_sri(self):
		self.assertNotIn("alineado al sri", texto_de(hero()).lower())


class NombreDeLaListaDeRasgos(unittest.TestCase):
	# RN-2 · H-MED criterio 3
	def test_aria_label_neutro_sin_planes_ni_incluido(self):
		m = re.search(r'<ul\b[^>]*class="chips"[^>]*>', hero())
		self.assertIsNotNone(m, "El hero no tiene ul.chips")
		etiqueta = re.search(r'aria-label="([^"]*)"', m.group(0))
		self.assertIsNotNone(etiqueta, "ul.chips no tiene aria-label")
		self.assertNotRegex(etiqueta.group(1), r"(?i)incluid|\b(start|smart|next|one)\b")
		self.assertEqual(etiqueta.group(1), "Por qué Univia")


class LaMedidaNoVaIncluida(unittest.TestCase):
	# RN-2, RN-3 · H-MED criterio 4: ningún texto del hero la da por incluida ni le pone precio, plazo o cifra
	def test_hero_no_ofrece_la_medida_como_incluida(self):
		trozos = [t for t in (texto_de(x) for x in re.split(r"</(?:h1|p|li|a)>", hero())) if "medida" in t.lower()]
		for trozo in trozos:
			with self.subTest(texto=trozo):
				self.assertNotRegex(trozo, r"(?i)incluid|incluy|gratis|\$|%|\d+\s*(días?|semanas?|meses|horas?)")

	# RN-2, RN-3 · H-MED criterio 4: la pregunta frecuente no cambia y el HTML y el JSON-LD dicen lo mismo
	def test_pregunta_de_otros_sistemas_no_cambia(self):
		en_html = re.search(rf"{re.escape(PREGUNTA)}</summary><p>(.*?)</p>", pagina("index.html"), re.S)
		self.assertIsNotNone(en_html, "Falta la pregunta en el HTML")
		self.assertEqual(texto_de(en_html.group(1)), RESPUESTA)
		preguntas = [q for bloque in sitio.json_ld(sitio.RAIZ / "index.html") if bloque.get("@type") == "FAQPage"
			for q in bloque["mainEntity"]]
		self.assertEqual([q["acceptedAnswer"]["text"] for q in preguntas if q["name"] == PREGUNTA], [RESPUESTA])

	# RN-2 · H-MED criterio 4: /planes/ sigue diciendo que los desarrollos a medida se cotizan aparte
	def test_planes_sigue_cotizando_la_medida_aparte(self):
		self.assertRegex(texto_de(pagina("planes/index.html")), r"Se cotizan aparte:?\s*Desarrollos a medida")


class LoQueNoCambia(unittest.TestCase):
	# RN-12 · H-MED criterio 5: la línea de la oferta del hero
	# H-USR (OK de Joy, 2026-12-22): el 5 de Start ya viene escrito en el HTML
	def test_linea_de_la_oferta_no_cambia(self):
		m = re.search(r'<a class="oferta" href="planes/">(.*?)</a>', hero(), re.S)
		self.assertIsNotNone(m, "El hero no tiene la línea de la oferta")
		self.assertEqual(texto_de(m.group(1)),
			"$79,99al mes + IVA · Univia Start, 5 usuariosActivación $280 + IVA, pago únicoVer plan →")

	# RN-2 · H-MED criterio 7: metadatos para buscadores y para compartir
	# Textos cambiados por H-MED2 (criterios 1, 2, 4 y 5), con OK de Joy en la parada 1 (2026-12-22)
	def test_metadatos_del_inicio_no_cambian(self):
		esperado = {
			("name", "description"): "ERP para pymes ecuatorianas: contabilidad, facturación electrónica SRI, ATS, compras, "
				"ventas e inventario con soporte local. Desde $79,99 + IVA al mes.",
			("property", "og:title"): "Univia Tech: todo bajo control, a la medida de tu negocio",
			("property", "og:description"): BAJADA,
			("property", "og:image"): "https://landing.univiatech.com/assets/img/og/inicio.jpg",
			("property", "og:image:alt"): "Univia Tech: Todo bajo control, a la medida de tu negocio.",
		}
		for (atributo, nombre), valor in esperado.items():
			with self.subTest(meta=nombre):
				self.assertEqual(meta(atributo, nombre), valor)


class RasgosEntreLaBajadaYLosBotones(unittest.TestCase):
	# RN-2 · H-MED criterio 8 (parada 1)
	def test_rasgos_van_despues_de_la_bajada_y_antes_de_los_botones(self):
		bloque = hero()
		marcas = [re.search(p, bloque) for p in (r'<p class="lead"', r'<ul\b[^>]*class="chips"', r'<div class="ctas"')]
		self.assertTrue(all(marcas), "Falta p.lead, ul.chips o div.ctas en el hero")
		lead, chips, ctas = (m.start() for m in marcas)
		self.assertLess(lead, chips, "Los rasgos deben ir después de la bajada")
		self.assertLess(chips, ctas, "Los rasgos deben ir antes de los botones")

	# RN-2 · H-MED criterio 8: un rasgo no se parte entre renglones
	def test_un_rasgo_no_se_parte(self):
		en_pagina = "".join(re.findall(r"<style>(.*?)</style>", pagina("index.html"), re.S))
		decl = " ".join(reglas_base(css("landing.css") + en_pagina, ".hero .chips li"))
		self.assertRegex(decl, r"white-space\s*:\s*nowrap", f"`.hero .chips li` no evita el corte: {decl}")


if __name__ == "__main__":
	unittest.main()
