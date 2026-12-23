"""La portada de cada artículo en el navegador (H-167, univia-landing#167 · CU-4).

Historia: specs/spec/historias/H-167-imagen-en-cada-articulo.md (repo privado univia-landing-specs), criterios 4 a 9, con
el ancho de la columna de texto (specs/diseno/h167-portada-en-articulo-2026-12-23.md). La red externa va bloqueada
(ADR 0007). Lo estático (etiqueta, archivos, `alt`, fechas) está en tests/estaticas/test_h167_portada_en_articulos.py.
Recorre los 7 artículos (`/blog/que-es-un-erp/` y los demás).
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

# h2 ante el que queda «¿Lo ves en tu empresa?», medido antes de H-167 (igual a 375 × 812 y 1440 × 900)
H2_DE_LA_LINEA = {
	"cierre-contable-mensual": "lista",
	"como-elegir-un-erp": "costos",
	"control-de-inventario": "reorden",
	"excel-o-erp": "comparacion",
	"notas-de-credito-y-retenciones": "retencion",
	"que-es-el-ats": "cuando",
	"que-es-un-erp": "modulos-por-etapa",
}
VENTANAS = {320: 700, 375: 812, 1440: 900}
FOTOS = "**/assets/img/articulos/*"
# Suma de los saltos de diseño desde el primer pintado
CLS = """window.__cls = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput)
	window.__cls += e.value; }).observe({type: 'layout-shift', buffered: true});"""
MEDIDAS = """() => {
	const caja = s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect();
		return {x: r.x, y: r.y, w: r.width, h: r.height, b: r.bottom, d: r.right, visible: e.getClientRects().length > 0}; };
	return {img: caja('img.art-portada'), prose: caja('#prose'), cabecera: caja('.art-head'), toc: caja('.toc'),
		movil: caja('#prose > .toc-mobile'), parrafo: caja('#prose > p'), scrollY: scrollY,
		ancho: document.documentElement.clientWidth, contenido: document.documentElement.scrollWidth}; }"""
ESTILO = """e => { const s = getComputedStyle(e), t = document.createElement('i'); t.style.color = 'var(--line)';
	document.body.appendChild(t); const linea = getComputedStyle(t).color; t.remove();
	return {bordes: ['Top', 'Right', 'Bottom', 'Left'].map(l => [s['border' + l + 'Width'], s['border' + l + 'Style'],
		s['border' + l + 'Color']].join(' ')), radio: s.borderTopLeftRadius, linea, src: e.currentSrc}; }"""


class _Base(PruebaEnNavegador):
	def cargar(self, slug: str, ancho: int):
		"""Abre el artículo, exige la portada y espera a que se descargue."""
		self.pagina.set_viewport_size({"width": ancho, "height": VENTANAS[ancho]})
		self.abrir(f"/blog/{slug}/")
		self.pagina.wait_for_load_state("load")
		self.assertEqual(self.pagina.locator("img.art-portada").count(), 1, f"{slug}: no hay portada (img.art-portada)")

	def medir(self, slug: str, ancho: int) -> dict:
		self.cargar(slug, ancho)
		natural = self.pagina.eval_on_selector("img.art-portada", "e => [e.complete, e.naturalWidth, e.naturalHeight]")
		self.assertEqual(natural, [True, 1680, 720], f"{slug}: la portada no se descargó")
		return self.pagina.evaluate(MEDIDAS)

	def revisar_caja(self, m: dict):
		"""Del ancho del texto y en 21:9: el borde de 1 px va por fuera de la proporción."""
		img, prose = m["img"], m["prose"]
		self.assertAlmostEqual(img["w"], prose["w"], delta=1)
		self.assertAlmostEqual(img["x"], prose["x"], delta=1)
		self.assertAlmostEqual(img["h"], (img["w"] - 2) * 3 / 7 + 2, delta=1)


class TestMedidas(_Base):
	# H-167 · criterio 4
	def test_criterio_4_a_375(self):
		for slug in H2_DE_LA_LINEA:
			with self.subTest(articulo=slug):
				m = self.medir(slug, 375)
				self.revisar_caja(m)
				self.assertAlmostEqual(m["img"]["w"], 343, delta=1)
				self.assertAlmostEqual(m["img"]["h"], 148, delta=1)
				self.assertAlmostEqual(m["img"]["y"] - m["cabecera"]["b"], 0, delta=1)
				self.assertTrue(m["movil"]["visible"])
				self.assertAlmostEqual(m["movil"]["y"] - m["img"]["b"], 24, delta=1)

	# H-167 · criterio 5
	def test_criterio_5_a_1440(self):
		for slug in H2_DE_LA_LINEA:
			with self.subTest(articulo=slug):
				m = self.medir(slug, 1440)
				self.revisar_caja(m)
				self.assertTrue(690 <= m["img"]["w"] <= 750, f"Ancho {m['img']['w']}: no es el de la columna de texto")
				self.assertEqual(m["scrollY"], 0)
				self.assertAlmostEqual(m["toc"]["y"], m["img"]["y"], delta=1)
				self.assertAlmostEqual(m["parrafo"]["y"] - m["img"]["b"], 32, delta=1)


class TestSinSaltos(_Base):
	# H-167 · criterio 6: se retiene la imagen para medir el hueco antes de que llegue
	def test_criterio_6_alto_reservado_y_cls(self):
		self.pagina.add_init_script(CLS)
		retenidas = []
		self.pagina.route(FOTOS, lambda ruta: retenidas.append(ruta))
		for ancho in (375, 1440):
			for slug in H2_DE_LA_LINEA:
				with self.subTest(articulo=slug, ancho=ancho):
					retenidas.clear()
					self.pagina.set_viewport_size({"width": ancho, "height": VENTANAS[ancho]})
					self.abrir(f"/blog/{slug}/")
					self.assertEqual(self.pagina.locator("img.art-portada").count(), 1, f"{slug}: no hay portada")
					for _ in range(100):
						if retenidas:
							break
						self.pagina.wait_for_timeout(20)
					self.assertEqual(len(retenidas), 1, "La portada no se pidió")
					self.pagina.evaluate("document.fonts.ready.then(() => null)")
					self.assertEqual(self.pagina.eval_on_selector("img.art-portada", "e => e.naturalWidth"), 0)
					antes = self.pagina.evaluate(MEDIDAS)
					self.revisar_caja(antes)
					retenidas[0].continue_()
					self.pagina.wait_for_function("document.querySelector('img.art-portada').naturalWidth === 1680")
					self.pagina.wait_for_timeout(200)
					self.assertAlmostEqual(self.pagina.evaluate(MEDIDAS)["img"]["h"], antes["img"]["h"], delta=1)
					self.assertLessEqual(self.pagina.evaluate("window.__cls"), 0.02)

	# H-167 · criterio 7
	def test_criterio_7_sin_desplazamiento_horizontal(self):
		for ancho in VENTANAS:
			for slug in H2_DE_LA_LINEA:
				with self.subTest(articulo=slug, ancho=ancho):
					m = self.medir(slug, ancho)
					self.assertLessEqual(m["contenido"], m["ancho"])
					self.assertLessEqual(m["img"]["d"], m["ancho"])


class TestAspecto(_Base):
	# H-167 · criterio 8
	def test_criterio_8_borde_y_esquinas_en_claro_y_oscuro(self):
		vistas = {}
		for modo in ("light", "dark"):
			self.pagina.emulate_media(color_scheme=modo)
			for slug in H2_DE_LA_LINEA:
				with self.subTest(articulo=slug, modo=modo):
					self.cargar(slug, 1440)
					e = self.pagina.eval_on_selector("img.art-portada", ESTILO)
					self.assertEqual(e["bordes"], [f"1px solid {e['linea']}"] * 4)
					self.assertEqual(e["radio"], "14px")
					if modo == "dark":
						self.assertEqual(e["linea"], "rgb(58, 58, 55)")  # #3a3a37
						self.assertEqual(e["src"], vistas.get(slug), "La imagen cambia en modo oscuro")
					else:
						vistas[slug] = e["src"]


class TestLineaDeDemo(_Base):
	# H-167 · criterio 9
	def test_criterio_9_la_linea_de_demo_queda_ante_el_mismo_h2(self):
		for ancho in (375, 1440):
			for slug, h2 in H2_DE_LA_LINEA.items():
				with self.subTest(articulo=slug, ancho=ancho):
					self.cargar(slug, ancho)
					linea = self.pagina.evaluate("""() => { const l = document.querySelector('#prose .demo-linea');
						return l && {h2: l.nextElementSibling.id,
							parte: (l.getBoundingClientRect().top + scrollY) / document.documentElement.scrollHeight}; }""")
					self.assertIsNotNone(linea, "Falta la línea de demo")
					self.assertEqual(linea["h2"], h2)
					self.assertLess(linea["parte"], 0.5)


if __name__ == "__main__":
	unittest.main()
