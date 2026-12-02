"""H-89 · lead sin cita, plan One y borrador al recargar (univia-landing#89 · RN-5 · CU-3, CU-5).

Escenarios: solicitud_sin_agenda.feature «el lead llega sin cita ni fecha preferida», «la empresa grande pide la
misma demo marcada como One», «lo escrito no se pierde si recarga la página», «la solicitud sin cita llega sin fecha»
y «el borrador ayuda sin guardar el consentimiento» (repo privado univia-landing-specs). Historia de solo pruebas:
describen lo que el sitio ya hace. El ERP está simulado con `route` (`erp_simulado.py`, ADR 0007): ningún lead real.

Cómo se llega a un envío «sin cita» (averiguado en `agenda.js`): el formulario (`#paso2`) está oculto hasta que el
visitante resuelve el paso 1 de la agenda. Solo hay dos formas de mostrarlo: elegir día y hora, o pulsar «Prefiero que
me contacten para coordinar» (`listo = true`, `sinFecha = true`). «Cambiar» vuelve a ocultarlo (`listo = false`).
Por eso «no tocar la agenda» no existe como camino con clics: el visitante que quiere dejar sus datos pulsa «Prefiero…».
Con el ERP caído o la agenda inactiva el calendario sigue (con horas de respaldo, H-86b); sin `lead.js` no hay
formulario. «Cambiar» sin elegir otra hora solo llega al envío pasando después por «Prefiero…» (criterio 5).
Con `?prueba=1`. Los 3 s del filtro anti-bot se saltan con `page.clock`.
"""

import re
import unittest

from tests.navegador.erp_simulado import CELULAR, CORREO, EMPRESA, NOMBRE, PruebaConErpSimulado

CAMINO = "/planes/?utm_source=meta&utm_campaign=meta-dic&prueba=1"
CODIGO = re.compile(r"^UT-[2-9A-HJ-KM-NP-Z]{4}$")
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")
PREFIERO = "Prefiero que me contacten para coordinar"
CAMPOS_BORRADOR = ["nombre", "empresa", "telefono", "correo", "ciudad", "plan", "mensaje"]
# datos con espacios sobrantes: el borrador los guarda tal cual; el lead los recorta (el correo no: el navegador
# ya recorta los `input type=email` al asignarlos, así que su espacio no llega al sitio)
BORRADOR = {
	"#f-nombre": "  Persona de Prueba  ", "#f-empresa": "  Empresa de Prueba SA  ", "#f-tel": " 0999999999 ",
	"#f-correo": "prueba@example.com", "#f-ciudad": "  Quito ", "#f-msg": "  Quiero ordenar mi inventario  ",
}
CAMPO_DE_BORRADOR = {"nombre": "#f-nombre", "empresa": "#f-empresa", "telefono": "#f-tel", "correo": "#f-correo",
                     "ciudad": "#f-ciudad", "plan": "#f-plan", "mensaje": "#f-msg"}


class PruebaSinCita(PruebaConErpSimulado):
	def preparar(self, camino: str = CAMINO):
		"""ERP simulado y página abierta con la agenda lista (todavía sin tocarla)."""
		self.erp()
		self.abrir_con_agenda(camino)

	def prefiero(self):
		"""Clic real en «Prefiero que me contacten para coordinar» y espera a que aparezca el formulario."""
		self.pagina.get_by_role("button", name=PREFIERO).click()
		self.pagina.wait_for_selector("#paso2", state="visible")

	def enviar_sin_cita(self, via: str = "formulario", **datos):
		self.preparar()
		self.prefiero()
		self.llenar_datos(**datos)
		self.enviar(via)
		return self.leads()[0]

	def esperar_confirmacion(self):
		self.pagina.wait_for_function("() => document.getElementById('result-text').textContent.includes('recibimos')", timeout=5000)
		return self.pagina.inner_text("#result-text")

	def borrador(self):
		return self.pagina.evaluate("localStorage.getItem('univia-borrador')")

	def valor_de(self, campo: str) -> str:
		return self.pagina.input_value(CAMPO_DE_BORRADOR[campo])

	def escribir_borrador(self, plan: str = "Univia Next"):
		"""Con el formulario visible (vía «Prefiero…»), escribe los siete datos del borrador y marca el consentimiento."""
		for selector, texto in BORRADOR.items():
			self.pagina.fill(selector, texto)
		self.pagina.select_option("#f-plan", plan)
		self.pagina.check("#f-consent")

	def recargar(self):
		self.pagina.reload(wait_until="domcontentloaded")
		self.pagina.wait_for_selector("#agenda .ag-dia:not([disabled])", timeout=8000)


