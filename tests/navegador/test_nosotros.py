"""Página «Nosotros» (`/nosotros/`) en el navegador (H-NOS · RN-4, RN-5 · CU-1, CU-2, CU-3).

Historia: specs/spec/historias/H-NOS-pagina-nosotros.md (repo privado univia-landing-specs). Escenario propuesto para
`contenido.feature`: «la página Nosotros dice quiénes somos y lleva a la demo». El ERP (`lead.js`, `agenda.horarios`) se
simula con `route` (ADR 0007): ninguna prueba crea un lead real ni toca el ERP de QA o de producción.

Cada prueba abre la página con `abrir_nosotros`, que exige respuesta 200: mientras la página no exista, la prueba falla
con un mensaje claro y no con un tiempo agotado.
"""

import re
import unittest
from urllib.parse import parse_qs, urlsplit

from tests.estaticas import sitio
from tests.navegador.test_pix import simular_dominio
from tests.navegador.erp_simulado import PruebaConErpSimulado
from tests.navegador.test_flotante_y_asterisco import _SinRegresion
from tests.navegador.servidor import RAIZ, PruebaEnNavegador
from tests.navegador.test_medicion import IDS, LEAD_JS_SIMULADO

SALUDO = re.compile(r"var saludo='([^']*)';")
CON_ESCRITORIO = (941, 1024, 1100, 1160, 1280, 1439, 1440)
LIMA = "rgb(245, 255, 134)"  # #f5ff86, foco dentro de la banda


def saludo() -> str:
	m = SALUDO.search(sitio.landing_js())
	if not m:
		raise AssertionError("No se encontró `var saludo='...'` en assets/js/landing.js")
	return m.group(1)


def abrir_nosotros(prueba: PruebaEnNavegador, camino: str = "/nosotros/"):
	"""Abre la página y exige 200 (si no existe, el servidor responde 404 y la prueba falla aquí)."""
	respuesta = prueba.pagina.goto(prueba.base + camino, wait_until="domcontentloaded")
	prueba.assertEqual(respuesta.status, 200, f"{camino} responde {respuesta.status}: la página «Nosotros» no existe todavía")
	return prueba.pagina


class PruebaDeNosotros(PruebaEnNavegador):
	def abrir_nosotros(self, camino: str = "/nosotros/"):
		return abrir_nosotros(self, camino)

	def caja(self, selector: str) -> dict:
		self.pagina.wait_for_selector(selector, state="attached", timeout=3000)
		return self.pagina.evaluate(
			"""s => { const e = document.querySelector(s); const r = e.getBoundingClientRect();
				return {top: r.top + scrollY, bottom: r.bottom + scrollY, ancho: r.width, alto: r.height,
					texto: e.innerText.trim().replace(/\\s+/g, ' '), href: e.getAttribute('href')}; }""",
			selector,
		)


