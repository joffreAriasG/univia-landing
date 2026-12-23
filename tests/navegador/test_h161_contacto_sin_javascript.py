"""El contacto funciona sin JavaScript sin perder datos (H-161, univia-landing#161 · RN-4, RN-5 · CU-1 a CU-4).

Historia: specs/spec/historias/H-161-contacto-sin-javascript.md (repo privado univia-landing-specs), criterios 1 a 5, 7 y
10. Diseño: specs/diseno/h161-contacto-sin-javascript-2026-12-23.md. Escenarios propuestos A, B y C de la historia.
La parte estática (criterios 6 y 10) está en tests/estaticas/test_h161_contacto_sin_javascript.py.
La red externa va bloqueada y el ERP se simula (ADR 0007): ningún lead real. Los datos del formulario son ficticios.
"""

import unittest
from urllib.parse import urlsplit

from tests.estaticas import sitio
from tests.navegador.erp_simulado import CELULAR, CORREO, EMPRESA, NOMBRE, PruebaConErpSimulado
from tests.navegador.servidor import PruebaEnNavegador

PAGINAS = ("/", "/planes/", "/plataforma/", "/nosotros/")
ANCHOS = ((375, 812), (1440, 900))
DESDE_OTRA_PAGINA = ("/blog/", "/blog/que-es-un-erp/", "/politica-de-datos/", "/404.html")
SIN_SCRIPTS = ("**/assets/js/landing.js*", "**/assets/js/agenda.js*", "**/lead.js*")

# Posiciones (en la ventana) de lo que importa de #contacto y del encabezado fijo.
CAJAS = """() => {
	const caja = s => { const e = document.querySelector(s); if (!e || !e.getClientRects().length) return null;
		const r = e.getBoundingClientRect(); return {x: r.left, y: r.top, der: r.right, abajo: r.bottom}; };
	const seccion = document.getElementById('contacto');
	return {
		encabezado: caja('header'), seccion: caja('#contacto'), cabeza: caja('#contacto .sec-head'),
		titulo: caja('#contacto h2'), entrada: caja('#contacto .sec-head p'),
		wa: caja('#contacto .chan:nth-of-type(1)'), correo: caja('#contacto .chan:nth-of-type(2)'),
		pie: caja('body > footer'), alto: innerHeight,
		relleno: parseFloat(getComputedStyle(seccion).paddingBottom),
	};
}"""

# Intenta enfocar cada control que casa con el selector y devuelve los que sí reciben el foco.
RECIBEN_FOCO = """s => [...document.querySelectorAll(s)].filter(e => { e.focus(); return document.activeElement === e; })
	.map(e => e.id || e.dataset.via || e.dataset.copy || e.tagName)"""


class _Base(PruebaEnNavegador):
	def nueva(self, ancho: int, alto: int, js: bool = False, bloquear: tuple = ()):
		"""Contexto propio con el mismo bloqueo de red; `bloquear`: rutas de scripts que no llegan."""
		contexto = self.navegador.new_context(
			viewport={"width": ancho, "height": alto}, java_script_enabled=js, reduced_motion="reduce")
		self.addCleanup(contexto.close)
		contexto.route("**/*", self._solo_local)
		for patron in bloquear:
			contexto.route(patron, lambda ruta: ruta.abort())
		self.pagina = contexto.new_page()
		return self.pagina

	def cargar(self, camino: str, ancho: int = 1440, alto: int = 900, **opciones):
		self.nueva(ancho, alto, **opciones)
		respuesta = self.pagina.goto(self.base + camino, wait_until="load")
		self.assertLess(respuesta.status, 400, f"{camino} responde {respuesta.status}")
		return self.pagina

	def esperar_quieta(self):
		"""Espera a que el desplazamiento deje de moverse."""
		antes = None
		for _ in range(40):
			ahora = self.pagina.evaluate("scrollY")
			if ahora == antes:
				return
			antes = ahora
			self.pagina.wait_for_timeout(100)
		self.fail("La página no deja de desplazarse")


