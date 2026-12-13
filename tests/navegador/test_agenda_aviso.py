"""H-66 · la agenda avisa a la vista si `lead.js` no carga (univia-landing#66, criterios 4 a 8 · RN-1, RN-5).

Escenarios: agendar_demo.feature «lead.js no carga» y «el ERP no responde con horarios» (repo privado
univia-landing-specs). Textos: specs/textos/h66-aviso-agenda.md. Diseño: specs/diseno/h66-aviso-agenda.md.
El ERP está simulado con `route` (ADR 0007): ninguna prueba toca el ERP de QA o de producción ni crea leads.
"""

import json
import unittest
from datetime import date, timedelta
from urllib.parse import parse_qs, urlsplit

from tests.estaticas import sitio
from tests.navegador.servidor import PruebaEnNavegador

TITULO = "Por ahora no podemos mostrarte la agenda"
FRASE = "Escríbenos por WhatsApp y coordinamos tu demo contigo."
BOTON = "Agenda tu demo por WhatsApp"
SALUDO = "Hola, quiero agendar una demo de Univia Tech. La agenda del sitio no me cargó."
RESPALDO = "Te confirmamos la cita por WhatsApp o correo"
PAGINAS = ("/", "/planes/", "/plataforma/", "/nosotros/")  # las únicas con #agenda ([H-NOS] suma /nosotros/)

LEAD_JS_SIMULADO = """
window.UniviaLeads = {enviar: function () { return Promise.resolve({ok: true}); }};
document.addEventListener('univia:lead', function () {
  setTimeout(function () { document.dispatchEvent(new CustomEvent('univia:lead-resultado', {detail: {ok: true}})); }, 50);
});
"""

# Registra todo lo que se pinta en #agenda: así se ve si el calendario o el aviso aparecieron aunque sea un instante.
OBSERVADOR = """
window.__agendaVista = {calendario: false, aviso: false, nodos: 0};
new MutationObserver(function (ms) {
  var a = document.getElementById('agenda');
  if (!a) return;
  window.__agendaVista.nodos += ms.length;
  if (a.querySelector('.ag-grid, .ag-dia')) window.__agendaVista.calendario = true;
  if (a.textContent.indexOf('Por ahora no podemos mostrarte la agenda') >= 0) window.__agendaVista.aviso = true;
}).observe(document, {childList: true, subtree: true, characterData: true});
"""

CLS = """
window.__cls = 0;
new PerformanceObserver(function (l) {
  l.getEntries().forEach(function (e) { if (!e.hadRecentInput) window.__cls += e.value; });
}).observe({type: 'layout-shift', buffered: true});
"""


def horarios_del_erp() -> str:
	"""Respuesta simulada de `agenda.horarios`: tres días hábiles futuros con dos horas libres."""
	dias, d = {}, date.today() + timedelta(days=3)
	while len(dias) < 3:
		if d.weekday() < 5:
			dias[d.isoformat()] = ["10:00", "15:00"]
		d += timedelta(days=1)
	return json.dumps({"message": {"activa": True, "dias": dias}})


def numero_de_contacto() -> str:
	"""[H-100] El número de `CONTACTO.whatsapp`, leído con el único ayudante `sitio.contacto()`."""
	return sitio.contacto()["whatsapp"]


class PruebaDeAgenda(PruebaEnNavegador):
	def erp_con_horarios(self):
		self.contexto.route("**/*agenda.horarios*", lambda r: r.fulfill(body=horarios_del_erp(), content_type="application/json", headers={"access-control-allow-origin": "*"}))

	def lead_js_no_carga(self, modo: str = "aborta"):
		if modo == "404":
			self.contexto.route("**/lead.js*", lambda r: r.fulfill(status=404, body="no existe", content_type="text/plain"))
		else:
			self.contexto.route("**/lead.js*", lambda r: r.abort())

	def lead_js_carga(self):
		self.contexto.route("**/lead.js*", lambda r: r.fulfill(body=LEAD_JS_SIMULADO, content_type="text/javascript"))

	def agenda_lista(self, camino: str = "/"):
		"""Abre la página y espera a que la agenda deje de decir «Cargando» (el respaldo vence a los 3,5 s)."""
		self.pagina.add_init_script(OBSERVADOR)
		self.abrir(camino)
		self.pagina.wait_for_function(
			"() => { const a = document.getElementById('agenda'); return a && a.textContent.trim() && !a.textContent.includes('Cargando'); }",
			timeout=8000,
		)
		return self.pagina.locator("#agenda")

	def mensaje_de_whatsapp_al_tocar(self) -> str:
		enlaces = self.pagina.locator("#agenda a[href*='wa.me/']")
		self.assertEqual(enlaces.count(), 1, "La agenda sin lead.js debe tener un único enlace a WhatsApp")
		enlaces.first.click()
		self.esperar_externa(("wa.me", "api.whatsapp.com"))
		hacia_wa = [u for u in self.externas if urlsplit(u).netloc in ("wa.me", "api.whatsapp.com")]
		self.assertTrue(hacia_wa, f"No se abrió WhatsApp. Externas: {self.externas}")
		self.ultimo_wa = hacia_wa[-1]
		return parse_qs(urlsplit(hacia_wa[-1]).query).get("text", [""])[0]