class TestPrimerPantallazo(PruebaDeNosotros):
	# H-NOS criterio 6 · agendar_demo.feature «agendar desde cualquier página» · CU-1
	def test_6_celular_375_demo_primero_y_whatsapp_despues(self):
		self.pagina.set_viewport_size({"width": 375, "height": 667})
		self.abrir_nosotros()
		demo = self.caja(".page-intro .btn-primary")
		wa = self.caja(".page-intro .btn-ghost.js-wa")
		self.assertEqual(demo["texto"], "Agenda tu demo")
		self.assertEqual(demo["href"], "#agenda")
		self.assertTrue(wa["texto"].startswith("Escríbenos por WhatsApp"), wa["texto"])
		self.assertLessEqual(demo["top"], 520, f"«Agenda tu demo» empieza en {demo['top']:.0f} px (máximo 520)")
		self.assertGreater(wa["top"], demo["top"], "WhatsApp debe ir después de la demo")

	def test_6_escritorio_1440_los_dos_botones_en_el_pliegue(self):
		self.pagina.set_viewport_size({"width": 1440, "height": 900})
		self.abrir_nosotros()
		for selector in (".page-intro .btn-primary", ".page-intro .btn-ghost.js-wa"):
			c = self.caja(selector)
			self.assertLessEqual(c["bottom"], 900, f"{selector} queda fuera del pliegue (baja hasta {c['bottom']:.0f} px)")

	# H-NOS criterio 12 · agendar_demo.feature «agendar desde cualquier página» · CU-1
	def test_12_tocar_demo_en_la_cabecera_llega_al_calendario_antes_que_los_canales(self):
		self.pagina.set_viewport_size({"width": 375, "height": 812})
		self.abrir_nosotros()
		boton = self.caja(".nav-right a.btn-primary")
		self.assertGreaterEqual(boton["alto"], 44)
		y = self.pagina.evaluate(
			"() => ({agenda: document.querySelector('#agenda').getBoundingClientRect().top + scrollY,"
			" canales: document.querySelector('#contacto .direct').getBoundingClientRect().top + scrollY})"
		)
		self.assertLess(y["agenda"], y["canales"], "El calendario va después de WhatsApp y correo")
		self.pagina.click(".nav-right a.btn-primary")
		self.pagina.wait_for_timeout(1200)
		top = self.pagina.evaluate("() => document.querySelector('#agenda').getBoundingClientRect().top")
		self.assertGreaterEqual(top, 0)
		self.assertLess(top, 406, "El calendario no queda a la vista tras tocar «Demo»")


class TestBanda(PruebaDeNosotros):
	# H-NOS criterio 7 · whatsapp.feature «los enlaces de WhatsApp avisan que abren otra pestaña» · CU-2 · vision board §5
	def test_7_banda_oscura_con_foco_lima_en_modo_claro_y_oscuro(self):
		for esquema in ("light", "dark"):
			with self.subTest(esquema=esquema):
				self.pagina.emulate_media(color_scheme=esquema)
				self.abrir_nosotros()
				fondo = self.pagina.evaluate("() => getComputedStyle(document.querySelector('.cta-band')).backgroundColor")
				self.assertNotEqual(fondo, "rgba(0, 0, 0, 0)", "La banda no tiene fondo: falta `.cta-band` en landing.css (la página no carga blog.css)")
				canales = [int(n) for n in re.findall(r"\d+", fondo)[:3]]
				self.assertLess(sum(canales) / 3, 60, f"La banda no tiene el fondo oscuro de la marca (landing.css): {fondo}")
				self.pagina.locator(".cta-band .btn-primary").scroll_into_view_if_needed()
				self.pagina.locator(".cta-band .btn-primary").focus()
				self.pagina.keyboard.press("Shift+Tab")
				self.pagina.keyboard.press("Tab")  # foco con teclado: activa :focus-visible
				foco = self.pagina.evaluate(
					"() => { const e = document.activeElement; const s = getComputedStyle(e);"
					" return {en_banda: !!e.closest('.cta-band'), color: s.outlineColor, estilo: s.outlineStyle, ancho: parseFloat(s.outlineWidth)}; }"
				)
				self.assertTrue(foco["en_banda"], "El foco no quedó dentro de la banda")
				self.assertEqual(foco["color"], LIMA, "El foco dentro de la banda debe ser lima")
				self.assertNotEqual(foco["estilo"], "none")
				self.assertGreaterEqual(foco["ancho"], 2)

	def test_7_botones_de_la_banda_miden_al_menos_44_px(self):
		self.pagina.set_viewport_size({"width": 375, "height": 812})
		self.abrir_nosotros()
		for selector in (".page-intro .btn", ".cta-band .btn"):
			medidas = self.pagina.evaluate(
				"s => [...document.querySelectorAll(s)].map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })",
				selector,
			)
			self.assertTrue(medidas, f"No hay {selector}")
			self.assertEqual([m for m in medidas if min(m) < 44], [], f"{selector} mide menos de 44 px: {medidas}")


