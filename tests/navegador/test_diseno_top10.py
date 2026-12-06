"""Top 10 de la revisión de diseño 2026-12-01 (univia-landing#62 a #65): lo que se ve a tamaño real.

Revisión: specs/diseno/paginas-2026-12-01.md (repo privado univia-landing-specs), hallazgos 4 a 10, 13 y 15.
"""

import unittest

from tests.estaticas import sitio
from tests.navegador.servidor import PruebaEnNavegador


def articulos() -> list[str]:
	return [sitio.ruta(p) for p in sitio.paginas() if sitio.ruta(p).startswith("/blog/") and sitio.ruta(p) != "/blog/"]


def luminancia(color: str) -> float:
	"""Luminancia relativa aproximada de `rgb(r, g, b)` / `rgba(...)` (0 negro, 1 blanco)."""
	r, g, b = (int(float(x)) for x in color[color.index("(") + 1 : color.index(")")].split(",")[:3])
	return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255


class TestInicioMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	# #62 · hallazgo 5 · la demo va antes que la oferta de precio
	def test_demo_antes_que_la_oferta(self):
		p = self.abrir("/")
		demo = p.locator(".hero .ctas .btn-primary").bounding_box()
		oferta = p.locator(".hero .oferta").bounding_box()
		self.assertLess(demo["y"], oferta["y"], "«Agenda tu demo» queda debajo de la oferta")
		self.assertLess(demo["y"] + demo["height"], self.alto, "«Agenda tu demo» no se ve sin bajar")

	# #62 · hallazgo 5 · la oferta es una línea discreta, sin botón lima
	def test_oferta_discreta(self):
		p = self.abrir("/")
		alto = p.locator(".hero .oferta").bounding_box()["height"]
		self.assertLess(alto, 90, f"La oferta mide {alto:.0f} px de alto")
		fondo = p.locator(".hero .oferta").evaluate("e => getComputedStyle(e).backgroundColor")
		self.assertIn(fondo, ("rgba(0, 0, 0, 0)", "transparent"), "La oferta sigue siendo una tarjeta oscura")

	# #62 · hallazgo 4 · el calendario empieza antes de 7.000 px
	def test_calendario_antes_de_7000(self):
		p = self.abrir("/")
		p.wait_for_function("document.querySelectorAll('#plans .plan').length === 4")
		y = p.evaluate("document.getElementById('agenda').getBoundingClientRect().top + scrollY")
		self.assertLess(y, 7000, f"El calendario empieza a {y:.0f} px")

	# #62 · hallazgo 4 · 6 o 7 preguntas visibles y «Ver todas» muestra el resto
	def test_preguntas_resumidas(self):
		p = self.abrir("/")
		visibles = lambda: p.evaluate("[...document.querySelectorAll('.faq-list details')].filter(d => d.offsetParent).length")
		self.assertLessEqual(visibles(), 7)
		self.assertGreaterEqual(visibles(), 5)
		p.get_by_role("button", name="Ver todas las preguntas").click()
		total = p.locator(".faq-list details").count()
		self.assertEqual(visibles(), total)


class TestInicioEscritorio(PruebaEnNavegador):
	# #62 · en escritorio las preguntas y las tarjetas se ven completas
	def test_preguntas_completas(self):
		p = self.abrir("/")
		total = p.locator(".faq-list details").count()
		self.assertEqual(p.evaluate("[...document.querySelectorAll('.faq-list details')].filter(d => d.offsetParent).length"), total)
		self.assertFalse(p.get_by_role("button", name="Ver todas las preguntas").is_visible())


class TestPlataforma(PruebaEnNavegador):
	# #63 · el video está en el hero, a la vista
	def test_video_en_el_hero(self):
		p = self.abrir("/plataforma/")
		caja = p.locator(".page-intro .vid").first.bounding_box()
		self.assertIsNotNone(caja, "El hero de plataforma no tiene el video")
		self.assertLess(caja["y"], self.alto, "El video empieza bajo el pliegue")
		self.assertGreater(caja["x"], self.ancho / 2 - 100, "El video no está a la derecha")

	# #63 · demo y planes justo después de los módulos
	def test_llamado_tras_modulos(self):
		p = self.abrir("/plataforma/")
		enlaces = p.evaluate(
			"""() => {
				const m = document.getElementById('modulos');
				let s = m.nextElementSibling;
				return s ? [...s.querySelectorAll('a')].map(a => a.getAttribute('href')) : [];
			}"""
		)
		self.assertIn("#agenda", enlaces)
		self.assertIn("../planes/", enlaces)

	# #63 · bloques para el contador y para grupos, que llevan a la demo
	def test_bloques_contador_y_grupos(self):
		p = self.abrir("/plataforma/")
		for id_ in ("contador", "empresas"):
			with self.subTest(bloque=id_):
				b = p.locator(f"#{id_}")
				self.assertEqual(b.count(), 1)
				self.assertGreaterEqual(b.locator('a[href="#agenda"]').count(), 1)
		texto = p.locator("#empresas").inner_text().lower()
		# [H-116] «salud» y «educación» salen de lo prohibido: #empresas nombra los módulos por industria de One (H-116 criterio 7)
		for prohibido in ("consolida", "agricultura", "ilimitad", "varias empresas", "servidor dedicado"):
			self.assertNotIn(prohibido, texto, "RN-2: el bloque de grupos promete lo que no se vende")