class TestAvisoSinLeadJs(PruebaDeAgenda):
	# H-66 criterio 4 · agendar_demo.feature «lead.js no carga»
	def test_aviso_a_la_vista_con_el_texto_aprobado_y_sin_calendario(self):
		self.erp_con_horarios()  # el ERP responde: solo falta lead.js
		for modo in ("aborta", "404"):
			self.lead_js_no_carga(modo)
			for camino in PAGINAS:
				with self.subTest(modo=modo, pagina=camino):
					self.pagina = self.contexto.new_page()
					agenda = self.agenda_lista(camino)
					texto = agenda.inner_text()
					self.assertIn(TITULO, texto)
					self.assertIn(FRASE, texto)
					self.assertIn(BOTON, texto)
					self.assertTrue(agenda.locator("a", has_text=BOTON).is_visible(), "El botón de WhatsApp no se ve")
					self.assertEqual(agenda.locator(".ag-dia, .ag-grid").count(), 0, "Hay calendario en vez del aviso")
					self.assertNotIn("Paso 1 de 2", texto)
					self.assertNotIn("Prefiero que me contacten", texto)
					self.assertFalse(self.pagina.locator("#paso2").is_visible(), "El paso 2 no debe ofrecerse sin lead.js")
					self.pagina.close()

	# H-66 criterio 4 · «pintar una sola vez»: nunca un calendario que luego se cambia por el aviso
	def test_se_pinta_una_sola_vez_sin_calendario_intermedio(self):
		self.erp_con_horarios()
		self.lead_js_no_carga()
		self.agenda_lista("/")
		visto = self.pagina.evaluate("window.__agendaVista")
		self.assertTrue(visto["aviso"], "El aviso nunca se pintó")
		self.assertFalse(visto["calendario"], "Se pintó el calendario antes de decidir por el aviso")


class TestAvisoWhatsApp(PruebaDeAgenda):
	# H-66 criterio 5 · RN-1 (ADR 0003) y RN-5 (ADR 0004) · whatsapp.feature
	def test_enlace_con_numero_de_contacto_saludo_y_etiqueta_de_origen(self):
		self.erp_con_horarios()
		self.lead_js_no_carga()
		self.agenda_lista("/planes/?utm_source=meta&utm_campaign=meta-dic")
		mensaje = self.mensaje_de_whatsapp_al_tocar()
		self.assertIn(f"wa.me/{numero_de_contacto()}", self.ultimo_wa)
		self.assertTrue(mensaje.startswith(SALUDO), f"Saludo distinto del aprobado: {mensaje!r}")
		self.assertTrue(mensaje.endswith("[ref: planes · meta-dic]"), f"Sin etiqueta de origen: {mensaje!r}")


class TestAvisoEnCelular(PruebaDeAgenda):
	ancho, alto = 375, 812

	# H-66 criterio 8 · diseño: una línea a 375 px, botón de al menos 44 px, sin desborde
	def test_una_linea_44px_y_sin_desborde(self):
		self.erp_con_horarios()
		self.lead_js_no_carga()
		agenda = self.agenda_lista("/")
		boton = agenda.locator("a", has_text=BOTON)
		self.assertEqual(boton.count(), 1, "No hay botón de WhatsApp en el aviso")
		medidas = boton.evaluate(
			"""b => { const textos = [...b.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim());
				const rects = textos.flatMap(n => { const r = document.createRange(); r.selectNodeContents(n); return [...r.getClientRects()]; });
				const lineas = new Set(rects.filter(x => x.width > 0).map(x => Math.round(x.top))).size;
				return {alto: b.getBoundingClientRect().height, lineas: lineas}; }"""
		)
		self.assertGreaterEqual(medidas["alto"], 44)
		self.assertEqual(medidas["lineas"], 1, "El texto del botón no cabe en una línea a 375 px")
		desborde = self.pagina.evaluate("document.documentElement.scrollWidth - window.innerWidth")
		self.assertLessEqual(desborde, 0, "Hay desborde horizontal a 375 px")

	# H-66 criterio 8 · diseño: «Cargando…» y una sola pintura; el aviso no mueve la página
	def test_cls_bajo_al_pintar_el_aviso(self):
		self.erp_con_horarios()
		self.lead_js_no_carga()
		self.pagina.add_init_script(CLS)
		self.agenda_lista("/")
		visto = self.pagina.evaluate("window.__agendaVista")
		self.assertTrue(visto["aviso"], "El aviso nunca se pintó")
		self.pagina.wait_for_timeout(500)
		self.assertLess(self.pagina.evaluate("window.__cls"), 0.1)