class TestEtiquetaDeOrigen(PruebaDeNosotros):
	"""H-NOS criterio 8 · whatsapp.feature «el mensaje inicial lleva la etiqueta de origen» y «sin campaña el origen es
	directo» · RN-5 · ADR 0004. Se prueba cada WhatsApp de la página: intro, banda, tarjeta de contacto y flotante."""

	WHATSAPPS = {
		"intro": ".page-intro .js-wa",
		"banda": ".cta-band .js-wa",
		"tarjeta": "#contacto .direct .js-wa",
		"flotante": ".wa-float",
	}

	def mensaje_al_tocar(self, selector: str) -> str:
		self.externas.clear()
		boton = self.pagina.locator(selector).first
		boton.scroll_into_view_if_needed()
		boton.click()
		self.esperar_externa(("wa.me", "api.whatsapp.com"))
		hacia_wa = [u for u in self.externas if urlsplit(u).netloc in ("wa.me", "api.whatsapp.com")]
		self.assertTrue(hacia_wa, f"No se abrió WhatsApp al tocar {selector}. Externas: {self.externas}")
		return parse_qs(urlsplit(hacia_wa[-1]).query).get("text", [""])[0]

	def recorrer(self, entrada: str, etiqueta: str):
		for nombre, selector in self.WHATSAPPS.items():
			with self.subTest(whatsapp=nombre):
				self.abrir_nosotros(entrada)
				mensaje = self.mensaje_al_tocar(selector)
				self.assertTrue(mensaje.startswith(saludo()), f"No empieza con el saludo de landing.js: {mensaje!r}")
				self.assertTrue(mensaje.endswith(etiqueta), f"No termina con {etiqueta}: {mensaje!r}")

	def test_8_con_campana(self):
		self.recorrer("/nosotros/?utm_source=meta&utm_campaign=meta-dic", "[ref: nosotros · meta-dic]")

	def test_8_sin_campana_es_directo(self):
		self.recorrer("/nosotros/", "[ref: nosotros · directo]")

	# H-NOS criterio 9 · con JS el enlace y el texto no cambian al cargar (el HTML ya trae el wa.me de CONTACTO)
	def test_9_con_js_los_href_y_los_textos_son_los_del_html(self):
		self.abrir_nosotros()
		self.pagina.wait_for_timeout(500)
		datos = self.pagina.evaluate(
			"""async () => {
				const d = new DOMParser().parseFromString(await (await fetch(location.href)).text(), 'text/html');
				const f = x => ({hrefs: [...x.querySelectorAll('.js-wa')].map(a => a.getAttribute('href')),
					waVal: (x.getElementById('wa-val') || {}).textContent, pie: (x.getElementById('foot-contact') || {}).textContent});
				return {vivo: f(document), html: f(d)};
			}"""
		)
		self.assertEqual(len(datos["html"]["hrefs"]), 4, "Se esperaban 4 .js-wa (intro, banda, tarjeta, flotante)")
		self.assertEqual(datos["vivo"], datos["html"], "landing.js cambió un enlace o texto que el HTML ya traía")
		self.assertEqual(datos["vivo"]["waVal"].strip(), sitio.contacto()["whatsappVisible"])