class TestPlataformaPorIndustria(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-116 criterio 7 · la tarjeta «Por industria» (la sexta) lleva las industrias de PLANES con «Próximamente · One»
	def test_tarjeta_por_industria(self):
		p = self.abrir("/plataforma/")
		industrias = p.evaluate("window.__univia ? window.__univia.PLANES.find(x => x.id === 'one').industrias : null")
		self.assertEqual(industrias, ["Educación: colegios e institutos", "Cursos en línea y academias",
			"Salud: clínicas y consultorios", "Restaurantes"])
		tarjetas = p.locator(".mods .mod")
		self.assertEqual(tarjetas.count(), 6)
		ultima = tarjetas.nth(5)
		self.assertEqual(ultima.locator("h3").inner_text(), "Por industria")
		self.assertIn("mod-pronto", ultima.get_attribute("class"))
		items = ultima.locator("li").evaluate_all("l => l.map(e => e.textContent.trim())")
		self.assertEqual(items, [f"{i} Próximamente · One" for i in industrias])

	# H-116 criterio 7 · diseño: la rejilla de 6 queda completa (3 × 2 a 1440) y la línea de #empresas se ve en gris
	def test_rejilla_y_linea_de_empresas(self):
		p = self.abrir("/plataforma/")
		filas = p.evaluate("[...new Set([...document.querySelectorAll('.mods .mod')].map(e => Math.round(e.getBoundingClientRect().top)))].length")
		self.assertEqual(filas, 2, "La rejilla de módulos no es de 3 × 2 a 1440 px")
		linea = p.locator("#empresas li.pronto")
		self.assertEqual(linea.count(), 1)
		self.assertTrue(linea.inner_text().startswith("Próximamente"))
		self.assertNotEqual(linea.evaluate("e => getComputedStyle(e).color"),
			p.locator("#empresas li").first.evaluate("e => getComputedStyle(e).color"), "La línea de industrias no va en gris")


class TestArticulosMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	# #64 · hallazgo 6 · una invitación a la demo antes de la mitad del artículo
	def test_demo_a_mitad_del_texto(self):
		for camino in articulos():
			with self.subTest(pagina=camino):
				p = self.abrir(camino)
				datos = p.evaluate(
					"""() => {
						const prose = document.getElementById('prose');
						const a = prose.querySelector('.demo-linea a[href$="#agenda"]');
						return a ? {y: a.getBoundingClientRect().top + scrollY, alto: document.documentElement.scrollHeight} : null;
					}"""
				)
				self.assertIsNotNone(datos, "Falta la línea de demo en el cuerpo")
				self.assertLess(datos["y"] / datos["alto"], 0.5, f"La línea aparece al {datos['y'] / datos['alto']:.0%}")

	# #64 · hallazgo 13 · las tablas caben en 375 px
	def test_tablas_caben(self):
		for camino in articulos():
			with self.subTest(pagina=camino):
				p = self.abrir(camino)
				desbordes = p.evaluate("[...document.querySelectorAll('.prose .tbl')].filter(t => t.scrollWidth > t.clientWidth + 1).length")
				self.assertEqual(desbordes, 0)

	# #64 · hallazgo 15 · el marcador de las preguntas queda dentro de la caja
	def test_marcador_dentro(self):
		p = self.abrir("/blog/que-es-un-erp/")
		self.assertEqual(p.locator(".faq summary").first.evaluate("e => getComputedStyle(e).listStylePosition"), "inside")


class TestFocoEnFondosOscuros(PruebaEnNavegador):
	# #65 · hallazgo 9 · el foco se ve sobre los bloques oscuros
	def test_foco_claro(self):
		casos = [("/blog/que-es-un-erp/", ".inline-cta a"), ("/blog/que-es-un-erp/", ".cta-band a"), ("/blog/", ".cta-band a")]
		for camino, selector in casos:
			with self.subTest(pagina=camino, elemento=selector):
				p = self.abrir(camino)
				el = p.locator(selector).first
				el.focus()
				p.keyboard.press("Shift+Tab")
				p.keyboard.press("Tab")
				color = el.evaluate("e => getComputedStyle(e).outlineColor")
				self.assertGreater(luminancia(color), 0.6, f"El foco es {color} sobre fondo oscuro")


class TestToqueMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	# #65 · hallazgo 10 · nada que se toque mide menos de 44 px
	def test_44_px(self):
		# H-66: sin lead.js la agenda muestra el aviso en vez del calendario; aquí lead.js se simula para medir los días
		self.contexto.route("**/lead.js*", lambda r: r.fulfill(body="window.UniviaLeads={};", content_type="text/javascript"))
		casos = [
			("/", ".mini"),
			("/", ".ag-dia:not(:disabled)"),
			("/blog/", ".chips button"),
			("/blog/que-es-un-erp/", ".share a, .share button"),
		]
		for camino, selector in casos:
			with self.subTest(pagina=camino, elementos=selector):
				p = self.abrir(camino)
				if "ag-dia" in selector:
					p.wait_for_selector(selector)
				medidas = p.evaluate(
					f"""() => [...document.querySelectorAll('{selector}')].filter(e => e.offsetParent)
						.map(e => {{const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)];}})"""
				)
				self.assertTrue(medidas, "No se encontraron elementos")
				chicos = [m for m in medidas if min(m) < 44]
				self.assertEqual(chicos, [], f"Miden menos de 44 px: {chicos}")


if __name__ == "__main__":
	unittest.main()
