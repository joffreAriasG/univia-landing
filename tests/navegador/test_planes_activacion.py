"""Planes: costo de implementación $0,00, activación y tiempo en tarjetas y tabla; capacitación solo en la tabla
(H-ACT criterios 3 y 4 · H-78 criterios 2, 3, 4 y 6 · H-79 criterios 2 y 3 · H-84 criterios 2 a 7 · RN-1 · RN-2 · RN-8 · RN-12).
H-84: textos en specs/textos/h84-capacitacion-tabla.md; diseño en specs/diseno/h84-fila-capacitacion.md (subfila `tr.sub`).

Reemplaza las pruebas de H-53 sobre implementación anual y días y horas. Las cifras se leen de PLANES en la página;
el $0,00 es el valor único de implementación (H-78 criterio 1: no se escribe a mano).
Textos aprobados: specs/textos/planes-h78.md. Diseño aprobado: specs/diseno/h78-implementacion-cero.md (opción A).
"""

import re
import unittest

from tests.navegador.servidor import PruebaEnNavegador

TARJETAS = """() => { const u = window.__univia;
	return [...document.querySelectorAll('#plans .plan')].map((c, i) => { const p = u.PLANES[i];
		const ast = [...c.querySelectorAll('a.ast')].map(a => a.getAttribute('href'));
		const bloque = [...c.querySelectorAll('*')].filter(e => /implementaci/i.test(e.innerText) && /Activación:/.test(e.innerText)
			&& !e.matches('ul, ul *')).pop();
		const lector = [c.textContent, ...[...c.querySelectorAll('[aria-label]')].map(a => a.getAttribute('aria-label'))]
			.join('\\n').replaceAll('\\u00a0', ' ').replace(/\\s+/g, ' ');
		return {id: p.id, activacion: p.activacion === undefined ? null : u.usd(p.activacion),
			horas: p.horasActivacion ?? null, texto: c.innerText.replaceAll('\\u00a0', ' '), asteriscos: ast,
			bloque: bloque ? bloque.innerText.replaceAll('\\u00a0', ' ') : null, lector}; }); }"""
FILAS = """() => [...document.querySelectorAll('#plan-table tr')].map(tr =>
	[...tr.querySelectorAll('th, td')].map(c => c.innerText.replaceAll('\u00a0', ' ').trim()))"""
FILAS_CLASE = """() => [...document.querySelectorAll('#plan-table tr')].map(tr => ({clase: tr.className,
	th: tr.querySelector('th').innerText.replaceAll('\u00a0', ' ').trim(), scope: tr.querySelector('th').getAttribute('scope'),
	celdas: [...tr.querySelectorAll('td')].map(c => c.innerText.replaceAll('\u00a0', ' ').trim()),
	enlaces: tr.querySelectorAll('a').length}))"""
ETIQUETA_CAP = "De esas horas, capacitación"  # specs/textos/h84-capacitacion-tabla.md
CELDAS_CAP = ["4 de 8 horas", "8 de 24 horas", "14 de 62 horas", "20 de 100 horas"]
SIN_PROMESAS = re.compile(r"\b(gratis|sin pago inicial|sin costo inicial|sin costo de)\b", re.I)