class TestLeadConOrigen(PruebaConErpSimulado):
	# H-NOS criterio 10 · agendar_demo.feature «la cita queda reservada y el lead lleva su origen» · contenido.feature
	# «el origen se conserva al ir del blog a la agenda» · RN-5 · el ERP está simulado: nunca un lead real
	# [H-ORIG] se quitó el comentario «conservarlas desde el blog es otra historia»; el caso desde el blog es el test de abajo
	def test_10_de_planes_a_nosotros_el_origen_empieza_por_nosotros_con_campana_y_entrada(self):
		self.erp()
		self.pagina.add_init_script(
			"window.__citas = []; document.addEventListener('univia:cita', e => window.__citas.push(e.detail));"
		)
		self.pagina.clock.install()
		self.abrir("/planes/?utm_source=meta&utm_campaign=meta-dic")
		abrir_nosotros(self, "/nosotros/")  # sin UTM: la campaña y la entrada vienen de la visita
		self.pagina.wait_for_selector("#agenda .ag-dia:not([disabled])", timeout=8000)
		self.elegir_primer_horario()
		self.llenar_datos()
		self.enviar("formulario")
		origen = self.leads()[0]["origen"]
		self.assertTrue(origen.startswith("nosotros"), f"El origen no empieza por «nosotros»: {origen!r}")
		self.assertIn("campaign=meta-dic", origen)
		self.assertIn("entrada=/planes/", origen)

	# [H-ORIG] H-NOS criterio 10 en su forma original: la visita empieza en un artículo del blog (que no carga landing.js)
	def test_10_del_blog_a_nosotros_el_origen_empieza_por_nosotros_con_campana_y_entrada(self):
		self.erp()
		self.pagina.add_init_script(
			"window.__citas = []; document.addEventListener('univia:cita', e => window.__citas.push(e.detail));"
		)
		self.pagina.clock.install()
		self.abrir("/blog/que-es-el-ats/?utm_source=meta&utm_campaign=meta-dic")
		abrir_nosotros(self, "/nosotros/")  # sin UTM: la campaña y la entrada vienen de la visita
		self.pagina.wait_for_selector("#agenda .ag-dia:not([disabled])", timeout=8000)
		self.elegir_primer_horario()
		self.llenar_datos()
		self.enviar("formulario")
		origen = self.leads()[0]["origen"]
		self.assertTrue(origen.startswith("nosotros"), f"El origen no empieza por «nosotros»: {origen!r}")
		self.assertIn("campaign=meta-dic", origen)
		self.assertIn("entrada=/blog/que-es-el-ats/", origen)


class TestConsolaYMenu(PruebaConErpSimulado):
	ancho, alto = 375, 812
	PAGINAS = ("/nosotros/", "/", "/planes/", "/plataforma/")

	def abrir_pagina(self, camino: str, errores: list):
		self.pagina.on("pageerror", lambda e: errores.append(f"pageerror: {e}"))
		self.pagina.on("console", lambda m: errores.append(f"console: {m.text}") if m.type == "error" else None)
		if camino == "/nosotros/":
			abrir_nosotros(self, camino)
		else:
			self.abrir(camino)
		self.pagina.wait_for_timeout(600)

	# H-NOS criterio 13 · la consola no muestra errores (landing.js necesita #contacto y los ids de contacto)
	def test_13_la_consola_no_muestra_errores(self):
		self.erp()
		for camino in self.PAGINAS:
			with self.subTest(pagina=camino):
				self.pagina = self.contexto.new_page()
				errores: list = []
				self.abrir_pagina(camino, errores)
				self.assertEqual(errores, [])

	# H-NOS criterio 13 · el menú móvil abre y cierra con clic y con Escape
	def test_13_el_menu_movil_abre_y_cierra_con_clic_y_escape(self):
		self.erp()
		for camino in self.PAGINAS:
			with self.subTest(pagina=camino):
				self.pagina = self.contexto.new_page()
				errores: list = []
				self.abrir_pagina(camino, errores)
				p = self.pagina
				abierto = "() => document.getElementById('burger').getAttribute('aria-expanded') === 'true' && !document.getElementById('mobile-menu').hidden"
				p.click("#burger")
				self.assertTrue(p.evaluate(abierto), "El menú no abrió con clic")
				self.assertIn("Nosotros", p.inner_text("#mobile-menu"))
				p.click("#burger")
				self.assertFalse(p.evaluate(abierto), "El menú no cerró con clic")
				p.click("#burger")
				p.keyboard.press("Escape")
				self.assertFalse(p.evaluate(abierto), "El menú no cerró con Escape")
				self.assertEqual(errores, [])