class TestSinJavaScript(_Base):
	def cada_pagina_y_ancho(self):
		for camino in PAGINAS:
			for ancho, alto in ANCHOS:
				yield camino, ancho, alto

	# H-161 · control: de verdad no corre JavaScript (landing.js reescribiría #mail-val y agenda.js llenaría #agenda)
	def test_control_el_contexto_no_corre_js(self):
		self.cargar("/")
		self.assertEqual(self.pagina.evaluate("document.getElementById('agenda').childElementCount"), 0)

	# RN-4 · H-161 criterio 1 · el formulario no se ve, no recibe foco ni está en el árbol de accesibilidad
	def test_1_el_formulario_no_se_ve_ni_recibe_foco_ni_se_anuncia(self):
		for camino, ancho, alto in self.cada_pagina_y_ancho():
			with self.subTest(pagina=camino, ancho=ancho):
				self.cargar(camino, ancho, alto)
				self.assertFalse(self.pagina.locator("#lead").is_visible(), "El formulario se ve sin JavaScript")
				self.assertEqual(self.pagina.evaluate(RECIBEN_FOCO, "#lead input, #lead select, #lead textarea, #lead button, #lead a"),
					[], "Controles del formulario que reciben foco")
				seccion = self.pagina.locator("#contacto")
				anunciados = {rol: seccion.get_by_role(rol).count() for rol in ("textbox", "combobox", "checkbox")}
				anunciados["botón de envío"] = seccion.get_by_role("button", name="Enviar").count()
				self.assertEqual(anunciados, dict.fromkeys(anunciados, 0), "El lector de pantalla anuncia el formulario")

	# CU-2 · H-161 criterio 2 · título, WhatsApp y correo se ven; los enlaces conservan su destino
	def test_2_se_ven_titulo_whatsapp_y_correo_con_sus_enlaces(self):
		c = sitio.contacto()
		for camino, ancho, alto in self.cada_pagina_y_ancho():
			with self.subTest(pagina=camino, ancho=ancho):
				self.cargar(camino, ancho, alto)
				for visible in ("#contacto h2", "#wa-val", "#mail-val", "#contacto a.js-wa", "#mail-link"):
					self.assertTrue(self.pagina.locator(visible).is_visible(), f"No se ve {visible}")
				self.assertTrue(self.pagina.locator("#contacto a.js-wa").get_attribute("href").startswith(f"https://wa.me/{c['whatsapp']}?"))
				self.assertTrue(self.pagina.locator("#mail-link").get_attribute("href").startswith(f"mailto:{c['correo']}?"))

	# CU-2 · H-161 criterio 2 · a 375 px: título, WhatsApp, correo y pie, sin hueco donde estaba el formulario
	def test_2_en_el_celular_van_en_orden_y_sin_hueco(self):
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.cargar(camino, 375, 812)
				c = self.pagina.evaluate(CAJAS)
				self.assertLessEqual(c["titulo"]["abajo"], c["wa"]["y"])
				self.assertLessEqual(c["wa"]["abajo"], c["correo"]["y"])
				self.assertLessEqual(c["correo"]["abajo"], c["pie"]["y"])
				self.assertLessEqual(c["wa"]["y"] - c["entrada"]["abajo"], 40, "Hueco entre el texto de entrada y WhatsApp")
				sobra = c["seccion"]["abajo"] - c["correo"]["abajo"] - c["relleno"]
				self.assertLessEqual(sobra, 2, f"Hay {sobra:.0f} px entre la tarjeta de correo y el final de #contacto")
				self.assertLessEqual(c["pie"]["y"] - c["seccion"]["abajo"], 2, "Hueco entre #contacto y el pie")

	def a_la_vista_el_titulo_y_los_canales(self):
		self.esperar_quieta()
		c = self.pagina.evaluate(CAJAS)
		self.assertIsNotNone(c["titulo"], "No se ve el título de #contacto")
		self.assertGreaterEqual(c["titulo"]["y"], c["encabezado"]["abajo"] - 1,
			f"El título queda bajo el encabezado o arriba de la ventana: y={c['titulo']['y']:.0f}")
		self.assertLessEqual(c["titulo"]["abajo"], c["alto"], f"El título queda debajo de la ventana: y={c['titulo']['y']:.0f}")
		self.assertIsNotNone(c["wa"], "No se ve la tarjeta de WhatsApp")
		self.assertTrue(c["encabezado"]["abajo"] < c["wa"]["y"] < c["alto"],
			f"La tarjeta de WhatsApp no queda a continuación, a la vista: y={c['wa']['y']:.0f} de {c['alto']}")

	# CU-1 · CU-4 · H-161 criterio 3 · un enlace a #agenda de la misma página muestra el título y los canales
	def test_3_el_salto_a_agenda_en_la_misma_pagina(self):
		for camino, ancho, alto in self.cada_pagina_y_ancho():
			with self.subTest(pagina=camino, ancho=ancho):
				self.cargar(camino, ancho, alto)
				self.pagina.locator('a[href="#agenda"]:visible').first.click()
				self.assertIn(urlsplit(self.pagina.url).fragment, ("agenda", "contacto"))
				self.a_la_vista_el_titulo_y_los_canales()

	# CU-1 · H-161 criterio 3 · lo mismo llegando desde un artículo, el blog, la política o el 404
	def test_3_el_salto_a_agenda_desde_otra_pagina(self):
		for origen in DESDE_OTRA_PAGINA:
			for ancho, alto in ANCHOS:
				with self.subTest(desde=origen, ancho=ancho):
					self.cargar(origen, ancho, alto)
					self.pagina.locator('a[href$="/#agenda"]:visible').first.click()
					self.pagina.wait_for_load_state("load")
					self.assertEqual(urlsplit(self.pagina.url).path, "/", self.pagina.url)
					self.a_la_vista_el_titulo_y_los_canales()

	# CU-2 · H-161 criterio 4 · los botones de copiar no responden sin JavaScript: no se ven ni reciben foco
	def test_4_los_botones_copiar_no_se_ven_ni_reciben_foco(self):
		for camino, ancho, alto in self.cada_pagina_y_ancho():
			with self.subTest(pagina=camino, ancho=ancho):
				self.cargar(camino, ancho, alto)
				botones = self.pagina.locator("#contacto [data-copy]")
				self.assertEqual(botones.count(), 2, "Control: el HTML trae los dos botones de copiar")
				self.assertEqual([botones.nth(i).is_visible() for i in range(2)], [False, False], "«Copiar» se ve sin JavaScript")
				self.assertEqual(self.pagina.evaluate(RECIBEN_FOCO, "#contacto [data-copy]"), [])

	# CU-2 · H-161 criterio 5 · a 1440 px el título a la izquierda y las tarjetas a la derecha, alineadas con su inicio
	def test_5_en_escritorio_las_tarjetas_van_a_la_derecha(self):
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.cargar(camino, 1440, 900)
				c = self.pagina.evaluate(CAJAS)
				titulo, wa, correo, cabeza = c["titulo"], c["wa"], c["correo"], c["cabeza"]
				self.assertGreaterEqual(wa["x"], cabeza["der"], f"WhatsApp no está a la derecha del título (x={wa['x']:.0f})")
				self.assertAlmostEqual(correo["x"], wa["x"], delta=1)
				self.assertGreaterEqual(correo["y"], wa["abajo"])
				# «Inicio del título»: entre el borde superior del bloque (antetítulo «Contacto») y el del <h2>
				self.assertTrue(cabeza["y"] - 2 <= wa["y"] <= titulo["y"] + 2,
					f"La tarjeta no está alineada con el inicio del título: {wa['y']:.0f}, título {cabeza['y']:.0f}-{titulo['y']:.0f}")


