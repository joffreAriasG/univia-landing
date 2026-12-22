"""Medición con consentimiento (H-37, univia-landing#37 · RN-4 · ADR 0005).

Escenarios: cookies_y_medicion.feature, agendar_demo.feature, whatsapp.feature y solicitud_sin_agenda.feature
(repo privado univia-landing-specs).

Las etiquetas reales nunca se descargan: el servidor de pruebas bloquea todo lo externo. Los IDs de medición son
ficticios y se inyectan solo en el navegador de prueba. El ERP (lead.js) se simula.
"""

import re
import unittest
from urllib.parse import urlsplit

from tests.navegador.test_pix import simular_dominio
from tests.navegador.servidor import RAIZ, PruebaEnNavegador

IDS = {
	"GA4": "G-PRUEBA",
	"GTM": "GTM-PRUEBA",
	"META_PIXEL": "111",
	"LINKEDIN": "222",
	"LINKEDIN_CONVERSION": "301",  # lead
	"LINKEDIN_DEMO": "302",
	"LINKEDIN_WHATSAPP": "303",
}
PRODUCCION = "https://univiatech.com"
RASTREADORES = ("googletagmanager", "google-analytics", "doubleclick", "facebook", "fbcdn", "linkedin", "licdn")
# Google Fonts no es medición: queda fuera de esta historia (anotado en la revisión de diseño).

LEAD_JS_SIMULADO = """
window.UniviaLeads = {enviar: function () { return Promise.resolve({ok: true}); }};
document.addEventListener('univia:lead', function (e) {
  (window.__leads = window.__leads || []).push(e.detail);
  setTimeout(function () {
    document.dispatchEvent(new CustomEvent('univia:lead-resultado', {detail: {ok: true}}));
  }, 50);
});
"""

EVENTOS_JS = """() => ({
  ga: (window.dataLayer || []).filter(x => x && x[0] === 'event').map(x => [x[1], x[2] || {}]),
  fb: ((window.fbq && window.fbq.queue) || []).map(x => Array.prototype.slice.call(x)),
  li: ((window.lintrk && window.lintrk.q) || []).map(x => Array.prototype.slice.call(x)),
})"""


class PruebaDeMedicion(PruebaEnNavegador):
	def setUp(self):
		super().setUp()
		self.pagina.clock.install()  # #97: los 3 s del filtro anti-bot se saltan con el reloj, sin dormir
		original = (RAIZ / "seguimiento.js").read_text(encoding="utf-8")
		con_ids = original
		for clave, valor in IDS.items():
			con_ids = re.sub(rf"(\b{clave}:\s*)''", rf"\g<1>'{valor}'", con_ids)
		self.contexto.route("**/seguimiento.js*", lambda r: r.fulfill(body=con_ids, content_type="text/javascript"))
		self.contexto.route("**/lead.js*", lambda r: r.fulfill(body=LEAD_JS_SIMULADO, content_type="text/javascript"))

	# H-PIX (parada 2, 2026-12-22): seguimiento.js solo mide en univiatech.com, así que estas pruebas abren el sitio
	# local bajo ese dominio (simulado, sin salir del navegador de prueba).
	def abrir(self, camino: str):
		if not getattr(self, "_simulado", False):
			simular_dominio(self, PRODUCCION)
			self._simulado = True
		respuesta = self.pagina.goto(PRODUCCION + camino, wait_until="domcontentloaded")
		self.assertLess(respuesta.status, 400, f"{camino} responde {respuesta.status}: la página no existe")
		return self.pagina

	def a_rastreadores(self) -> list[str]:
		return [u for u in self.externas if any(r in urlsplit(u).netloc for r in RASTREADORES)]

	def eventos(self) -> dict:
		return self.pagina.evaluate(EVENTOS_JS)

	def decidir(self, acepta: bool):
		self.pagina.click(".ck-si" if acepta else ".ck-no")

	def enviar_solicitud(self, con_cita: bool):
		"""Llena el formulario de inicio y envía con «Solo enviar solicitud». Con cita, simula el horario reservado del ERP."""
		p = self.pagina
		p.click(".ag-sin")  # «Prefiero que me contacten para coordinar»: muestra el paso 2 (datos)
		if con_cita:
			p.evaluate(
				"() => { window.__agenda = Object.assign(window.__agenda || {}, {valor: () => ("
				"{valor: '2026-12-02 10:00:00', texto: 'miércoles 2 de diciembre, 10:00 (hora de Ecuador)', reserva: true})}) }"
			)
		p.fill("#f-nombre", "Persona de Prueba")
		p.fill("#f-empresa", "Univia Tech")
		p.fill("#f-tel", "0999999999")
		p.fill("#f-correo", "prueba@example.com")
		p.check("#f-consent")
		p.clock.fast_forward(3100)  # el formulario ignora envíos en los primeros 3 s (protección contra bots)
		p.click("button[data-via='formulario']")
		p.wait_for_function("() => (window.__leads || []).length > 0", timeout=5000)
		p.wait_for_timeout(300)

	def nombres_ga(self) -> list[str]:
		return [nombre for nombre, _ in self.eventos()["ga"]]