class TestMenuDeEscritorio(PruebaEnNavegador):
	alto = 900

	# H-NOS criterio 19 · navegación · el menú de escritorio cabe en una línea en las 13 páginas
	def test_19_el_menu_cabe_en_una_linea_sin_desborde(self):
		self.assertIn("/nosotros/", [sitio.ruta(p) for p in sitio.paginas()], "La página /nosotros/ no existe en el repo")
		for ancho in CON_ESCRITORIO:
			self.pagina.set_viewport_size({"width": ancho, "height": self.alto})
			for pagina in sitio.paginas():
				camino = sitio.ruta(pagina)
				with self.subTest(ancho=ancho, pagina=camino):
					self.abrir(camino)
					m = self.pagina.evaluate(
						"""() => {
							const nav = document.querySelector('header.top .nav'), lis = [...nav.querySelectorAll(':scope > ul > li')];
							const tops = new Set(lis.map(li => Math.round(li.getBoundingClientRect().top)));
							return {nav: [nav.scrollWidth, nav.clientWidth], doc: [document.documentElement.scrollWidth, document.documentElement.clientWidth],
								lineas: tops.size, items: lis.length, visible: lis.every(li => li.getBoundingClientRect().width > 0)};
						}"""
					)
					self.assertTrue(m["visible"], "El menú de escritorio no se ve")
					self.assertEqual(m["nav"][0], m["nav"][1], f"La cabecera se desborda: {m['nav']}")
					self.assertEqual(m["doc"][0], m["doc"][1], f"La página se desborda: {m['doc']}")
					self.assertEqual(m["lineas"], 1, "El menú ocupa más de una línea")


class TestEnlaceDelInicio(PruebaEnNavegador):
	# H-NOS criterio 21 · «Conoce más sobre nosotros» mide al menos 44 px de alto a 375 px
	def test_21_el_enlace_mide_44_px_y_lleva_a_nosotros(self):
		self.pagina.set_viewport_size({"width": 375, "height": 812})
		self.abrir("/")
		enlace = self.pagina.locator("#nosotros a", has_text="Conoce más sobre nosotros")
		self.assertEqual(enlace.count(), 1, "El inicio no tiene el enlace «Conoce más sobre nosotros» en #nosotros")
		self.assertGreaterEqual(enlace.bounding_box()["height"], 44)
		self.assertEqual(enlace.get_attribute("href"), "nosotros/")
		enlace.click()
		self.pagina.wait_for_url("**/nosotros/")
		self.assertEqual(self.pagina.locator("h1").inner_text().strip(), "Tu empresa bajo control, sin complicaciones.")


class TestFlotante(PruebaDeNosotros):
	ancho, alto = 375, 812
	PASO = 40

	# H-NOS criterio 14 · whatsapp.feature «WhatsApp desde el blog» (se esconde con la banda) · CU-2 · H-DET
	def test_14_el_flotante_se_esconde_con_la_banda_y_contacto_y_no_tapa_controles(self):
		self.abrir_nosotros()
		self.pagina.wait_for_timeout(400)
		alto = self.pagina.evaluate("document.documentElement.scrollHeight")
		paso = """y => new Promise(listo => { window.scrollTo({top: y, behavior: 'instant'});
			requestAnimationFrame(() => requestAnimationFrame(() => {
				const f = document.querySelector('.wa-float'), vh = innerHeight;
				const en = s => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect(); return r.top < vh && r.bottom > 0; };
				listo({away: f.classList.contains('away'), zona: en('.cta-band') || en('#contacto'),
					tapa: typeof window.univiaTapaControl === 'function' ? !!window.univiaTapaControl(f) : null});
			})); })"""
		pasos = [dict(self.pagina.evaluate(paso, y), y=y) for y in range(0, alto, self.PASO)]
		self.assertTrue(any(p["zona"] for p in pasos), "El recorrido nunca vio la banda ni #contacto")
		self.assertTrue(any(not p["zona"] for p in pasos))
		self.assertIsNotNone(pasos[0]["tapa"], "wa-flotante.js no expone univiaTapaControl")
		visibles_en_zona = [p["y"] for p in pasos if p["zona"] and not p["away"]]
		self.assertEqual(visibles_en_zona, [], f"El flotante se ve sobre la banda o #contacto en y = {visibles_en_zona[:5]}")
		escondidos_fuera = [p["y"] for p in pasos if not p["zona"] and p["away"] and not p["tapa"]]
		self.assertEqual(escondidos_fuera, [], f"El flotante sigue escondido fuera de la banda y #contacto, sin tapar nada, en y = {escondidos_fuera[:5]}")
		tapando = [p["y"] for p in pasos if not p["away"] and p["tapa"]]
		self.assertEqual(tapando, [], f"El flotante tapa un control en y = {tapando[:5]}")


