"""Top 10 de la revisión de diseño 2026-12-01 (univia-landing#62 a #65): lo que se ve a tamaño real.

Revisión: specs/diseno/paginas-2026-12-01.md (repo privado univia-landing-specs), hallazgos 4 a 10, 13 y 15.
"""

import unittest

from tests.estaticas import sitio
from tests.navegador.erp_simulado import PruebaConErpSimulado
from tests.navegador.servidor import RAIZ, PruebaEnNavegador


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
	# [H-118 criterio 1] Ampliada (cambio a una prueba aprobada, autorizado en la parada 1 de H-118): antes solo medía a
	# 375 y sin holgura (pasaba por 28 px). Ahora mide a 360 y 375, en mensual, con 40 y 80 px de holgura. Motivo: a 360 px
	# (Android común) el calendario ya empezaba en 7.028 y nadie lo vigilaba.
	# H-MED2 (Joy, 2026-12-22): la fila de desarrollos a medida suma ~250 px; el tope base sube de 7.000 a 7.250.
	def test_calendario_antes_de_7000(self):
		for ancho, alto, holgura in ((360, 800, 40), (375, 812, 80)):
			with self.subTest(ancho=ancho):
				self.pagina = self.contexto.new_page()
				self.pagina.set_viewport_size({"width": ancho, "height": alto})
				p = self.abrir("/")
				p.wait_for_function("document.querySelectorAll('#plans .plan').length === 4")
				p.evaluate("document.fonts.ready.then(() => true)")
				y = p.evaluate("document.getElementById('agenda').getBoundingClientRect().top + scrollY")
				self.assertLess(y, 7250 - holgura, f"A {ancho} px el calendario empieza a {y:.0f} px (tope {7250 - holgura}: 7.000 menos {holgura} de holgura)")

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

	# [H-V5] Cambia (superada H-116 criterio 7, decisión de Joy 2026-12-09): sin `mod-pronto`, etiqueta «One» y la nota aprobada
	def test_tarjeta_por_industria(self):
		p = self.abrir("/plataforma/")
		industrias = p.evaluate("window.__univia ? window.__univia.PLANES.find(x => x.id === 'one').industrias : null")
		self.assertEqual(industrias, ["Educación: colegios e institutos", "Cursos en línea y academias",
			"Salud: clínicas y consultorios", "Restaurantes"])
		tarjetas = p.locator(".mods .mod")
		self.assertEqual(tarjetas.count(), 6)
		ultima = tarjetas.nth(5)
		self.assertEqual(ultima.locator("h3").inner_text(), "Por industria")
		self.assertNotIn("pronto", ultima.get_attribute("class"))
		self.assertIn("Incluidos en One. ¿Tu sector es otro? Lo revisamos en la demo.", ultima.inner_text())
		items = ultima.locator("li").evaluate_all("l => l.map(e => e.textContent.trim())")
		self.assertEqual(items, [f"{i} One" for i in industrias])
		personas = tarjetas.nth(3)
		self.assertEqual(personas.locator("h3").inner_text(), "Personas")
		self.assertNotIn("pronto", personas.get_attribute("class"))
		self.assertEqual(personas.locator("li").evaluate_all("l => l.map(e => e.textContent.trim())"),
			["Reclutamiento Next", "Asistencia y turnos Next", "Evaluaciones de rendimiento Next", "Nómina Next"])

	# [H-V5] Se invierte la parte del gris (superada H-116 criterio 7, decisión de Joy 2026-12-09): la rejilla sigue de 3 × 2 a 1440
	# y la línea de industrias de #empresas se ve con el color de las demás
	def test_rejilla_y_linea_de_empresas(self):
		p = self.abrir("/plataforma/")
		filas = p.evaluate("[...new Set([...document.querySelectorAll('.mods .mod')].map(e => Math.round(e.getBoundingClientRect().top)))].length")
		self.assertEqual(filas, 2, "La rejilla de módulos no es de 3 × 2 a 1440 px")
		lineas = p.locator("#empresas li")
		self.assertEqual(lineas.count(), 4)
		linea = lineas.last
		self.assertEqual(linea.inner_text(), "Módulos por industria: educación, cursos en línea y academias, salud y restaurantes")
		self.assertEqual(p.locator("#empresas li.pronto").count(), 0)
		self.assertEqual(linea.evaluate("e => getComputedStyle(e).color"),
			lineas.first.evaluate("e => getComputedStyle(e).color"), "La línea de industrias va en gris")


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