class TestSinConsentimiento(PruebaDeMedicion):
	# RN-4 · H-37 criterio 1 · cookies_y_medicion.feature «sin decisión no se carga ninguna etiqueta»
	def test_sin_decision_no_hay_peticiones_a_rastreadores(self):
		self.abrir("/")
		self.pagina.wait_for_selector(".ck-aviso")
		self.abrir("/planes/")
		self.pagina.wait_for_timeout(800)
		self.assertEqual(self.a_rastreadores(), [])

	# RN-4 · H-37 criterio 2 · cookies_y_medicion.feature «si rechaza, el sitio funciona igual»
	def test_si_rechaza_el_lead_llega_y_no_hay_conversiones(self):
		self.abrir("/")
		self.decidir(acepta=False)
		self.enviar_solicitud(con_cita=False)
		self.assertEqual(len(self.pagina.evaluate("window.__leads")), 1)
		self.assertEqual(self.a_rastreadores(), [])
		self.assertEqual(self.nombres_ga(), [])


class TestConversionesConConsentimiento(PruebaDeMedicion):
	# RN-4 · ADR 0005 · H-37 criterio 3 · agendar_demo.feature «la demo reservada cuenta como conversión…»
	def test_cita_reservada_es_schedule_demo(self):
		self.abrir("/")
		self.decidir(acepta=True)
		self.enviar_solicitud(con_cita=True)
		ev = self.eventos()
		self.assertIn("schedule_demo", [n for n, _ in ev["ga"]])
		self.assertIn(["track", "Schedule"], ev["fb"])
		self.assertIn(["track", {"conversion_id": int(IDS["LINKEDIN_DEMO"])}], ev["li"])

	# RN-4 · RN-5 · ADR 0005 · H-37 criterio 4 · whatsapp.feature «el clic a WhatsApp se mide…»
	def test_whatsapp_de_contacto_es_whatsapp_click_con_origen(self):
		self.abrir("/?utm_source=meta&utm_campaign=meta-dic")
		self.decidir(acepta=True)
		self.pagina.locator(".js-wa").first.click()
		self.pagina.wait_for_timeout(300)
		ev = self.eventos()
		clics = [d for n, d in ev["ga"] if n == "whatsapp_click"]
		self.assertEqual(len(clics), 1, ev["ga"])
		self.assertEqual((clics[0].get("pagina"), clics[0].get("campana")), ("inicio", "meta-dic"))
		self.assertIn(["track", "Contact"], ev["fb"])
		self.assertIn(["track", {"conversion_id": int(IDS["LINKEDIN_WHATSAPP"])}], ev["li"])

	# H-37 criterio 4 (borde) · «compartir por WhatsApp» no es contacto
	def test_compartir_articulo_no_cuenta_como_contacto(self):
		self.abrir("/blog/que-es-el-ats/")
		self.decidir(acepta=True)
		self.pagina.click("#sh-wa")
		self.pagina.wait_for_timeout(300)
		ev = self.eventos()
		self.assertNotIn("whatsapp_click", [n for n, _ in ev["ga"]])
		self.assertNotIn(["track", "Contact"], ev["fb"])

	# RN-4 · H-37 criterio 5 · solicitud_sin_agenda.feature «el lead cuenta como conversión…»
	def test_lead_es_generate_lead(self):
		self.abrir("/")
		self.decidir(acepta=True)
		self.enviar_solicitud(con_cita=False)
		ev = self.eventos()
		self.assertIn("generate_lead", [n for n, _ in ev["ga"]])
		self.assertNotIn("schedule_demo", [n for n, _ in ev["ga"]])
		self.assertIn(["track", "Lead"], ev["fb"])
		self.assertIn(["track", {"conversion_id": int(IDS["LINKEDIN_CONVERSION"])}], ev["li"])


if __name__ == "__main__":
	unittest.main()
