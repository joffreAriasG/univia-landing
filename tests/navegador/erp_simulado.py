"""ERP simulado para las pruebas del flujo CU-1 (H-86 · ADR 0007).

Todo por `route`: ningún lead real y ningún acceso al ERP de QA o de producción (la red externa ya la bloquea
`servidor.py`). Imita lo que `landing.js` y `agenda.js` usan de `lead.js`:
  - `window.UniviaLeads.enviar(lead)`: el reenvío por horario ocupado lo llama directo.
  - evento `univia:lead` (lo emite el formulario) y respuesta con `univia:lead-resultado`.
Cada payload recibido queda en `window.__leads`. La respuesta que da el ERP se cambia en la página con
`window.__erp.respuesta` (p. ej. {ok: true} o {ok: false, error: '...'}).
"""

import json
from datetime import date, timedelta

from tests.navegador.servidor import PruebaEnNavegador

LEAD_JS = """
window.__leads = [];
window.__erp = {respuesta: {ok: true}, retardo: 50};
window.UniviaLeads = {enviar: function (lead) {
  window.__leads.push(lead);
  return Promise.resolve(window.__erp.respuesta);
}};
document.addEventListener('univia:lead', function (e) {
  window.__leads.push(e.detail);
  setTimeout(function () {
    document.dispatchEvent(new CustomEvent('univia:lead-resultado', {detail: window.__erp.respuesta}));
  }, window.__erp.retardo);
});
"""

NOMBRE, EMPRESA, CELULAR, CORREO = "Persona de Prueba", "Empresa de Prueba SA", "0999999999", "prueba@example.com"


def dias_del_erp(cuantos: int = 3, horas: tuple = ("10:00", "15:00")) -> dict:
	"""`cuantos` días hábiles futuros (desde hoy + 3) con las horas libres dadas."""
	dias, d = {}, date.today() + timedelta(days=3)
	while len(dias) < cuantos:
		if d.weekday() < 5:
			dias[d.isoformat()] = list(horas)
		d += timedelta(days=1)
	return dias


class PruebaConErpSimulado(PruebaEnNavegador):
	"""Base para las pruebas del formulario y la agenda con un ERP falso. Siempre con `?prueba=1`."""

	def erp(self, dias: dict | None = None):
		"""`lead.js` falso y respuesta fija de `agenda.horarios`. Devuelve los días que ofrece el ERP."""
		self.dias_erp = dias or dias_del_erp()
		cuerpo = json.dumps({"message": {"activa": True, "dias": self.dias_erp}})
		self.contexto.route(
			"**/*agenda.horarios*",
			lambda r: r.fulfill(body=cuerpo, content_type="application/json", headers={"access-control-allow-origin": "*"}),
		)
		self.contexto.route("**/lead.js*", lambda r: r.fulfill(body=LEAD_JS, content_type="text/javascript"))
		return self.dias_erp

	def abrir_con_agenda(self, camino: str = "/planes/?utm_source=meta&utm_campaign=meta-dic&prueba=1"):
		"""Abre la página con el reloj de Playwright (para saltar el filtro de 3 s sin dormir) y espera a los horarios."""
		self.pagina.clock.install()
		self.abrir(camino)
		self.pagina.wait_for_selector("#agenda .ag-dia:not([disabled])", timeout=8000)

	def elegir_primer_horario(self) -> dict:
		"""Clic real en el primer día libre y su primera hora. Devuelve lo que el visitante eligió y lo que ve."""
		p = self.pagina
		dia = p.locator("#agenda .ag-dia:not([disabled])").first
		numero = int(dia.inner_text())
		dia.click()
		hora = p.locator("#agenda .ag-hora").first
		texto_hora = hora.inner_text()
		hora.click()
		visto = p.locator("#agenda .ag-res strong").text_content()  # sin la mayúscula que pone el CSS
		return {"dia": numero, "hora": texto_hora, "texto": visto}

	def llenar_datos(self, plan: str = "Univia Smart", con_espacios: bool = True, mensaje: str = ""):
		p = self.pagina
		pad = (lambda s: f"  {s}  ") if con_espacios else (lambda s: s)
		p.fill("#f-nombre", pad(NOMBRE))
		p.fill("#f-empresa", pad(EMPRESA))
		p.fill("#f-tel", pad(CELULAR))
		p.fill("#f-correo", pad(CORREO))
		p.select_option("#f-plan", plan)
		if mensaje:
			p.fill("#f-msg", mensaje)
		p.check("#f-consent")

	def enviar(self, via: str = "formulario"):
		"""Salta el filtro de 3 s con el reloj, pulsa el botón y espera a que el lead llegue al ERP falso."""
		p = self.pagina
		p.clock.fast_forward(3100)
		p.click(f"button[data-via='{via}']")
		p.wait_for_function("() => window.__leads.length > 0", timeout=5000)
		p.clock.run_for(100)  # el ERP falso contesta tras 50 ms

	def leads(self) -> list:
		return self.pagina.evaluate("window.__leads")