class TestLeadSinCita(PruebaSinCita):
	# RN-5 · H-89 criterio 1 · solicitud_sin_agenda.feature «el lead llega sin cita ni fecha preferida»
	def test_lead_sin_cita_ni_fecha_con_via_codigo_y_consentimiento(self):
		self.preparar()
		self.assertFalse(self.pagina.locator("#paso2").is_visible(), "El formulario no debe verse antes de resolver el paso 1")
		self.prefiero()
		self.llenar_datos()
		self.enviar("formulario")
		self.assertEqual(len(self.leads()), 1, "Debe llegar un solo lead")
		lead = self.leads()[0]
		self.assertEqual(lead["cita"], "")
		self.assertEqual(lead["fecha_demo"], "")
		self.assertEqual(lead["via"], "formulario")
		self.assertRegex(lead["codigo"], CODIGO)
		self.assertRegex(lead["consentimiento"], ISO)

	# RN-5 · H-89 criterio 2 · solicitud_sin_agenda.feature «el lead llega sin cita…» (origen y plan)
	def test_origen_de_prueba_con_pagina_fuente_campana_y_plan_elegido(self):
		lead = self.enviar_sin_cita(plan="Univia Next")
		self.assertTrue(lead["origen"].startswith("PRUEBA · "), lead["origen"])
		self.assertIn("planes", lead["origen"])
		self.assertIn("source=meta", lead["origen"])
		self.assertIn("campaign=meta-dic", lead["origen"])
		self.assertEqual(lead["plan"], "Univia Next")

	# RN-5 · H-89 criterio 3 · solicitud_sin_agenda.feature «el lead llega sin cita…» (último paso)
	def test_confirmacion_sin_reserva_con_el_codigo_del_lead_y_botones_activos(self):
		lead = self.enviar_sin_cita()
		texto = self.esperar_confirmacion()
		self.assertIn(f"recibimos tu solicitud {lead['codigo']}", texto)
		self.assertIn("Te escribimos por WhatsApp o correo para coordinar tu demo", texto)
		self.assertNotIn("reservada", texto)
		self.assertEqual(self.pagina.locator("form#lead button[type=submit]:disabled").count(), 0, "Los botones siguen desactivados")


class TestPrefieroQueMeContacten(PruebaSinCita):
	# RN-5 · H-89 criterio 4 · solicitud_sin_agenda.feature «la solicitud sin cita llega sin fecha»
	def test_resumen_lead_sin_fecha_y_mensaje_de_whatsapp_para_coordinar(self):
		self.preparar()
		self.prefiero()
		self.assertEqual(self.pagina.locator("#agenda .ag-res strong").text_content(), "La coordinamos contigo")
		self.llenar_datos()
		self.enviar("formulario")
		lead = self.leads()[0]
		self.assertEqual(lead["cita"], "")
		self.assertEqual(lead["fecha_demo"], "")
		mensaje = self.pagina.text_content("#result-msg")
		self.assertIn("Quiero coordinarla con ustedes", mensaje)
		self.assertIn(f"Solicitud {lead['codigo']}", mensaje)
		self.assertNotRegex(mensaje, r"\d{4}-\d{2}-\d{2}", "El mensaje lleva una fecha aunque no hay cita")