PAGINAS_CON_CONTACTO = ("/", "/planes/", "/plataforma/", "/nosotros/")  # [H-NOS] suma /nosotros/


class TestContactoEnCelular(PruebaEnNavegador):
	"""H-118 criterio 7 · menos aire en `.contact` en ≤ 480 px y el párrafo de contacto en 2 renglones."""

	ALTO = 800

	def medir(self, camino: str, ancho: int):
		self.pagina = self.contexto.new_page()
		self.pagina.set_viewport_size({"width": ancho, "height": self.ALTO})
		p = self.abrir(camino)
		p.evaluate("document.fonts.ready.then(() => true)")
		return p

	def test_gap_de_24_px_hasta_480(self):
		for camino in PAGINAS_CON_CONTACTO:
			for ancho in (360, 375, 480):
				with self.subTest(pagina=camino, ancho=ancho):
					gap = self.medir(camino, ancho).evaluate(
						"(() => { const s = getComputedStyle(document.querySelector('.contact')); return [s.rowGap, s.columnGap]; })()")
					self.assertEqual(gap, ["24px", "24px"], f"`.contact` tiene gap {gap} a {ancho} px")

	def test_gap_sin_cambio_desde_481(self):
		for camino in PAGINAS_CON_CONTACTO:
			for ancho in (481, 768, 1440):
				with self.subTest(pagina=camino, ancho=ancho):
					gap = self.medir(camino, ancho).evaluate(
						"(() => { const s = getComputedStyle(document.querySelector('.contact')); return [s.rowGap, s.columnGap]; })()")
					self.assertEqual(gap, ["48px", "48px"], f"`.contact` cambió su gap a {ancho} px: {gap}")

	def test_parrafo_de_contacto_en_2_renglones(self):
		for camino in PAGINAS_CON_CONTACTO:
			for ancho in (360, 375):
				with self.subTest(pagina=camino, ancho=ancho):
					renglones = self.medir(camino, ancho).evaluate(
						"""() => { const p = document.querySelector('#contacto .sec-head p'), r = document.createRange();
							r.selectNodeContents(p);
							return new Set([...r.getClientRects()].filter(x => x.width > 0).map(x => Math.round(x.top))).size; }""")
					self.assertEqual(renglones, 2, f"El párrafo de contacto ocupa {renglones} renglones a {ancho} px")


class TestAgendaEnElFormulario(PruebaConErpSimulado):
	"""H-118 criterio 2 (regresión) · el calendario conserva su posición dentro del formulario y sus días miden 44 px o más."""

	def test_margenes_de_la_agenda_y_dias_de_44_px(self):
		for ancho, margen in ((375, 21), (768, 29), (1440, 29)):
			for camino in PAGINAS_CON_CONTACTO:
				with self.subTest(pagina=camino, ancho=ancho):
					self.pagina = self.contexto.new_page()
					self.pagina.set_viewport_size({"width": ancho, "height": 900})
					self.erp()
					self.abrir_con_agenda(camino + "?prueba=1")
					m = self.pagina.evaluate(
						"""() => { const f = document.getElementById('lead').getBoundingClientRect(),
							a = document.getElementById('agenda').getBoundingClientRect(),
							d = [...document.querySelectorAll('#agenda .ag-dia')].map(e => e.getBoundingClientRect());
							return {izq: a.left - f.left, der: f.right - a.right, arriba: a.top - f.top,
								dia_min: Math.min(...d.map(x => Math.min(x.width, x.height)))}; }""")
					for lado in ("izq", "der", "arriba"):
						self.assertAlmostEqual(m[lado], margen, delta=0.5, msg=f"Margen {lado} de la agenda: {m[lado]} px (esperado {margen})")
					self.assertGreaterEqual(m["dia_min"], 44, "Hay días de la agenda de menos de 44 px")