class TestAvisoAnunciado(PruebaDeAgenda):
	# H-66 criterio 8 · diseño: role="status" solo en título + frase; el enlace queda fuera
	def test_role_status_en_titulo_y_frase_y_no_en_el_enlace(self):
		self.erp_con_horarios()
		self.lead_js_no_carga()
		agenda = self.agenda_lista("/")
		estado = agenda.locator("[role='status']")
		self.assertEqual(estado.count(), 1, "Falta el contenedor role=status del aviso")
		self.assertIn(TITULO, estado.inner_text())
		self.assertIn(FRASE, estado.inner_text())
		self.assertEqual(estado.locator("a").count(), 0, "El enlace no debe ir dentro del role=status")


class TestSinRegresion(PruebaDeAgenda):
	# H-66 criterio 6 · resguardo: con lead.js y horarios del ERP no hay aviso y el calendario funciona
	def test_con_lead_js_y_horarios_no_hay_aviso(self):
		self.erp_con_horarios()
		self.lead_js_carga()
		agenda = self.agenda_lista("/")
		self.assertGreater(agenda.locator(".ag-dia:not([disabled])").count(), 0, "No hay días elegibles")
		self.assertIn("Solo ves los horarios libres", agenda.inner_text())
		self.assertFalse(self.pagina.evaluate("window.__agendaVista").get("aviso"), "Apareció el aviso con lead.js cargado")

	# H-66 criterio 4 (borde) · resguardo: un lead.js lento pero que carga no hace parpadear el aviso
	def test_lead_js_lento_no_muestra_el_aviso(self):
		self.erp_con_horarios()

		def lento(ruta):
			self.pagina.wait_for_timeout(1500)
			ruta.fulfill(body=LEAD_JS_SIMULADO, content_type="text/javascript")

		self.contexto.route("**/lead.js*", lento)
		agenda = self.agenda_lista("/")
		self.assertGreater(agenda.locator(".ag-dia:not([disabled])").count(), 0)
		self.assertFalse(self.pagina.evaluate("window.__agendaVista")["aviso"], "El aviso parpadeó mientras lead.js cargaba")

	# H-66 criterio 7 · resguardo · agendar_demo.feature «el ERP no responde con horarios»
	def test_fetch_falla_pero_lead_js_carga_mantiene_el_respaldo(self):
		self.contexto.route("**/*agenda.horarios*", lambda r: r.abort())
		self.lead_js_carga()
		agenda = self.agenda_lista("/")
		texto = agenda.inner_text()
		self.assertIn(RESPALDO, texto)
		self.assertGreater(agenda.locator(".ag-dia:not([disabled])").count(), 0, "Sin horarios de respaldo")
		self.assertNotIn(TITULO, texto)
		self.assertFalse(self.pagina.evaluate("window.__agendaVista")["aviso"])

	# H-66 criterio 7 · resguardo: el ERP que no contesta en 3,5 s también cae al respaldo, sin aviso
	def test_erp_que_no_contesta_mantiene_el_respaldo(self):
		def colgado(ruta):
			pass  # ni responde ni corta: la petición queda esperando

		self.contexto.route("**/*agenda.horarios*", colgado)
		self.lead_js_carga()
		agenda = self.agenda_lista("/")
		self.assertIn(RESPALDO, agenda.inner_text())
		self.assertNotIn(TITULO, agenda.inner_text())


class TestNumeroUnico(unittest.TestCase):
	# H-66 criterio 5 · resguardo estático (RN-1, ADR 0003): agenda.js no duplica el número ni arma wa.me a mano
	def test_agenda_js_no_escribe_el_numero(self):
		agenda_js = (sitio.RAIZ / "assets" / "js" / "agenda.js").read_text(encoding="utf-8")
		self.assertNotIn(numero_de_contacto(), agenda_js)
		self.assertNotIn("wa.me/", agenda_js)


if __name__ == "__main__":
	unittest.main()
