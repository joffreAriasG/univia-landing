"""Mejoras visuales · comportamiento de H-VIS-1 y H-VIS-2 en el navegador (RN-1, RN-5, RN-12 · CU-1, CU-2, CU-5).

Historia: specs/spec/historias/H-VIS-mejoras-visuales.md (criterios 1.2, 1.3, 2.2, 2.5, 2.8, 2.11). Propuesta:
specs/diseno/mejoras-visuales-2026-12-21.md (repo privado univia-landing-specs). El ERP está simulado con `route`
(`erp_simulado.py`, ADR 0007): ningún lead real. Los textos nuevos (h2 y p de la banda, línea del plan) los decide el
redactor: aquí solo se prueba que existan y la forma «Demo de Univia <Plan>» + «cambiar».
A mano (no hay prueba): 1.9 (parte visual) y 2.6 (CLS con CPU ×4 en `test_planes_sin_saltos.py`, ya existente).
"""

import re
import unittest

from tests.navegador.erp_simulado import PruebaConErpSimulado
from tests.navegador.servidor import PruebaEnNavegador

# Contraste WCAG de cada texto de la tarjeta Smart contra su fondo efectivo
CONTRASTE_SMART = """() => {
	const lum = ([r, g, b]) => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); };
		return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
	const rgba = s => s.match(/[\\d.]+/g).map(Number);
	const fondo = e => { for (; e; e = e.parentElement) { const c = rgba(getComputedStyle(e).backgroundColor);
		if (c.length < 4 || c[3] > 0) return c; } return [255, 255, 255, 1]; };
	const t = document.querySelector('#plans .plan.featured'); if (!t) return null;
	const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
	const hojas = [...t.querySelectorAll('*')].filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())
		&& getComputedStyle(e).visibility !== 'hidden');
	return {fondoTarjeta: fondo(t), textos: hojas.map(e => ({texto: e.textContent.trim().slice(0, 30), color: rgba(getComputedStyle(e).color),
		ratio: Math.round(ratio(rgba(getComputedStyle(e).color), fondo(e)) * 100) / 100}))};
}"""

# Rectángulos de cada línea de texto de precio o activación y del botón de WhatsApp flotante
TAPADOS = """() => {
	const w = document.querySelector('.wa-float').getBoundingClientRect();
	const cruza = r => r.width > 0 && r.height > 0 && r.left < w.right && r.right > w.left && r.top < w.bottom && r.bottom > w.top
		&& r.bottom > 0 && r.top < innerHeight;
	const tapados = [];
	for (const e of document.querySelectorAll('#plans .price, #plans .arranque, #plans .arranque *')) {
		for (const n of e.childNodes) { if (n.nodeType !== 3 || !n.textContent.trim()) continue;
			const rg = document.createRange(); rg.selectNodeContents(n);
			for (const r of rg.getClientRects()) if (cruza(r)) tapados.push(n.textContent.trim()); } }
	return [...new Set(tapados)];
}"""

FILAS = """() => [...document.querySelectorAll('#plans .plan')].map(c => {
	const y = s => { const e = c.querySelector(s); return e ? Math.round(e.getBoundingClientRect().top + scrollY) : null; };
	return {nombre: c.querySelector('h3').textContent.trim(), descripcion: y('.for'), precio: y('.price'), activacion: y('.arranque'),
		datos: y('.datos'), lista: y('.datos + ul'), boton: y('.btn')}; })"""


class TestCalendarioCerca(PruebaEnNavegador):
	ancho, alto = 375, 812

	# RN-1 · H-VIS-1 criterio 1.2 · agendar_demo.feature «el calendario queda cerca en el celular»
	# (el cambio de orden de M1 y la banda de M2 suman alto antes de la agenda: sigue con los márgenes de 40 y 80 px)
	def test_calendario_antes_de_7000(self):
		for ancho, alto, holgura in ((360, 800, 40), (375, 812, 80)):
			with self.subTest(ancho=ancho):
				self.pagina.set_viewport_size({"width": ancho, "height": alto})
				p = self.abrir("/")
				p.wait_for_function("document.querySelectorAll('#plans .plan').length === 4")
				p.evaluate("document.fonts.ready.then(() => true)")
				y = p.evaluate("document.getElementById('agenda').getBoundingClientRect().top + scrollY")
				self.assertLess(y, 7000 - holgura, f"A {ancho} px el calendario empieza a {y:.0f} px (tope {7000 - holgura})")


