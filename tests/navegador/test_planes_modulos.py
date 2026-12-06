"""Planes: lo que aún no se entrega aparece como «Próximamente» (H-MOD criterio 2 · RN-2) y One nombra los módulos por industria (H-116).

Escenarios: precios.feature «lo que aún no se entrega se marca "Próximamente"» y «One nombra los módulos por industria desde
PLANES» (repo privado univia-landing-specs).
[H-116] El selector separa los dos bloques «Próximamente»: el de Next (`ul.pronto`) y el de One (`ul.pronto.industrias`).
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

TARJETAS = """() => [...document.querySelectorAll('#plans .plan')].map((c, i) => {
	const incluidos = c.querySelector('ul:not(.pronto):not(.datos)'), ind = c.querySelector('ul.pronto.industrias');
	const titulo = c.querySelector('.pronto-titulo:not(.industrias-titulo)'), tInd = c.querySelector('.pronto-titulo.industrias-titulo');
	const cierre = c.querySelector('.pronto-cierre');
	const antes = (a, b) => !!a && !!b && !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);
	return {id: window.__univia.PLANES[i].id,
		titulo: titulo ? titulo.innerText.trim() : null,
		pronto: [...c.querySelectorAll('ul.pronto:not(.industrias) li')].map(li => li.innerText.trim()),
		incluidos: [...c.querySelectorAll('ul:not(.pronto) li')].map(li => li.innerText.trim()),
		tituloIndustrias: tInd ? tInd.innerText.trim() : null,
		industrias: [...c.querySelectorAll('ul.pronto.industrias li')].map(li => li.innerText.trim()),
		cierre: cierre ? cierre.innerText.trim() : null,
		ordenOk: antes(tInd, ind) && antes(ind, cierre) && antes(cierre, incluidos) && antes(c.querySelector('ul.datos'), tInd),
		industriasEnIncluidos: [...(incluidos ? incluidos.querySelectorAll('li') : [])].map(li => li.innerText.trim())
			.filter(t => window.__univia.PLANES[i].industrias && window.__univia.PLANES[i].industrias.includes(t))}; })"""
ESPERADO = ["RR. HH.: reclutamiento, asistencia, turnos y evaluaciones", "Nómina"]
INDUSTRIAS = ["Educación: colegios e institutos", "Cursos en línea y academias", "Salud: clínicas y consultorios", "Restaurantes"]
TITULO_ONE = "próximamente, sin costo extra en one"
CIERRE = "¿Tu sector es otro? Lo revisamos en la demo."

FILA = """() => { const tr = [...document.querySelectorAll('#plan-table tr')]; const ultima = tr[tr.length - 1];
	const celdas = [...ultima.querySelectorAll('td')];
	return {n: tr.length, etiqueta: ultima.querySelector('th').innerText.trim(),
		celdas: celdas.map(td => td.innerText.replaceAll('\\n', ' ').trim()),
		raya: celdas.map(td => { const s = td.querySelector('[aria-hidden="true"]'); return s ? s.textContent.trim() : null; }),
		lineasOne: [...celdas[3].querySelectorAll('li')].map(li => li.innerText.trim()),
		anchoPagina: [document.documentElement.scrollWidth, document.documentElement.clientWidth],
		visible: getComputedStyle(ultima).display !== 'none' && ultima.getBoundingClientRect().height > 0,
		altoFila: ultima.getBoundingClientRect().height,
		anchoTabla: document.querySelector('#plan-table').scrollWidth}; }"""
ALINEACION = """() => { const cs = [...document.querySelectorAll('#plans .plan')];
	return {botones: cs.map(c => Math.round(c.querySelector('.btn').getBoundingClientRect().top)),
		cortadas: cs.filter(c => c.scrollHeight > c.clientHeight + 1).length,
		desborda: document.documentElement.scrollWidth > document.documentElement.clientWidth}; }"""


class TestProximamente(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-MOD criterio 2 · inicio y planes, mensual y anual
	def test_next_separa_lo_que_viene(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
				self.pagina.click(boton)
				for t in self.pagina.evaluate(TARJETAS):
					es_next = t["id"] == "next"
					with self.subTest(pagina=camino, modo=modo, plan=t["id"]):
						self.assertEqual(t["pronto"], ESPERADO if es_next else [])
						self.assertEqual((t["titulo"] or "").lower(), "próximamente, sin costo extra en next" if es_next else "")
						self.assertEqual(set(t["incluidos"]) & set(ESPERADO), set())

	# H-116 criterio 2 · One: título, las industrias de PLANES y el cierre, antes de sus módulos; ninguna otra tarjeta
	def test_one_nombra_las_industrias(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
				self.pagina.click(boton)
				for t in self.pagina.evaluate(TARJETAS):
					es_one = t["id"] == "one"
					with self.subTest(pagina=camino, modo=modo, plan=t["id"]):
						self.assertEqual(t["industrias"], INDUSTRIAS if es_one else [])
						self.assertEqual((t["tituloIndustrias"] or "").lower(), TITULO_ONE if es_one else "")
						self.assertEqual(t["cierre"], CIERRE if es_one else None)
						self.assertEqual(t["industriasEnIncluidos"], [], "Las industrias no van en la lista de incluidos")
						if es_one:
							self.assertTrue(t["ordenOk"], "El bloque va después de los datos y antes de «Todo Univia Next»")
							self.assertEqual(t["pronto"], [], "One no lleva el bloque de RR. HH. y nómina")

	# H-116 criterio 2 · las industrias de la tarjeta salen de PLANES (fuente única, ADR 0003)
	def test_industrias_salen_de_planes(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan")
		self.assertEqual(self.pagina.evaluate("window.__univia.PLANES.find(p => p.id === 'one').industrias"), INDUSTRIAS)
		self.assertEqual(self.pagina.evaluate("window.__univia.PLANES.filter(p => p.industrias).map(p => p.id)"), ["one"])

	# H-116 diseño · escritorio: las 4 tarjetas siguen a la misma altura (botones alineados), sin texto cortado ni desborde
	def test_one_no_desalinea_ni_corta(self):
		for ancho in (1440, 1100):
			self.pagina.set_viewport_size({"width": ancho, "height": 900})
			for camino in ("/", "/planes/"):
				self.abrir(camino)
				self.pagina.wait_for_selector("#plans .plan")
				self.assertEqual(self.pagina.locator("#plans .pronto-cierre").count(), 1, "One no muestra el cierre del bloque")
				for boton in ("#bill-m", "#bill-y"):
					self.pagina.click(boton)
					d = self.pagina.evaluate(ALINEACION)
					with self.subTest(ancho=ancho, pagina=camino, boton=boton):
						self.assertLessEqual(max(d["botones"]) - min(d["botones"]), 1, f"Botones desalineados: {d['botones']}")
						self.assertEqual(d["cortadas"], 0)
						self.assertFalse(d["desborda"])


class TestProximamenteMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	# H-116 criterio 2 · 375 px en /planes/: el mismo bloque, sin texto cortado ni desborde horizontal
	def test_planes_en_375(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan")
		for boton in ("#bill-m", "#bill-y"):
			self.pagina.click(boton)
			uno = [t for t in self.pagina.evaluate(TARJETAS) if t["id"] == "one"][0]
			self.assertEqual(uno["industrias"], INDUSTRIAS)
			self.assertEqual(uno["cierre"], CIERRE)
			d = self.pagina.evaluate(ALINEACION)
			self.assertEqual(d["cortadas"], 0)
			self.assertFalse(d["desborda"])

	# H-116 diseño · resumen del inicio en móvil (≤ 760 px): el bloque de One no se ve (título, lista y cierre ocultos)
	def test_inicio_en_375_no_muestra_el_bloque(self):
		self.abrir("/")
		self.pagina.wait_for_selector("#plans .plan")
		self.assertEqual(self.pagina.locator("#plans .pronto-cierre").count(), 1, "One no tiene el cierre del bloque")
		visibles = self.pagina.evaluate("""() => [...document.querySelectorAll('#plans .pronto-titulo, #plans ul.pronto, #plans .pronto-cierre')]
			.filter(e => e.getBoundingClientRect().height > 0).length""")
		self.assertEqual(visibles, 0)


class TestFilaDeLaTabla(PruebaEnNavegador):
	ancho, alto = 1440, 900

	def comprobar(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plan-table tr")
		d = self.pagina.evaluate(FILA)
		self.assertEqual(d["etiqueta"], "Módulos por industria", "La última fila de la tabla no es «Módulos por industria»")
		for celda, raya in zip(d["celdas"][:3], d["raya"][:3]):
			self.assertTrue(celda.startswith("—"), f"Start, Smart y Next llevan «—»: {celda!r}")
			self.assertEqual(raya, "—", "La raya va con aria-hidden y un texto para lector aparte")
		self.assertEqual(d["lineasOne"], INDUSTRIAS)
		self.assertIn("Próximamente, sin costo extra", d["celdas"][3])
		self.assertFalse(d["anchoPagina"][0] > d["anchoPagina"][1], "La página se desborda horizontalmente")
		self.assertTrue(d["visible"], "La fila «Módulos por industria» está oculta")
		return d

	# H-116 criterio 3 · escritorio: la fila sale de PLANES (la lista de One es la de las tarjetas)
	def test_fila_en_1440(self):
		self.comprobar()

	# H-116 criterio 3 + diseño · 375 px: el `.sr-only` de las celdas no ensancha la página
	def test_fila_en_375(self):
		self.pagina.set_viewport_size({"width": 375, "height": 812})
		d = self.comprobar()
		# Ampliación autorizada por Joffre (2026-12-05), hueco del QA: la fila nueva no ensancha la tabla.
		self.assertLessEqual(d["anchoTabla"], 620, "La fila nueva ensancha la tabla a 375 px (diseño H-116: ≤ 620)")

	# Ampliación autorizada por Joffre (2026-12-05) · diseño H-116, revisión después: fila ≤ 270 px a 768
	def test_fila_en_768(self):
		self.pagina.set_viewport_size({"width": 768, "height": 1024})
		d = self.comprobar()
		self.assertLessEqual(d["altoFila"], 270, "La fila «Módulos por industria» mide más de 270 px a 768")


if __name__ == "__main__":
	unittest.main()