class TestCambiarSinElegirOtra(PruebaSinCita):
	# RN-5 · H-89 criterio 5 · solicitud_sin_agenda.feature «la solicitud sin cita llega sin fecha»
	def test_cambiar_no_deja_la_hora_anterior_en_el_lead(self):
		self.preparar()
		self.elegir_primer_horario()
		self.pagina.wait_for_selector("#paso2", state="visible")
		self.pagina.click("#agenda .mini")  # «Cambiar»
		self.assertFalse(self.pagina.locator("#paso2").is_visible(), "«Cambiar» vuelve al paso 1: el formulario se oculta")
		self.assertIsNone(self.pagina.evaluate("window.__agenda.valor()"), "La hora anterior sigue elegida tras «Cambiar»")
		self.prefiero()  # única forma de volver a ver el formulario sin elegir otra hora
		self.llenar_datos()
		self.enviar("formulario")
		lead = self.leads()[0]
		self.assertEqual(lead["cita"], "")
		self.assertEqual(lead["fecha_demo"], "")
		self.assertIn("Quiero coordinarla con ustedes", self.pagina.text_content("#result-msg"))


class TestPlanOne(PruebaSinCita):
	# RN-5 · H-89 criterio 6 · solicitud_sin_agenda.feature «la empresa grande pide la misma demo marcada como One»
	def test_selector_one_sin_cita_lleva_el_plan_y_datos_sin_espacios(self):
		lead = self.enviar_sin_cita(plan="Univia One", con_espacios=True)
		self.assertEqual(lead["plan"], "Univia One")
		self.assertEqual(lead["cita"], "")
		self.assertEqual(
			(lead["nombre"], lead["empresa"], lead["telefono"], lead["correo"]), (NOMBRE, EMPRESA, CELULAR, CORREO))

	# RN-5 · H-89 criterio 6 · el mismo plan con horario elegido
	def test_selector_one_con_horario_lleva_el_plan_y_la_cita(self):
		self.preparar()
		self.elegir_primer_horario()
		self.llenar_datos(plan="Univia One", con_espacios=True)
		self.enviar("formulario")
		lead = self.leads()[0]
		self.assertEqual(lead["plan"], "Univia One")
		self.assertTrue(lead["cita"], "Con horario elegido el lead lleva cita")
		self.assertEqual(
			(lead["nombre"], lead["empresa"], lead["telefono"], lead["correo"]), (NOMBRE, EMPRESA, CELULAR, CORREO))

	# RN-5 · H-89 criterio 7 · solicitud_sin_agenda.feature «la empresa grande…» (camino por la tarjeta)
	def test_boton_de_la_tarjeta_one_elige_el_plan_y_el_lead_lo_lleva(self):
		self.erp()
		self.abrir_con_agenda("/planes/?utm_source=meta&utm_campaign=meta-dic&prueba=1")
		self.pagina.wait_for_selector("#plans .plan")
		self.pagina.locator("#plans .plan", has=self.pagina.get_by_role("heading", name="Univia One")).locator("a.btn").click()
		self.assertEqual(self.pagina.input_value("#f-plan"), "Univia One")
		self.prefiero()
		for selector, texto in (("#f-nombre", NOMBRE), ("#f-empresa", EMPRESA), ("#f-tel", CELULAR), ("#f-correo", CORREO)):
			self.pagina.fill(selector, texto)
		self.pagina.check("#f-consent")  # el plan no se toca: viene de la tarjeta
		self.enviar("formulario")
		self.assertEqual(self.leads()[0]["plan"], "Univia One")

	# RN-5 · H-89 criterio 7 · cada tarjeta deja su propio plan en el selector
	def test_boton_de_cada_tarjeta_elige_su_plan(self):
		self.erp()
		self.abrir_con_agenda()
		self.pagina.wait_for_selector("#plans .plan")
		for plan in ("Univia Start", "Univia Smart", "Univia Next", "Univia One"):
			with self.subTest(plan=plan):
				self.pagina.locator("#plans .plan", has=self.pagina.get_by_role("heading", name=plan)).locator("a.btn").click()
				self.assertEqual(self.pagina.input_value("#f-plan"), plan)

	# RN-1 · H-38 · H-89 criterio 8 · solicitud_sin_agenda.feature «la empresa grande…» · no mira la redacción, solo que no prometa
	def test_mensaje_de_whatsapp_de_one_nombra_el_plan_sin_precio_descuento_ni_plazo(self):
		lead = self.enviar_sin_cita(via="wa", plan="Univia One")
		mensaje = self.pagina.text_content("#result-msg")
		self.assertIn("Univia One", mensaje)
		self.assertIn("Plan de interés: Univia One", mensaje)
		promesas = re.compile(r"[$€]|\d+\s?%|\busd\b|precio|descuento|gratis|sin costo|plazo|\bdías?\b|semanas?|garant|\bhoras?\b|\biva\b", re.I)
		self.assertIsNone(promesas.search(mensaje), f"El mensaje de One promete precio, descuento o plazo: {mensaje!r}")
		self.assertEqual(lead["plan"], "Univia One")

	# RN-1 · H-38 · H-89 criterio 8 · la confirmación en pantalla de One tampoco promete
	def test_confirmacion_de_one_no_promete_precio_descuento_ni_plazo(self):
		self.enviar_sin_cita(plan="Univia One")
		texto = self.esperar_confirmacion()
		promesas = re.compile(r"[$€]|\d+\s?%|\busd\b|precio|descuento|gratis|sin costo|plazo|\bdías?\b|semanas?|garant|\bhoras?\b|\biva\b", re.I)
		self.assertIsNone(promesas.search(texto), f"La confirmación de One promete algo: {texto!r}")