class PruebaConMedicion(PruebaEnNavegador):
	"""Como test_medicion.py: IDs de medición ficticios (sin ellos `seguimiento.js` no pinta el aviso de cookies) y lead.js falso."""

	def setUp(self):
		super().setUp()
		self.pagina.clock.install()
		con_ids = (RAIZ / "seguimiento.js").read_text(encoding="utf-8")
		for clave, valor in IDS.items():
			con_ids = re.sub(rf"(\b{clave}:\s*)''", rf"\g<1>'{valor}'", con_ids)
		self.contexto.route("**/seguimiento.js*", lambda r: r.fulfill(body=con_ids, content_type="text/javascript"))
		self.contexto.route("**/lead.js*", lambda r: r.fulfill(body=LEAD_JS_SIMULADO, content_type="text/javascript"))
		# H-PIX (OK de Joy, 2026-12-22): seguimiento.js solo mide en univiatech.com; se abre Nosotros bajo ese dominio
		simular_dominio(self, "https://univiatech.com")
		self.base = "https://univiatech.com"

	def eventos_ga(self) -> list:
		return self.pagina.evaluate(
			"() => (window.dataLayer || []).filter(x => x && x[0] === 'event').map(x => [x[1], x[2] || {}])"
		)


class TestCookiesYMedicion(PruebaConMedicion):
	# H-NOS criterio 15 · RN-4 · cookies_y_medicion.feature «sin peticiones a terceros antes de aceptar»
	def test_15_sin_decision_no_se_pide_nada_fuera_del_sitio_salvo_el_erp(self):
		abrir_nosotros(self)
		self.pagina.wait_for_selector(".ck-aviso", timeout=3000)
		self.pagina.wait_for_timeout(800)
		hosts = {urlsplit(u).netloc for u in self.externas}
		self.assertLessEqual(hosts, {"qa.univiatech.com", "erp.univiatech.com"}, f"Peticiones a terceros sin consentimiento: {self.externas}")

	# H-NOS criterio 15 · RN-4 · whatsapp.feature «el clic a WhatsApp se mide solo con cookies aceptadas»
	def test_15_con_cookies_aceptadas_el_clic_a_whatsapp_envia_whatsapp_click_de_nosotros(self):
		abrir_nosotros(self, "/nosotros/?utm_source=meta&utm_campaign=meta-dic")
		self.pagina.click(".ck-si")
		self.pagina.locator(".page-intro .js-wa").first.click()
		self.pagina.wait_for_timeout(300)
		clics = [d for n, d in self.eventos_ga() if n == "whatsapp_click"]
		self.assertEqual(len(clics), 1, self.eventos_ga())
		self.assertEqual((clics[0].get("pagina"), clics[0].get("campana")), ("nosotros", "meta-dic"))

	def test_15_si_rechaza_no_se_mide_el_clic(self):
		abrir_nosotros(self)
		self.pagina.click(".ck-no")
		self.pagina.locator(".page-intro .js-wa").first.click()
		self.pagina.wait_for_timeout(300)
		self.assertEqual([n for n, _ in self.eventos_ga()], [])


