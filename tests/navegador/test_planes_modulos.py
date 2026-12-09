"""Planes: RR. HH. y Nómina (Next) y los módulos por industria (One) se muestran como incluidos (H-V5 · RN-1 · RN-2).

Historia: specs/spec/historias/H-V5-modulos-incluidos.md (repo privado univia-landing-specs), criterios 2, 3, 4 y 11.
Escenarios: precios.feature «RR. HH. y nómina se muestran como incluidos en Next» y «One nombra los módulos por industria
desde PLANES» (repo privado univia-landing-specs).
# [H-V5] Cambia todo el archivo (superadas H-MOD criterio 2 y H-116 criterios 2 y 3, decisión de Joy 2026-12-09): ya no hay bloque
«Próximamente» en Next ni en One; las pruebas buscan por texto y posición, no por clase, para no atar el CSS.
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

SUBTITULO = "Módulos por industria incluidos"
CIERRE = "¿Tu sector es otro? Lo revisamos en la demo."
ESPERADO = ["RR. HH.: reclutamiento, asistencia, turnos y evaluaciones", "Nómina"]
INDUSTRIAS = ["Educación: colegios e institutos", "Cursos en línea y academias", "Salud: clínicas y consultorios", "Restaurantes"]
ULTIMO_MODULO_DE_ONE = "Webhooks y datos en tiempo real"

# Por tarjeta: lo que se ve, sin depender de nombres de clase (el CSS de `pronto` se retira en H-V5, criterio 10)
TARJETAS = """([subtitulo, cierre, industrias, ultimoOne]) => [...document.querySelectorAll('#plans .plan')].map((c, i) => {
	const P = window.__univia.PLANES[i];
	const t = e => e.textContent.trim();
	const hojas = txt => [...c.querySelectorAll('*')].filter(e => e.children.length === 0 && t(e) === txt);
	const lis = [...c.querySelectorAll('li')].filter(li => !li.closest('ul.datos'));
	const estilo = li => { const a = getComputedStyle(li, '::before'), s = getComputedStyle(li);
		return {color: s.color, opacidad: s.opacity, fondo: a.backgroundColor, borde: a.borderTopWidth + ' ' + a.borderTopStyle}; };
	const sub = hojas(subtitulo)[0] || null, cie = hojas(cierre)[0] || null;
	const liInd = lis.filter(li => industrias.includes(t(li)));
	const liUlt = lis.find(li => t(li) === ultimoOne) || null;
	const normal = lis.find(li => !li.classList.contains('inherit') && !industrias.includes(t(li)));
	const despues = (a, b) => !!a && !!b && !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);
	return {id: P.id,
		incluidos: lis.map(t),
		proximamente: /pr[oó]ximamente|sin costo extra/i.test(c.textContent),
		subtitulo: sub ? t(sub) : null,
		estiloSubtitulo: sub ? getComputedStyle(sub).color : null,
		industrias: liInd.map(t),
		cierre: cie ? t(cie) : null,
		orden: despues(liUlt, sub) && despues(sub, liInd[0]) && despues(liInd[liInd.length - 1], cie),
		estiloNormal: normal ? estilo(normal) : null,
		estiloRrhh: lis.filter(li => ['Nómina'].includes(t(li)) || t(li).startsWith('RR. HH.')).map(estilo),
		estiloIndustrias: liInd.map(estilo),
		colorTexto: getComputedStyle(c).color}; })"""
ARGS = [SUBTITULO, CIERRE, INDUSTRIAS, ULTIMO_MODULO_DE_ONE]

FILA = """() => { const tr = [...document.querySelectorAll('#plan-table tr')]; const ultima = tr[tr.length - 1];
	const celdas = [...ultima.querySelectorAll('td')];
	return {n: tr.length, etiqueta: ultima.querySelector('th').innerText.trim(),
		celdas: celdas.map(td => td.innerText.replaceAll('\\n', ' ').trim()),
		raya: celdas.map(td => { const s = td.querySelector('[aria-hidden="true"]'); return s ? s.textContent.trim() : null; }),
		srOnly: celdas.map(td => [...td.querySelectorAll('.sr-only')].map(s => s.textContent.trim())),
		lineasOne: [...celdas[3].querySelectorAll('li')].map(li => li.innerText.trim()),
		anchoPagina: [document.documentElement.scrollWidth, document.documentElement.clientWidth],
		visible: getComputedStyle(ultima).display !== 'none' && ultima.getBoundingClientRect().height > 0,
		altoFila: ultima.getBoundingClientRect().height,
		anchoTabla: document.querySelector('#plan-table').scrollWidth}; }"""
ALINEACION = """() => { const cs = [...document.querySelectorAll('#plans .plan')];
	return {botones: cs.map(c => Math.round(c.querySelector('.btn').getBoundingClientRect().top)),
		cortadas: cs.filter(c => c.scrollHeight > c.clientHeight + 1).length,
		desborda: document.documentElement.scrollWidth > document.documentElement.clientWidth}; }"""


def recorrer(prueba, caminos, anchos):
	"""Abre cada página a cada ancho, en mensual y en anual, y entrega las tarjetas leídas."""
	for ancho in anchos:
		prueba.pagina.set_viewport_size({"width": ancho, "height": 900})
		for camino in caminos:
			prueba.abrir(camino)
			prueba.pagina.wait_for_selector("#plans .plan")
			for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
				prueba.pagina.click(boton)
				yield f"{camino} {ancho}px {modo}", prueba.pagina.evaluate(TARJETAS, ARGS)


class TestIncluidos(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-V5 criterio 2 · RR. HH. y Nómina al final de los incluidos de Next, con la misma viñeta y color; ninguna tarjeta dice «Próximamente»
	def test_next_incluye_rrhh_y_nomina(self):
		for donde, tarjetas in recorrer(self, ("/", "/planes/"), (1440, 375)):
			for t in tarjetas:
				with self.subTest(donde=donde, plan=t["id"]):
					self.assertFalse(t["proximamente"], "La tarjeta todavía dice «Próximamente» o «sin costo extra»")
					if t["id"] == "next":
						self.assertEqual(t["incluidos"][-2:], ESPERADO, "RR. HH. y Nómina no van al final de los incluidos")
						self.assertEqual(len(t["estiloRrhh"]), 2)
						for e in t["estiloRrhh"]:
							self.assertEqual(e, t["estiloNormal"], "RR. HH. y Nómina no se ven como los demás módulos")
					else:
						self.assertFalse(set(ESPERADO) & set(t["incluidos"]), "Solo Next incluye RR. HH. y Nómina en su lista")

	# H-V5 criterio 2 y 1 · las dos filas salen de PLANES (ADR 0003) y ningún plan declara `pronto`
	def test_planes_sin_pronto(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan")
		self.assertEqual(self.pagina.evaluate("window.__univia.PLANES.filter(p => 'pronto' in p).map(p => p.id)"), [])
		self.assertEqual(self.pagina.evaluate("window.__univia.PLANES.find(p => p.id === 'next').modulos.slice(-2)"), ESPERADO)

	# H-V5 criterio 3 · One: después de sus 3 módulos, subtítulo, 4 industrias con viñeta y color normales, y el cierre; ninguna otra tarjeta
	def test_one_muestra_las_industrias_como_incluidas(self):
		for donde, tarjetas in recorrer(self, ("/", "/planes/"), (1440, 1100)):
			for t in tarjetas:
				es_one = t["id"] == "one"
				with self.subTest(donde=donde, plan=t["id"]):
					self.assertEqual(t["industrias"], INDUSTRIAS if es_one else [])
					self.assertEqual(t["subtitulo"], SUBTITULO if es_one else None)
					self.assertEqual(t["cierre"], CIERRE if es_one else None)
					if es_one:
						self.assertTrue(t["orden"], "El bloque va después de «Webhooks…» y el cierre al final")
						for e in t["estiloIndustrias"]:
							self.assertEqual(e, t["estiloNormal"], "Las industrias no se ven como los demás módulos (viñeta llena, color normal)")
						self.assertEqual(t["estiloSubtitulo"], t["estiloNormal"]["color"], "El subtítulo va en gris, como lo que está en camino")

	# H-V5 criterio 3 · las industrias salen de PLANES, solo en One
	def test_industrias_salen_de_planes(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan")
		self.assertEqual(self.pagina.evaluate("window.__univia.PLANES.find(p => p.id === 'one').industrias"), INDUSTRIAS)
		self.assertEqual(self.pagina.evaluate("window.__univia.PLANES.filter(p => p.industrias).map(p => p.id)"), ["one"])

	# H-V5 criterio 11 · escritorio: las 4 tarjetas siguen a la misma altura (botones alineados), sin texto cortado ni desborde
	def test_one_no_desalinea_ni_corta(self):
		for ancho in (1440, 1100):
			self.pagina.set_viewport_size({"width": ancho, "height": 900})
			for camino in ("/", "/planes/"):
				self.abrir(camino)
				self.pagina.wait_for_selector("#plans .plan")
				for boton in ("#bill-m", "#bill-y"):
					self.pagina.click(boton)
					d = self.pagina.evaluate(ALINEACION)
					with self.subTest(ancho=ancho, pagina=camino, boton=boton):
						self.assertLessEqual(max(d["botones"]) - min(d["botones"]), 1, f"Botones desalineados: {d['botones']}")
						self.assertEqual(d["cortadas"], 0)
						self.assertFalse(d["desborda"])


class TestIncluidosMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	# H-V5 criterios 2, 3 y 11 · 375 px en /planes/: el mismo bloque, sin texto cortado ni desborde horizontal
	def test_planes_en_375(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan")
		for boton in ("#bill-m", "#bill-y"):
			self.pagina.click(boton)
			tarjetas = {t["id"]: t for t in self.pagina.evaluate(TARJETAS, ARGS)}
			self.assertEqual(tarjetas["one"]["industrias"], INDUSTRIAS)
			self.assertEqual(tarjetas["one"]["subtitulo"], SUBTITULO)
			self.assertEqual(tarjetas["one"]["cierre"], CIERRE)
			self.assertTrue(tarjetas["one"]["orden"])
			self.assertEqual(tarjetas["next"]["incluidos"][-2:], ESPERADO)
			d = self.pagina.evaluate(ALINEACION)
			self.assertEqual(d["cortadas"], 0)
			self.assertFalse(d["desborda"])

	# H-V5 criterio 3 · resumen del inicio en móvil (≤ 760 px): el bloque de One (subtítulo, lista y cierre) no se ve
	def test_inicio_en_375_no_muestra_el_bloque(self):
		self.abrir("/")
		self.pagina.wait_for_selector("#plans .plan")
		visibles = self.pagina.evaluate("""([sub, cie, ind]) => [...document.querySelectorAll('#plans *')]
			.filter(e => e.children.length === 0 && [sub, cie, ...ind].includes(e.textContent.trim()))
			.filter(e => e.getBoundingClientRect().height > 0).map(e => e.textContent.trim())""", [SUBTITULO, CIERRE, INDUSTRIAS])
		self.assertEqual(visibles, [])
		existe = self.pagina.evaluate("([cie]) => [...document.querySelectorAll('#plans *')].filter(e => e.children.length === 0 && e.textContent.trim() === cie).length", [CIERRE])
		self.assertEqual(existe, 1, "One ya no tiene el cierre del bloque (se oculta, no se quita)")


class TestFilaDeLaTabla(PruebaEnNavegador):
	ancho, alto = 1440, 900

	def comprobar(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plan-table tr")
		d = self.pagina.evaluate(FILA)
		self.assertEqual(d["etiqueta"], "Módulos por industria", "La última fila de la tabla no es «Módulos por industria»")
		for celda, raya, sr in zip(d["celdas"][:3], d["raya"][:3], d["srOnly"][:3]):
			self.assertTrue(celda.startswith("—"), f"Start, Smart y Next llevan «—»: {celda!r}")
			self.assertEqual(raya, "—", "La raya va con aria-hidden y un texto para lector aparte")
			self.assertEqual(sr, ["No incluye"])
		self.assertEqual(d["lineasOne"], INDUSTRIAS)
		self.assertNotIn("róximamente", d["celdas"][3])
		self.assertNotIn("sin costo extra", d["celdas"][3])
		self.assertTrue(d["celdas"][3].startswith("Incluidos"), f"La celda de One empieza por «Incluidos»: {d['celdas'][3]!r}")
		self.assertFalse(d["anchoPagina"][0] > d["anchoPagina"][1], "La página se desborda horizontalmente")
		self.assertTrue(d["visible"], "La fila «Módulos por industria» está oculta")
		return d

	# H-V5 criterio 4 · escritorio: la fila sale de PLANES, sin «Próximamente» ni pastilla
	def test_fila_en_1440(self):
		self.comprobar()

	# H-V5 criterio 4 · 375 px: el `.sr-only` de las celdas no ensancha la página ni la tabla (límite de H-116: 620)
	def test_fila_en_375(self):
		self.pagina.set_viewport_size({"width": 375, "height": 812})
		d = self.comprobar()
		self.assertLessEqual(d["anchoTabla"], 620, "La fila ensancha la tabla a 375 px (diseño H-116: ≤ 620)")

	# H-V5 criterio 4 · fila ≤ 270 px a 768 (límite de H-116)
	def test_fila_en_768(self):
		self.pagina.set_viewport_size({"width": 768, "height": 1024})
		d = self.comprobar()
		self.assertLessEqual(d["altoFila"], 270, "La fila «Módulos por industria» mide más de 270 px a 768")


if __name__ == "__main__":
	unittest.main()