class TestBorrador(PruebaSinCita):
	# RN-5 · H-89 criterio 9 · solicitud_sin_agenda.feature «lo escrito no se pierde si recarga la página»
	def test_al_recargar_cada_campo_recupera_lo_escrito_tal_cual(self):
		self.preparar()
		self.prefiero()
		self.escribir_borrador("Univia Next")
		self.recargar()
		for selector, texto in BORRADOR.items():
			self.assertEqual(self.pagina.input_value(selector), texto, f"{selector} no recuperó lo escrito")
		self.assertEqual(self.pagina.input_value("#f-plan"), "Univia Next")
		guardado = self.pagina.evaluate("JSON.parse(localStorage.getItem('univia-borrador'))")
		self.assertEqual(sorted(guardado), sorted(CAMPOS_BORRADOR), "El borrador debe tener esos siete datos y ningún otro")
		for campo in CAMPOS_BORRADOR:
			if campo != "plan":
				self.assertEqual(guardado[campo], BORRADOR[CAMPO_DE_BORRADOR[campo]])
		self.assertEqual(guardado["plan"], "Univia Next")

	# RN-5 · H-89 criterio 10 · solicitud_sin_agenda.feature «lo escrito no se pierde…» («al enviarse con éxito el borrador se borra»)
	def test_tras_el_exito_del_erp_el_borrador_se_borra_y_el_formulario_queda_vacio(self):
		self.preparar()
		self.prefiero()
		self.escribir_borrador("Univia Next")
		self.assertIsNotNone(self.borrador(), "Antes de enviar debe haber borrador")
		self.enviar("formulario")
		self.esperar_confirmacion()
		self.assertIsNone(self.borrador(), "El borrador sigue tras el éxito del ERP")
		self.recargar()
		for campo in ("nombre", "empresa", "telefono", "correo", "ciudad", "mensaje"):
			self.assertEqual(self.valor_de(campo), "", f"{campo} no quedó vacío")
		self.assertEqual(self.valor_de("plan"), "Aún no lo sé")

	# RN-5 · H-89 criterio 11 · el ERP rechaza: lo escrito sigue ahí tras recargar
	def test_si_el_erp_rechaza_el_borrador_sigue_tras_recargar(self):
		self.preparar()
		self.prefiero()
		self.escribir_borrador("Univia Next")
		self.cambiar_erp(respuesta={"ok": False, "error": "El celular no es válido."})
		self.enviar("formulario")
		self.pagina.wait_for_function("() => document.getElementById('result-text').textContent.includes('No pudimos')", timeout=5000)
		self.assertIsNotNone(self.borrador(), "El rechazo del ERP borró el borrador")
		self.recargar()
		for selector, texto in BORRADOR.items():
			self.assertEqual(self.pagina.input_value(selector), texto)
		self.assertEqual(self.pagina.input_value("#f-plan"), "Univia Next")

	# RN-5 · H-89 criterio 11 · el ERP no responde (a los 12 s el sitio ofrece el respaldo)
	def test_si_el_erp_no_responde_el_borrador_sigue_tras_recargar(self):
		self.preparar()
		self.prefiero()
		self.escribir_borrador("Univia Next")
		self.cambiar_erp(silencio=True)
		self.enviar("formulario")
		self.pagina.clock.run_for(12100)
		self.pagina.wait_for_function("() => document.getElementById('result-text').textContent.includes('No pudimos')", timeout=5000)
		self.assertIsNotNone(self.borrador(), "La falta de respuesta del ERP borró el borrador")
		self.recargar()
		for selector, texto in BORRADOR.items():
			self.assertEqual(self.pagina.input_value(selector), texto)

	# RN-5 · H-89 criterio 12 · «el borrador ayuda sin guardar el consentimiento» (comportamiento de hoy, fijado a propósito:
	# el consentimiento se da en cada envío y la cita puede ocuparse; Joffre, parada 1 de H-89)
	def test_al_recargar_el_consentimiento_queda_sin_marcar_y_la_cita_no_se_restaura(self):
		self.preparar()
		self.elegir_primer_horario()
		self.escribir_borrador("Univia Next")
		self.assertTrue(self.pagina.is_checked("#f-consent"))
		self.assertIsNotNone(self.pagina.evaluate("window.__agenda.valor()"), "Antes de recargar la cita está elegida")
		self.recargar()
		self.assertEqual(self.pagina.input_value("#f-nombre"), BORRADOR["#f-nombre"], "Lo escrito sí se restaura")
		self.assertFalse(self.pagina.is_checked("#f-consent"), "El consentimiento se restauró")
		self.assertIsNone(self.pagina.evaluate("window.__agenda.valor()"), "La cita elegida se restauró")
		self.assertFalse(self.pagina.locator("#paso2").is_visible(), "Debe volver al paso 1 de la agenda")
		self.assertNotIn("consent", self.pagina.evaluate("localStorage.getItem('univia-borrador')"), "El borrador guarda el consentimiento")