class TestFilasAlineadas(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# RN-1 · H-VIS-2 criterio 2.5 (M4): el precio (y cada fila) cae a la misma altura en las cuatro tarjetas
	def test_filas_comunes_a_1440(self):
		for camino in ("/planes/", "/"):
			self.abrir(camino)
			self.pagina.wait_for_function("document.querySelectorAll('#plans .plan').length === 4")
			self.pagina.evaluate("document.fonts.ready.then(() => true)")
			for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
				self.pagina.click(boton)
				tarjetas = self.pagina.evaluate(FILAS)
				for fila in ("descripcion", "precio", "activacion", "datos", "lista", "boton"):
					with self.subTest(pagina=camino, modo=modo, fila=fila):
						alturas = [t[fila] for t in tarjetas]
						self.assertEqual(len(alturas), 4)
						self.assertLessEqual(max(alturas) - min(alturas), 2,
							f"«{fila}» no queda a la misma altura en las 4 tarjetas: {dict(zip([t['nombre'] for t in tarjetas], alturas))}")


class TestSmartOscura(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# RN-1 · H-VIS-2 criterio 2.2 (M3): la tarjeta Smart es grafito y todo su texto cumple AA (≥ 4,5:1)
	def test_smart_grafito_con_contraste_aa(self):
		for camino in ("/planes/", "/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan.featured")
			for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
				self.pagina.click(boton)
				datos = self.pagina.evaluate(CONTRASTE_SMART)
				with self.subTest(pagina=camino, modo=modo):
					self.assertEqual(datos["fondoTarjeta"][:3], [38, 38, 38], f"La tarjeta Smart no es grafito #262626: {datos['fondoTarjeta']}")
					self.assertTrue(datos["textos"])
					flojos = [t for t in datos["textos"] if t["ratio"] < 4.5]
					self.assertEqual(flojos, [], "Textos de Smart bajo AA (4,5:1)")

	# RN-1 · H-VIS-2 criterio 2.2: es el único bloque oscuro de la fila (las otras tres tarjetas y su `.arranque` son claros)
	def test_unico_bloque_oscuro_de_la_fila(self):
		self.abrir("/planes/")
		self.pagina.wait_for_function("document.querySelectorAll('#plans .plan').length === 4")
		oscuros = self.pagina.evaluate("""() => [...document.querySelectorAll('#plans .plan, #plans .plan .arranque')].filter(e => {
			const c = getComputedStyle(e).backgroundColor.match(/[\\d.]+/g).map(Number);
			return (c.length < 4 || c[3] > 0) && (.2126 * c[0] + .7152 * c[1] + .0722 * c[2]) < 90; })
			.map(e => (e.closest('.plan').querySelector('h3').textContent.trim()) + (e.classList.contains('arranque') ? ' · arranque' : ''))""")
		self.assertEqual(oscuros, ["Univia Smart"], f"Bloques oscuros en las tarjetas: {oscuros}")


class TestWaFlotanteNoTapaPrecios(PruebaEnNavegador):
	ancho, alto = 375, 812

	# RN-1 · H-VIS-2 criterio 2.11 (M12a) · CU-2: en el pliegue de /planes/ el `.wa-float` no tapa precio ni activación
	def test_wa_float_no_tapa_texto_de_precio(self):
		self.abrir("/planes/")
		self.pagina.wait_for_function("document.querySelectorAll('#plans .plan').length === 4")
		self.pagina.evaluate("document.fonts.ready.then(() => true)")
		self.pagina.wait_for_selector(".wa-float", state="visible")
		self.pagina.wait_for_timeout(300)
		self.assertEqual(self.pagina.evaluate(TAPADOS), [], "El botón de WhatsApp tapa texto de precio o activación en el pliegue")

	# RN-1 · H-VIS-2 criterio 2.11: y al bajar por las tarjetas (el flotante acompaña el scroll)
	def test_wa_float_no_tapa_al_recorrer_las_tarjetas(self):
		self.abrir("/planes/")
		self.pagina.wait_for_function("document.querySelectorAll('#plans .plan').length === 4")
		self.pagina.evaluate("document.fonts.ready.then(() => true)")
		tapados = set()
		alto = self.pagina.evaluate("document.getElementById('plans').getBoundingClientRect().bottom + scrollY")
		for y in range(0, int(alto), 120):
			self.pagina.evaluate(f"scrollTo(0, {y})")
			self.pagina.wait_for_timeout(60)
			if self.pagina.is_visible(".wa-float:not(.away)"):
				tapados.update(self.pagina.evaluate(TAPADOS))
		self.assertEqual(sorted(tapados), [], "El botón de WhatsApp tapa texto de precio o activación al recorrer las tarjetas")


class TestLineaDelPlan(PruebaConErpSimulado):
	ancho, alto = 375, 812

	def abrir_y_elegir(self, plan: str):
		self.erp()
		self.abrir_con_agenda("/planes/?prueba=1")
		self.pagina.wait_for_selector("#plans .plan")
		self.pagina.locator("#plans .plan", has=self.pagina.get_by_role("heading", name=f"Univia {plan}")).locator("a.btn").click()
		self.pagina.wait_for_selector("#agenda .ag-grid")

	# RN-5 · H-VIS-2 criterio 2.8 (M5.2) · CU-5: tras «Quiero Smart», sobre el calendario dice «Demo de Univia Smart · cambiar»
	def test_linea_de_plan_sobre_el_calendario(self):
		self.abrir_y_elegir("Smart")
		linea = self.pagina.locator("#agenda").get_by_text(re.compile(r"Demo de Univia Smart"))
		self.assertEqual(linea.count(), 1, "No hay una línea «Demo de Univia Smart» en la agenda")
		cambiar = self.pagina.locator("#agenda").get_by_role("button", name=re.compile(r"^cambiar", re.I)).or_(
			self.pagina.locator("#agenda").get_by_role("link", name=re.compile(r"^cambiar", re.I)))
		self.assertEqual(cambiar.count(), 1, "La línea del plan no tiene el control «cambiar»")
		y_linea, y_grilla = linea.first.bounding_box()["y"], self.pagina.locator("#agenda .ag-grid").bounding_box()["y"]
		self.assertLess(y_linea, y_grilla, "La línea del plan no está sobre el calendario")

	# RN-5 · H-VIS-2 criterio 2.8: la línea sale de #f-plan y el lead sigue llevando el plan y su origen
	def test_el_lead_sigue_llevando_el_plan(self):
		self.abrir_y_elegir("Smart")
		self.assertEqual(self.pagina.input_value("#f-plan"), "Univia Smart")
		self.assertEqual(self.pagina.locator("#agenda").get_by_text(re.compile(r"Demo de Univia Smart")).count(), 1)
		self.pagina.locator("#agenda .ag-sin").click()
		self.llenar_datos(plan="Univia Smart")
		self.enviar()
		lead = self.pagina.evaluate("window.__leads[0]")
		self.assertEqual(lead["plan"], "Univia Smart")


if __name__ == "__main__":
	unittest.main()