class TestConJavaScript(_Base):
	# CU-1 · H-161 criterio 7 · el formulario y los botones están desde la primera pintura (sin que llegue ningún script)
	def test_7_el_formulario_esta_desde_la_primera_pintura(self):
		for camino in PAGINAS:
			for ancho, alto in ANCHOS:
				with self.subTest(pagina=camino, ancho=ancho):
					self.cargar(camino, ancho, alto, js=True, bloquear=SIN_SCRIPTS)
					for visible in ("#lead", "#f-nombre", '#contacto [data-copy="wa"]', '#contacto [data-copy="mail"]'):
						self.assertTrue(self.pagina.locator(visible).is_visible(), f"{visible} depende de un script para verse")

	# RN-4 · H-161 criterio 10 · con landing.js caído, un envío nativo no deja ningún campo en la dirección
	def test_10_un_envio_nativo_no_pone_los_campos_en_la_direccion(self):
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				p = self.cargar(camino, js=True, bloquear=SIN_SCRIPTS)
				p.fill("#f-nombre", NOMBRE)
				p.fill("#f-empresa", EMPRESA)
				p.fill("#f-tel", CELULAR)
				p.fill("#f-correo", CORREO)
				p.check("#f-consent")
				with p.expect_navigation() as navegacion:  # control: el envío nativo ocurre
					p.click("#lead button[data-via='formulario']")
				for direccion in (navegacion.value.url if navegacion.value else p.url, p.url):
					partes = urlsplit(direccion)
					self.assertEqual(partes.query, "", f"{camino}: los campos quedan en la dirección: {direccion}")


class TestAgendaConJavaScript(PruebaConErpSimulado):
	# CU-1 · H-161 criterio 7 · con JavaScript «#agenda» sigue llevando al calendario (hoy ya se cumple)
	def test_7_el_enlace_a_agenda_lleva_al_calendario(self):
		for camino in PAGINAS:
			for ancho, alto in ANCHOS:
				with self.subTest(pagina=camino, ancho=ancho):
					contexto = self.navegador.new_context(viewport={"width": ancho, "height": alto}, reduced_motion="reduce")
					self.addCleanup(contexto.close)
					contexto.route("**/*", self._solo_local)
					self.contexto, self.pagina = contexto, contexto.new_page()
					self.erp()
					self.abrir_con_agenda(camino + "?prueba=1")
					self.pagina.locator('a[href="#agenda"]:visible').first.click()
					anterior = None
					for _ in range(40):
						ahora = self.pagina.evaluate("scrollY")
						if ahora == anterior:
							break
						anterior = ahora
						self.pagina.clock.run_for(100)
						self.pagina.wait_for_timeout(100)
					arriba, encabezado = self.pagina.evaluate(
						"[document.getElementById('agenda').getBoundingClientRect().top, document.querySelector('header').getBoundingClientRect().bottom]")
					self.assertTrue(encabezado - 1 <= arriba < alto, f"#agenda queda en y={arriba:.0f}")
					self.assertTrue(self.pagina.locator("#agenda .ag-dia:not([disabled])").first.is_visible())


if __name__ == "__main__":
	unittest.main()