class TestAlmacenamientoBloqueado(PruebaSinCita):
	# RN-5 · H-89 criterio 13 · «el borrador ayuda sin guardar el consentimiento» (último paso: sin almacenamiento local)
	def test_con_localstorage_bloqueado_el_formulario_envia_el_lead_sin_error(self):
		errores = []
		self.pagina.on("pageerror", lambda e: errores.append(str(e)))
		self.pagina.add_init_script(
			"Object.defineProperty(window, 'localStorage', {configurable: true, get() { throw new DOMException('bloqueado', 'SecurityError'); }});"
		)
		self.preparar()
		self.assertEqual(self.pagina.evaluate("(() => { try { localStorage.getItem('x'); return 'abierto'; } catch (e) { return 'bloqueado'; } })()"),
		                 "bloqueado", "El bloqueo de la prueba no se aplicó")
		self.prefiero()
		self.llenar_datos()
		self.enviar("formulario")
		lead = self.leads()[0]
		self.assertEqual(lead["nombre"], NOMBRE)
		self.assertEqual(lead["cita"], "")
		texto = self.esperar_confirmacion()
		self.assertIn("recibimos tu solicitud", texto)
		self.assertEqual(errores, [], f"Errores de la página con localStorage bloqueado: {errores}")


if __name__ == "__main__":
	unittest.main()
