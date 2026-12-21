"""Mejoras visuales · entrega H-VIS-2 · planes y agenda (RN-1, RN-5, RN-8, RN-12 · CU-1, CU-2, CU-5 · ADR 0003).

Historia: specs/spec/historias/H-VIS-mejoras-visuales.md (criterios 2.1 a 2.11). Propuesta de diseño aprobada:
specs/diseno/mejoras-visuales-2026-12-21.md (M3, M4, M5, M10, M12), repo privado univia-landing-specs. M3 reabre H-78
(opción A) con la aprobación de Joy del 2026-12-21: `.arranque` pasa a claro y la tarjeta Smart a grafito.
Sin navegador: lee CSS, JS y HTML del repo. El contraste, la altura de las filas, el CLS y el `.wa-float` los mide
`tests/navegador/test_vis_navegador.py`. A mano (disenador): 2.1 y 2.2 a la vista y 2.6 con CPU ×4.
"""

import re
import unittest

from tests.estaticas import sitio
from tests.estaticas.test_vis1_estructura import css, reglas_base

MONTO = re.compile(r"\$\s?\d")
NOMBRES_DE_PLAN = {"Start", "Smart", "Next", "One"}


def agenda_js() -> str:
	return (sitio.RAIZ / "assets" / "js" / "agenda.js").read_text(encoding="utf-8")


def unidas(selector: str) -> str:
	return " ".join(reglas_base(css("landing.css"), selector))


class ArranqueClaroYSmartOscura(unittest.TestCase):
	# RN-12 · H-VIS-2 criterio 2.1 (M3): `.arranque` claro (fondo --bg, borde --line, «$0,00» en --ink)
	def test_arranque_es_claro(self):
		decl = unidas(".plan .arranque")
		self.assertTrue(decl, "No hay regla `.plan .arranque`")
		self.assertNotRegex(decl, r"background\s*:\s*#262626", f"`.arranque` sigue grafito: {decl}")
		self.assertRegex(decl, r"background\s*:\s*var\(--bg\)", f"`.arranque` no usa fondo --bg: {decl}")
		self.assertRegex(decl, r"border\s*:[^;]*var\(--line\)", f"`.arranque` no tiene borde --line: {decl}")

	# RN-12 · H-VIS-2 criterio 2.1 (M3): «$0,00» en --ink; el rayo lima sigue como único acento
	def test_cero_en_tinta_y_rayo_lima(self):
		self.assertRegex(unidas(".plan .arranque .cero"), r"color\s*:\s*var\(--ink\)", "«$0,00» no va en --ink")
		self.assertRegex(unidas(".plan .arranque .rayo"), r"color\s*:\s*(#f5ff86|var\(--accent\))", "El rayo ya no es lima")

	# RN-1 · H-VIS-2 criterio 2.2 (M3): toda la tarjeta Smart es grafito con texto Alabaster y botón lima
	def test_smart_es_grafito_con_botón_lima(self):
		tarjeta = unidas(".plan.featured")
		self.assertRegex(tarjeta, r"background\s*:\s*#262626", f"La tarjeta Smart no es grafito: {tarjeta}")
		self.assertRegex(tarjeta, r"color\s*:\s*(#e9e5dc|var\(--bg\))", f"El texto de Smart no es Alabaster: {tarjeta}")
		boton = unidas(".plan.featured .btn-primary") + unidas(".plan.featured .btn")
		self.assertRegex(boton, r"background\s*:\s*(#f5ff86|var\(--accent\))", "El botón de Smart no es lima")

	# RN-1 · H-VIS-2 criterio 2.2: es el único bloque oscuro de la fila (las otras tarjetas no son grafito)
	def test_las_otras_tarjetas_no_son_oscuras(self):
		self.assertNotRegex(unidas(".plan"), r"background\s*:\s*#262626")