class TestAccesibilidad(PruebaConErpSimulado):
	# H-NOS criterio 23 (H-65) · «Saltar al contenido», foco visible, sin desplazamiento horizontal y toques de 44 px
	# (el contraste AA en modo claro y oscuro lo mide el QA a mano)
	def recorrer(self, ancho: int, esquema: str):
		self.erp()
		self.pagina.set_viewport_size({"width": ancho, "height": 800})
		self.pagina.emulate_media(color_scheme=esquema)
		abrir_nosotros(self)
		self.pagina.wait_for_timeout(500)

	def test_23_sin_desplazamiento_horizontal_a_320_375_y_1440_en_claro_y_oscuro(self):
		for esquema in ("light", "dark"):
			for ancho in (320, 375, 1440):
				with self.subTest(esquema=esquema, ancho=ancho):
					self.recorrer(ancho, esquema)
					doc = self.pagina.evaluate("() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]")
					self.assertEqual(doc[0], doc[1], f"Hay desplazamiento horizontal a {ancho} px ({esquema}): {doc}")

	def test_23_saltar_al_contenido_es_lo_primero_y_todo_foco_se_ve(self):
		for esquema in ("light", "dark"):
			with self.subTest(esquema=esquema):
				self.recorrer(375, esquema)
				sin_foco = []
				for i in range(60):
					self.pagina.keyboard.press("Tab")
					e = self.pagina.evaluate(
						"""() => { const e = document.activeElement; if (!e || e === document.body) return null;
							const s = getComputedStyle(e), r = e.getBoundingClientRect();
							return {t: (e.innerText || e.getAttribute('aria-label') || e.id || e.tagName).trim().slice(0, 40),
								visible: r.width > 0 && r.height > 0, outline: s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2,
								sombra: s.boxShadow !== 'none'}; }"""
					)
					if e is None:
						break
					if i == 0:
						self.assertIn("Saltar al contenido", e["t"], "El primer foco debe ser «Saltar al contenido»")
					if e["visible"] and not (e["outline"] or e["sombra"]):
						sin_foco.append(e["t"])
				self.assertEqual(sin_foco, [], f"Elementos sin foco visible: {sin_foco}")

	def test_23_botones_y_enlaces_nuevos_miden_44_px_en_claro_y_oscuro(self):
		for esquema in ("light", "dark"):
			for ancho in (320, 375, 1440):
				with self.subTest(esquema=esquema, ancho=ancho):
					self.recorrer(ancho, esquema)
					chicos = self.pagina.evaluate(
						"""() => [...document.querySelectorAll('.page-intro .btn, .cta-band .btn, main a[href="../planes/"]')]
							.map(e => { const r = e.getBoundingClientRect(); return [e.innerText.trim().slice(0, 30), Math.round(r.height)]; })
							.filter(([, h]) => h < 44)"""
					)
					self.assertEqual(chicos, [], f"Miden menos de 44 px de alto: {chicos}")


class TestFlotanteSinRegresion(_SinRegresion):
	# RN-2 · H-PUL criterio 4 (sin issue): parte visible del flotante en /nosotros/ medida en `main` (2026-12-22)
	def test_hpul_4_nosotros_no_empeora(self):
		# 375: 58 → 57 y 1440: 57 → 56 con OK de Joy (2026-12-22, H-RED: el pie suma la fila de redes; CI 57,5 % y 55,9 %)
		self.no_empeora({(375, 812): {"/nosotros/": 57}, (768, 1024): {"/nosotros/": 52}, (1440, 900): {"/nosotros/": 56}})


if __name__ == "__main__":
	unittest.main()