class TestTarjetas(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-78 criterios 2 y 3 · H-79 criterio 2 · inicio y planes, mensual y anual
	def test_cada_tarjeta_muestra_implementacion_activacion_y_tiempo(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
				self.pagina.click(boton)
				tarjetas = self.pagina.evaluate(TARJETAS)
				self.assertEqual(len(tarjetas), 4)
				for t in tarjetas:
					with self.subTest(pagina=camino, modo=modo, plan=t["id"]):
						self.assertIsNotNone(t["activacion"], "PLANES no declara `activacion`")
						texto = t["texto"]
						lineas = texto.split("\n")
						# H-78 c2 · el $0,00 lleva el «*» de la nota de variación (ajuste aprobado de planes-h78.md)
						self.assertRegex(texto, r"(?i)costo de implementación\s*(?:\S{1,2}\s*)?\$0,00(?!\*)",
							"Falta «Costo de implementación $0,00» (sin asterisco) en la tarjeta")
						# H-78 c3 · la activación sigue visible, aparte del $0: «Activación: $X + IVA*, pago único»
						self.assertIn(f"Activación: {t['activacion']} + IVA*, pago único", lineas)
						self.assertNotIn("+ activación", texto, "Queda el «+ activación» de antes: suma a un $0")
						self.assertIn(f"{t['horas']} h de activación", lineas)  # H-TAR
						# orden de la propuesta: precio → implementación → activación → datos
						pos = [texto.lower().index(s.lower()) for s in ("Costo de implementación", "Activación:", f"{t['horas']} h de activación")]
						self.assertEqual(pos, sorted(pos), "El orden del bloque no es implementación → activación → datos")
						self.assertLess(texto.index("+ IVA"), texto.lower().index("costo de implementación"),
							"El precio mensual o anual debe ir antes del bloque de implementación")
						# H-79 c2 · sin capacitación
						self.assertNotIn("capacitaci", texto.lower())

	# H-78 criterio 3 · el $0 y la activación van en el mismo bloque, y el $0 no se lee como total ni como «sin costo»
	def test_el_cero_no_oculta_la_activacion(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
				self.pagina.click(boton)
				for t in self.pagina.evaluate(TARJETAS):
					with self.subTest(pagina=camino, modo=modo, plan=t["id"]):
						self.assertIsNotNone(t["bloque"], "No hay un bloque que junte «implementación» y «Activación:»")
						self.assertIn("$0,00", t["bloque"])
						self.assertIn(f"{t['activacion']} + IVA", t["bloque"])
						self.assertIn("pago único", t["bloque"])
						self.assertIsNone(SIN_PROMESAS.search(t["texto"]), "La tarjeta promete «sin costo» o «gratis»")

	# H-78 criterio 3 · el $0,00 no lleva «*»; solo la activación lleva el «*» a la nota de variación
	def test_solo_la_activacion_lleva_asterisco_a_la_nota(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			for t in self.pagina.evaluate(TARJETAS):
				with self.subTest(pagina=camino, plan=t["id"]):
					self.assertEqual(t["asteriscos"], ["#nota-activacion"])
					self.assertNotRegex(t["texto"], r"\$0,00\s*\*")

	# planes-h78.md §1 · lectura para lector de pantalla: el $0 no se oye sin la activación
	def test_lectura_para_lector_de_pantalla(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan")
		for t in self.pagina.evaluate(TARJETAS):
			with self.subTest(plan=t["id"]):
				self.assertIn(f"Costo de implementación: $0,00. Activación: {t['activacion']} + IVA, pago único.", t["lector"])


class TestTabla(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-ACT criterio 4 · H-78 criterio 4 · H-79 criterio 3
	def test_filas_de_implementacion_activacion_y_total_anual_sin_activacion(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plan-table tr")
		filas = {f[0].rstrip("*"): f[1:] for f in self.pagina.evaluate(FILAS)}  # H-DET: la etiqueta de activación lleva «*»
		esperado = self.pagina.evaluate("""() => { const u = window.__univia, P = u.PLANES; return {
			'Costo de implementación': P.map(() => '$0,00'),
			'Activación (pago único, + IVA)': P.map(p => u.usd(p.activacion ?? 0)),
			'Horas de activación': P.map(p => p.horasActivacion + ' horas'),
			'De esas horas, capacitación': P.map(p => p.horasCapacitacion + ' de ' + p.horasActivacion + ' horas'),  // H-84 c2
			'Total anual con descuento (+ IVA)': P.map(p => u.usd(u.anual(p)))}; }""")
		for nombre, valores in esperado.items():
			with self.subTest(fila=nombre):
				self.assertEqual(filas.get(nombre), valores)

	# H-78 criterio 4 · H-84 criterios 2 y 4 · el orden de las filas: implementación justo antes de la activación y la
	# capacitación justo debajo de «Horas de activación» (sustituye a H-79 `test_orden_de_filas_sin_capacitacion`)
	def test_orden_de_filas_con_capacitacion_bajo_las_horas_de_activacion(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plan-table tr")
		etiquetas = [f[0].rstrip("*") for f in self.pagina.evaluate(FILAS)]
		self.assertEqual(etiquetas, ["Usuarios incluidos", "Empresas (RUC) incluidas", "Mensualidad (+ IVA)",
			"Costo de implementación", "Activación (pago único, + IVA)", "Horas de activación",
			ETIQUETA_CAP, "Descuento por pago anual", "Total anual con descuento (+ IVA)",
			"Módulos por industria"])  # [H-116] fila nueva, al final de la tabla (diseño h116: no parte el grupo de activación)

	# H-84 criterios 2, 3 y 5 · RN-2 · RN-12 · la fila: etiqueta y celdas aprobadas, tomadas de PLANES, en mensual y anual
	def test_fila_de_capacitacion_etiqueta_celdas_y_sin_dolares(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plan-table tr")
		for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
			self.pagina.click(boton)
			filas = {f["th"].rstrip("*"): f for f in self.pagina.evaluate(FILAS_CLASE)}
			with self.subTest(modo=modo):
				fila = filas.get(ETIQUETA_CAP)
				self.assertIsNotNone(fila, f"Falta la fila «{ETIQUETA_CAP}» en la tabla")
				self.assertEqual(fila["celdas"], CELDAS_CAP)
				self.assertEqual(fila["scope"], "row")
				self.assertEqual(fila["enlaces"], 0, "La fila no lleva asterisco ni enlaces (textos aprobados)")
				plano = " ".join([fila["th"], *fila["celdas"]])
				self.assertNotIn("$", plano)  # criterio 5: sin desglose en dólares ni $35/h
				self.assertNotIn("*", plano)
				self.assertNotRegex(plano, r"(?i)incluid|gratis|extra|adicional|\+")  # criterio 3: parte de la activación, no un extra

	# H-84 criterio 4 y diseño aprobado · subfila (`tr.sub`) pegada a «Horas de activación»; el resto de filas no es subfila
	def test_la_fila_es_una_subfila_de_horas_de_activacion(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plan-table tr")
		filas = self.pagina.evaluate(FILAS_CLASE)
		etiquetas = [f["th"].rstrip("*") for f in filas]
		self.assertIn(ETIQUETA_CAP, etiquetas, "Falta la fila de capacitación")
		i = etiquetas.index(ETIQUETA_CAP)
		self.assertEqual(etiquetas[i - 1], "Horas de activación")
		self.assertIn("sub", filas[i]["clase"].split(), "La fila debe llevar la clase `sub` (specs/diseno/h84-fila-capacitacion.md)")
		self.assertEqual([f["th"] for f in filas if "sub" in f["clase"].split()], [ETIQUETA_CAP], "Solo esa fila es subfila")
		estilos = self.pagina.evaluate("""() => { const tr = document.querySelector('#plan-table tr.sub'); if (!tr) return null;
			const th = getComputedStyle(tr.querySelector('th')), td = getComputedStyle(tr.querySelector('td')),
				ref = getComputedStyle(document.querySelector('#plan-table tr:not(.sub) th'));
			return {sangria: parseFloat(th.paddingLeft) - parseFloat(ref.paddingLeft), borde: parseFloat(td.borderTopWidth),
				fuente: parseFloat(td.fontSize) < parseFloat(getComputedStyle(document.querySelector('#plan-table tr:not(.sub) td')).fontSize)}; }""")
		self.assertIsNotNone(estilos)
		self.assertGreater(estilos["sangria"], 0, "La etiqueta de la subfila debe ir con sangría")
		self.assertEqual(estilos["borde"], 0, "La subfila no lleva borde superior")
		self.assertTrue(estilos["fuente"], "La subfila usa texto un punto menor")


class TestTablaMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	# H-84 criterio 7 · «las tablas caben en 375 px»: etiqueta completa, la tabla se desliza y la página no
	def test_la_fila_cabe_sin_desbordar_la_pagina(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plan-table tr")
		datos = self.pagina.evaluate("""() => { const tr = document.querySelector('#plan-table tr.sub');
			if (!tr) return null; const th = tr.querySelector('th'), env = document.querySelector('.table-wrap'),
				d = document.documentElement, lh = parseFloat(getComputedStyle(th).lineHeight) || parseFloat(getComputedStyle(th).fontSize) * 1.3;
			return {texto: th.innerText.trim(), recortada: th.scrollWidth > th.clientWidth + 1, lineas: Math.round(th.clientHeight / lh),
				pagina: d.scrollWidth - d.clientWidth, desliza: env.scrollWidth > env.clientWidth,
				overflowX: getComputedStyle(env).overflowX,
				pista: document.querySelector('.swipe-hint') ? document.querySelector('.swipe-hint').innerText : ''}; }""")
		self.assertIsNotNone(datos, "Falta la fila de capacitación (tr.sub)")
		self.assertEqual(datos["texto"], ETIQUETA_CAP)  # se lee entera, aunque vaya en varias líneas
		self.assertFalse(datos["recortada"])
		self.assertLessEqual(datos["lineas"], 3, "La etiqueta ocupa más de 3 líneas a 375 px")
		self.assertLessEqual(datos["pagina"], 0, "La página se desborda en horizontal")
		self.assertTrue(datos["desliza"])
		self.assertEqual(datos["overflowX"], "auto")
		self.assertIn("Desliza hacia el lado", datos["pista"])


if __name__ == "__main__":
	unittest.main()