class ChipsDeModulos(unittest.TestCase):
	# RN-1 · H-VIS-2 criterio 2.9 (M10): chip de 0,78 rem, peso 600, borde --line, radio 999 px
	def test_etiqueta_de_plan_es_chip_legible(self):
		decl = unidas(".mod i")
		self.assertRegex(decl, r"font-size\s*:\s*\.78rem", f"Tamaño del chip: {decl}")
		self.assertRegex(decl, r"font-weight\s*:\s*600|font\s*:\s*600", f"Peso del chip: {decl}")
		self.assertRegex(decl, r"border\s*:[^;]*var\(--line\)", f"Borde del chip: {decl}")
		self.assertRegex(decl, r"border-radius\s*:\s*999px", f"Radio del chip: {decl}")

	# RN-1 · H-VIS-2 criterio 2.9: un mismo tono para los 4 planes (sin reglas por plan) y solo nombres de PLANES
	def test_mismo_tono_y_planes_de_PLANES(self):
		hoja = css("landing.css")
		self.assertNotRegex(hoja, r"\.mod i\.\w+|\.mod i\[", "Hay colores por plan en los chips")
		texto = (sitio.RAIZ / "plataforma" / "index.html").read_text(encoding="utf-8")
		modulos = re.search(r'<section\b[^>]*id="modulos".*?</section>', texto, re.S).group(0)
		usados = set(re.findall(r"<i>([^<]+)</i>", modulos))
		self.assertTrue(usados, "No hay etiquetas de plan en #modulos")
		self.assertLessEqual(usados, NOMBRES_DE_PLAN)
		for nombre in usados:
			self.assertIn(f"Univia {nombre}", sitio.bloque_planes(), f"«{nombre}» no está en PLANES")


class BolsasLlevanALaAgenda(unittest.TestCase):
	# RN-1 · H-VIS-2 criterio 2.10 (M12b) · CU-1: «Solicitar» de las bolsas va a #agenda
	def test_solicitar_va_a_agenda(self):
		texto = (sitio.RAIZ / "planes" / "index.html").read_text(encoding="utf-8")
		enlaces = re.findall(r'<a\b[^>]*\bdata-bolsa="[^"]*"[^>]*>', texto)
		self.assertEqual(len(enlaces), 3, "Se esperan 3 bolsas con «Solicitar»")
		for a in enlaces:
			with self.subTest(enlace=a[:80]):
				self.assertIn('href="#agenda"', a, "«Solicitar» no lleva a #agenda")


class AgendaSinFriccion(unittest.TestCase):
	# RN-5 · H-VIS-2 criterio 2.7 (M5.1) · CU-1: «Prefiero que me contacten» ya no es botón primario
	def test_prefiero_que_me_contacten_no_es_primario(self):
		m = re.search(r"boton\(\s*'([^']*)'\s*,\s*'Prefiero que me contacten para coordinar'", agenda_js())
		self.assertIsNotNone(m, "No se encontró el botón «Prefiero que me contacten para coordinar» en agenda.js")
		clases = m.group(1)
		self.assertNotIn("btn-primary", clases, f"Sigue siendo primario: {clases}")
		self.assertIn("ag-sin", clases, "Debe conservar la clase `ag-sin` (la usan las pruebas del lead sin agenda)")
		self.assertRegex(clases, r"btn-ghost|ag-enlace", "Debe ser `btn-ghost` o un enlace subrayado")

	# RN-5 · H-VIS-2 criterio 2.8 (M5.2) · CU-5: línea «Demo de Univia X · cambiar» leída de #f-plan
	def test_linea_del_plan_se_lee_de_f_plan(self):
		js = agenda_js()
		self.assertTrue("Demo de Univia" in js, "agenda.js no escribe la línea «Demo de Univia <Plan>»")
		self.assertTrue("cambiar" in js.lower().replace("'cambiar'", "cambiar"), "La línea del plan no tiene el control «cambiar»")
		self.assertTrue("f-plan" in js, "La línea del plan no se lee de #f-plan")


class PreciosSoloDePLANES(unittest.TestCase):
	# RN-1 · H-VIS-2 criterio 2.4 · ADR 0003: el cambio de estilo no escribe cifras a mano
	def test_sin_cifras_nuevas_en_css_ni_agenda(self):
		for nombre, texto in (("landing.css", css("landing.css")), ("agenda.js", agenda_js())):
			with self.subTest(archivo=nombre):
				sin_comentarios = re.sub(r"/\*.*?\*/|//[^\n]*", "", texto, flags=re.S)
				self.assertIsNone(MONTO.search(sin_comentarios), f"{nombre} escribe un monto a mano")

	# RN-1 · H-VIS-2 criterio 2.4: el «$0,00» de las tarjetas sale de `implementacion`, no de un literal
	def test_cero_sale_de_la_fuente_unica(self):
		self.assertNotIn("$0,00", sitio.landing_js().replace("$0,00 (", ""))


if __name__ == "__main__":
	unittest.main()