# --- Mejoras visuales · H-VIS-4 (criterios 4.1, 4.3 y 4.6): lo que solo se mide en pantalla ---
# Luminancia del fondo y color de la sigla de cada portada, con su categoría
PORTADAS = """() => [...document.querySelectorAll('.cover, .pcover')].map(c => {
	const cat = [...c.classList].find(x => x.startsWith('cover--'));
	const rgb = s => s.match(/[\\d.]+/g).slice(0, 3).map(Number);
	return {cat: cat ? cat.slice(7) : null, fondo: rgb(getComputedStyle(c).backgroundColor),
		sigla: rgb(getComputedStyle(c.querySelector('b') || c).color)}; })"""


class TestPortadasPorCategoria(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# RN-2 · H-VIS-4 criterio 4.1: grafito solo en Transformación digital y Finanzas; sigla lima solo sobre grafito
	def test_fondo_y_sigla_segun_categoria(self):
		for camino in ("/blog/", "/", "/blog/que-es-el-ats/"):
			portadas = self.abrir(camino).evaluate(PORTADAS)
			self.assertTrue(portadas, camino)
			for n, p in enumerate(portadas):
				with self.subTest(pagina=camino, portada=n, categoria=p["cat"]):
					self.assertIsNotNone(p["cat"], "La portada no declara su categoría")
					oscura = p["cat"] in ("digital", "finanzas")
					self.assertEqual(sum(p["fondo"]) / 3 < 80, oscura, f"Fondo {p['fondo']}")
					self.assertEqual(p["sigla"] == [245, 255, 134], oscura, f"Sigla {p['sigla']}")


class TestPortadaHorizontalEnCelular(PruebaEnNavegador):
	ancho, alto = 375, 812

	# RN-2 · H-VIS-4 criterio 4.3: miniatura de ~96 px junto al título
	def test_miniatura_a_la_izquierda(self):
		p = self.abrir("/blog/")
		medidas = p.evaluate("""() => [...document.querySelectorAll('.card.post')].map(c => {
			const m = c.querySelector('.cover').getBoundingClientRect(), t = c.querySelector('h2, h3').getBoundingClientRect();
			return {ancho: m.width, derecha: m.right, titulo: t.left}; })""")
		self.assertEqual(len(medidas), 6)
		for n, m in enumerate(medidas):
			with self.subTest(tarjeta=n):
				self.assertTrue(80 <= m["ancho"] <= 112, f"La miniatura mide {m['ancho']:.0f} px")
				self.assertGreaterEqual(m["titulo"], m["derecha"], "El título no queda al lado de la miniatura")


class TestVisualDeNosotros(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# RN-2 · H-VIS-4 criterio 4.6: columna derecha en escritorio, oculta en celular (no baja los botones)
	def test_columna_derecha_solo_en_escritorio(self):
		p = self.abrir("/nosotros/")
		visual = p.locator(".page-intro svg[aria-hidden=true][viewBox='0 0 480 400']")
		self.assertEqual(visual.count(), 1, "No está la composición de marca en el intro")
		self.assertTrue(visual.is_visible())
		self.assertGreaterEqual(visual.bounding_box()["x"], p.locator(".page-intro .lead").bounding_box()["x"]
			+ p.locator(".page-intro .lead").bounding_box()["width"])
		p.set_viewport_size({"width": 375, "height": 812})
		self.assertFalse(visual.is_visible(), "En celular la composición no se muestra")


# ---- H-PUL2 (sin issue) · logo en las imágenes para compartir, portada del blog y salidas de la 404 (criterios 1, 3, 4, 6)
# Historia: specs/spec/historias/H-PUL2-imagenes-404-y-forma-de-pago.md. Van en este módulo porque ya figura en `AFECTA`.
# Los JPG se leen con el `canvas` de Chromium (sin Pillow, que la CI no instala). El criterio 4 sobre el WhatsApp
# flotante lo cubre test_flotante_y_asterisco.py. A mano: que el logo se lea en miniatura y la 404 en claro y oscuro.

# Error medio (0-255) entre una zona del JPG y `media/logo-mask.png` puesto en alabastro sobre grafito, como en la pieza
# aprobada: 196,7 × 64 en (64, 64). Sirve a la vez para «está», «en alabastro» y «sin redibujar ni deformar».
COMPARAR_LOGO = """async ([jpg, zonas]) => {
	const cargar = async src => { const i = new Image(); i.src = src; await i.decode(); return i; };
	const [foto, logo] = await Promise.all([cargar(jpg), cargar('/media/logo-mask.png')]);
	const lienzo = () => { const c = document.createElement('canvas'); c.width = foto.naturalWidth; c.height = foto.naturalHeight;
		return c.getContext('2d', {willReadFrequently: true}); };
	const real = lienzo(); real.drawImage(foto, 0, 0);
	const tinta = lienzo(); tinta.imageSmoothingQuality = 'high'; tinta.drawImage(logo, 64, 64, 750 * 64 / 244, 64);
	tinta.globalCompositeOperation = 'source-in'; tinta.fillStyle = '#E9E5DC'; tinta.fillRect(0, 0, 1200, 630);
	const ref = lienzo(); ref.fillStyle = '#262626'; ref.fillRect(0, 0, 1200, 630); ref.drawImage(tinta.canvas, 0, 0);
	return zonas.map(([x, y, w, h]) => {
		const a = real.getImageData(x, y, w, h).data, b = ref.getImageData(x, y, w, h).data;
		let suma = 0;
		for (let i = 0; i < a.length; i += 4) suma += Math.abs(a[i] - b[i]) + Math.abs(a[i+1] - b[i+1]) + Math.abs(a[i+2] - b[i+2]);
		return suma / (w * h * 3);
	});
}"""
# Isotipo (x 64-140) y nombre (x 140-261): con el logo aprobado el error es ruido de JPG
ZONAS = [[64, 64, 76, 64], [140, 64, 121, 64]]
MAXIMO = 8

# Medidas de la publicación destacada
DESTACADA = """() => {
	const f = document.querySelector('article.featured'), t = f.getBoundingClientRect().top;
	const c = f.querySelector('.cover').getBoundingClientRect(), b = f.querySelector('.cover b').getBoundingClientRect();
	return {razon: c.width / c.height, titulo: f.querySelector('h2').getBoundingClientRect().top - t,
		boton: f.querySelector('.btn').getBoundingClientRect().top - t,
		sigla: b.top >= c.top && b.bottom <= c.bottom && b.left >= c.left && b.right <= c.right};
}"""
RAZONES = """sel => [...document.querySelectorAll(sel)].map(e => { const r = e.getBoundingClientRect(); return r.width / r.height; })"""


class ImagenesParaCompartir(PruebaEnNavegador):
	# RN-2 · H-PUL2 criterio 1 (sin issue) · H-VIS 3.4, 3.5, 3.7
	def test_las_13_llevan_el_logo_completo(self):
		imagenes = sorted((RAIZ / "assets" / "img" / "og").glob("*.jpg"))
		self.assertEqual(len(imagenes), 13)
		self.abrir("/404.html")
		for f in imagenes:
			with self.subTest(f.name):
				isotipo, nombre = self.pagina.evaluate(COMPARAR_LOGO, [f"/assets/img/og/{f.name}", ZONAS])
				self.assertLess(nombre, MAXIMO, f"No está el nombre del logo en x 140-261 (error {nombre:.1f})")
				self.assertLess(isotipo, MAXIMO, f"El isotipo no es el del logo completo (error {isotipo:.1f})")


class PortadaDestacada(PruebaEnNavegador):
	def medir(self, ancho):
		self.pagina.set_viewport_size({"width": ancho, "height": 812})
		self.abrir("/blog/").wait_for_load_state("load")
		self.pagina.evaluate("document.fonts.ready.then(() => 0)")
		return self.pagina.evaluate(DESTACADA)

	# RN-2 · H-PUL2 criterio 3 (sin issue): 21:9 hasta 600 px, con la sigla entera
	def test_21_9_en_celular(self):
		for ancho in (375, 600):
			with self.subTest(ancho=ancho):
				m = self.medir(ancho)
				self.assertAlmostEqual(m["razon"], 21 / 9, delta=0.02, msg=f"La portada mide {m['razon']:.3f}:1")
				self.assertTrue(m["sigla"], "La sigla «ERP» se sale de la portada")

	# RN-2 · H-PUL2 criterio 3: en main, a 375, el título está a 246 px y el botón a 466 px del inicio de la destacada
	def test_titulo_y_boton_quedan_mas_arriba(self):
		m = self.medir(375)
		self.assertLess(m["titulo"], 246 - 30, f"El título sigue a {m['titulo']:.0f} px")
		self.assertLess(m["boton"], 466 - 30, f"«Leer artículo» sigue a {m['boton']:.0f} px")

	# RN-2 · H-PUL2 criterio 4 (sin issue): por encima de 600 px no cambia (resguardo: hoy ya pasa)
	def test_16_9_por_encima_de_600(self):
		for ancho in (601, 768, 1440):
			with self.subTest(ancho=ancho):
				self.assertAlmostEqual(self.medir(ancho)["razon"], 16 / 9, delta=0.02)

	# RN-2 · H-PUL2 criterio 4: tarjetas y portadas de los artículos, iguales en todo ancho (resguardo: hoy ya pasa)
	def test_las_demas_portadas_no_cambian(self):
		casos = [("/blog/", ".card.post .cover", {375: 1, 768: 16 / 9, 1440: 16 / 9})]
		casos.append(("/blog/que-es-un-erp/", "li .cover", {375: 16 / 9, 768: 16 / 9, 1440: 16 / 9}))
		for camino, selector, anchos in casos:
			for ancho, razon in anchos.items():
				with self.subTest(pagina=camino, portada=selector, ancho=ancho):
					self.pagina.set_viewport_size({"width": ancho, "height": 812})
					self.abrir(camino).wait_for_load_state("load")
					medidas = self.pagina.evaluate(RAZONES, selector)
					self.assertTrue(medidas, "No hay portadas con ese selector")
					for m in medidas:
						self.assertAlmostEqual(m, razon, delta=0.02)


class SalidasDe404(PruebaEnNavegador):
	# RN-5 · H-PUL2 criterio 6 (sin issue): dos botones y, debajo, «Ir al inicio» como enlace de texto
	def test_dos_botones_y_el_inicio_como_enlace(self):
		for ancho, alto in ((375, 812), (1440, 900)):
			with self.subTest(ancho=ancho):
				self.pagina.set_viewport_size({"width": ancho, "height": alto})
				p = self.abrir("/404.html")
				p.wait_for_load_state("load")
				botones = [t.split("\n")[0].strip() for t in p.locator("main .btn").all_inner_texts()]
				self.assertEqual(botones, ["Agenda tu demo", "WhatsApp"], "Los botones no son solo la demo y WhatsApp")
				inicio = p.locator("main a", has_text="Ir al inicio")
				self.assertEqual(inicio.count(), 1)
				self.assertEqual(inicio.get_attribute("href"), "/")
				caja = inicio.bounding_box()
				for b in p.locator("main .btn").all():
					c = b.bounding_box()
					self.assertGreaterEqual(caja["y"], c["y"] + c["height"], "«Ir al inicio» no va debajo de los botones")
				self.assertGreaterEqual(caja["height"], 44, "Área de toque menor de 44 px de alto")
				self.assertGreaterEqual(caja["width"], 44)
				for _ in range(10):
					p.keyboard.press("Tab")
					if inicio.evaluate("e => e === document.activeElement"):
						break
				foco = inicio.evaluate("e => [e.matches(':focus-visible'), getComputedStyle(e).outlineStyle, getComputedStyle(e).boxShadow]")
				self.assertTrue(foco[0] and (foco[1] != "none" or foco[2] != "none"), f"Sin foco visible: {foco}")


if __name__ == "__main__":
	unittest.main()
