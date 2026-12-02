"""H-86b · caminos alternos del lead de la agenda (univia-landing#86, criterios 6 a 11 · RN-1, RN-5 · CU-1).

Escenarios: agendar_demo.feature «el horario se ocupó entre que lo eligió y envió», «el ERP no responde con
horarios», «el lead no llega al ERP», «el CRM rechaza un dato y el visitante entiende qué corregir» y whatsapp.feature
«el mensaje inicial lleva la etiqueta de origen» (excepción del formulario, ADR 0004). Repo privado
univia-landing-specs. Historia de solo pruebas: describen lo que el sitio ya hace. El ERP está simulado con `route`
(ayudante `erp_simulado.py`, ADR 0007): ningún lead real. La agenda se usa con clics reales.

A mano en QA (no se prueba contra el ERP real): que el error de horario ocupado del `lead.js` real contenga «horario».
"""

import re
import unittest
from datetime import datetime
from urllib.parse import parse_qs, unquote, urlsplit

from tests.navegador.erp_simulado import CELULAR, CORREO, EMPRESA, NOMBRE, PruebaConErpSimulado, dias_del_erp
from tests.navegador.test_agenda_aviso import numero_de_contacto

OCUPADO = "Ese horario se acaba de ocupar. Guardamos tu solicitud y te contactamos para coordinar otra hora"
ERROR_HORARIO = {"ok": False, "error": "El horario seleccionado ya no está disponible."}
HORAS_DE_RESPALDO = ["09:00", "10:00", "11:00", "14:00", "15:00", "16:00"]
TECNICOS = ("sin respuesta", "TypeError", "AbortError", "SyntaxError", "Failed to fetch", "lead.js", "undefined")
HOY_FIJO = datetime(2026, 12, 1, 10, 0, 0)  # antes del feriado 2026-12-25 (BLOQUEADOS de agenda.js)


class PruebaDeCaminos(PruebaConErpSimulado):
	def preparar(self, camino="/planes/?utm_source=meta&utm_campaign=meta-dic&prueba=1", **abrir):
		"""Abre, elige el primer horario con clics y llena el formulario. Devuelve lo que el visitante eligió."""
		self.abrir_con_agenda(camino, **abrir)
		elegido = self.elegir_primer_horario()
		self.llenar_datos()
		return elegido

	def texto(self) -> str:
		return self.pagina.inner_text("#result-text")

	def botones_desactivados(self) -> int:
		return self.pagina.locator("form#lead button[type=submit]:disabled").count()

	def horas_ofrecidas(self) -> list:
		return [h.strip() for h in self.pagina.locator("#agenda .ag-hora").all_inner_texts()]


class TestHorarioOcupado(PruebaDeCaminos):
	# H-86b criterio 6 · agendar_demo.feature «el horario se ocupó entre que lo eligió y envió»
	def test_reenvia_sin_cita_conservando_todo_avisa_y_no_convierte(self):
		self.erp()
		elegido = self.preparar()
		self.cambiar_erp(secuencia=[ERROR_HORARIO, {"ok": True}])
		self.pulsar_enviar("formulario")
		self.esperar(lambda: len(self.leads()) >= 1, motivo="el primer lead no llegó")
		self.pagina.clock.run_for(100)
		self.esperar(lambda: len(self.leads()) == 2, motivo="el lead no se reenvió")
		self.esperar(lambda: self.peticiones_horarios == 2, motivo="la agenda no volvió a pedir horarios")
		self.pagina.clock.run_for(100)
		primero, reenvio = self.leads()
		self.assertRegex(primero["cita"], r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:00$", "El primer envío debía llevar cita")
		self.assertEqual(reenvio["cita"], "", "El reenvío debe ir sin cita")
		for campo in ("codigo", "plan", "origen", "fecha_demo", "nombre", "empresa", "telefono", "correo", "via", "consentimiento", "mensaje"):
			self.assertEqual(reenvio[campo], primero[campo], f"El reenvío cambió «{campo}»")
		self.assertEqual(reenvio["fecha_demo"], primero["cita"])
		self.assertIn(OCUPADO, self.texto())
		self.assertNotIn("quedó reservada", self.texto())
		self.assertEqual(self.pagina.evaluate("window.__citas"), [], "No debe emitirse univia:cita (conversión Schedule)")
		self.assertEqual(self.peticiones_horarios, 2, "La agenda pide horarios al abrir y otra vez tras el rechazo")
		self.assertEqual(self.botones_desactivados(), 0)
		self.assertIn(elegido["texto"].split(",")[0], self.pagina.inner_text("#agenda").lower(), "La agenda debe seguir mostrando lo elegido")

	# H-86b criterio 6 (control) · una cita aceptada sí emite univia:cita: valida el detector de arriba
	def test_control_una_cita_reservada_si_emite_univia_cita(self):
		self.erp()
		self.preparar()
		self.enviar("formulario")
		self.pagina.wait_for_function("() => document.getElementById('result-text').textContent.includes('reservada')", timeout=5000)
		self.assertEqual(len(self.pagina.evaluate("window.__citas")), 1)
		self.assertEqual(self.peticiones_horarios, 1, "Sin rechazo no hay segunda petición de horarios")

	# H-86b criterio 6 (borde) · un rechazo que no habla del horario no se reenvía sin cita
	def test_un_rechazo_ajeno_al_horario_no_reenvia(self):
		self.erp()
		self.preparar()
		self.cambiar_erp(respuesta={"ok": False, "error": "El celular no es válido."})
		self.enviar("formulario")
		self.pagina.clock.run_for(100)
		self.assertEqual(len(self.leads()), 1, "Un error de celular no debe reenviar el lead")
		self.assertEqual(self.peticiones_horarios, 1)


class TestHorarioOcupadoYCambiar(PruebaDeCaminos):
	def _enviar_con_horario_ocupado(self, secuencia):
		self.erp(dias_del_erp(2, ("10:00", "15:00")))
		elegido = self.preparar()
		primer_dia = sorted(self.dias_erp)[0]
		self.dias_erp = {**self.dias_erp, primer_dia: ["15:00"]}  # la próxima respuesta ya no trae las 10:00
		self.cambiar_erp(secuencia=secuencia)
		self.pulsar_enviar("formulario")
		self.esperar(lambda: len(self.leads()) >= 1, motivo="el primer lead no llegó")
		self.pagina.clock.run_for(100)
		self.esperar(lambda: self.peticiones_horarios == 2, motivo="la agenda no volvió a pedir horarios")
		self.pagina.clock.run_for(100)
		return elegido

	# H-86b criterio 7 · agendar_demo.feature «el horario se ocupó…» («la agenda vuelve a pedir horarios»)
	def test_cambiar_ya_no_ofrece_la_hora_ocupada(self):
		elegido = self._enviar_con_horario_ocupado([ERROR_HORARIO, {"ok": True}])
		self.assertEqual(elegido["hora"], "10:00")
		self.pagina.click("#agenda .mini")  # «Cambiar»
		self.pagina.wait_for_selector("#agenda .ag-hora", timeout=3000)
		self.assertEqual(self.horas_ofrecidas(), ["15:00"], "Cambiar no debe ofrecer la hora que se ocupó")

	# H-86b criterio 7 · si el reenvío también falla, pasa al respaldo en vez de quedarse en «Enviando…»
	def test_si_el_reenvio_tambien_falla_pasa_al_respaldo(self):
		self._enviar_con_horario_ocupado([ERROR_HORARIO, {"ok": False, "error": "sin respuesta"}])
		texto = self.texto()
		self.assertNotIn("Enviando", texto)
		self.assertIn("No pudimos enviar tu solicitud", texto)
		self.assertTrue(self.pagina.is_visible("#result-msg"), "Falta el mensaje listo para WhatsApp")
		self.assertTrue(self.pagina.is_visible("#copy-msg"))
		self.assertEqual(self.botones_desactivados(), 0, "Los botones siguen desactivados")
		self.assertEqual(len(self.leads()), 2)
		# mismo respaldo completo que el criterio 9 (revisor): enlace a WhatsApp con el mensaje y sin texto técnico
		enlace = self.pagina.locator("#result-wa")
		self.assertTrue(enlace.is_visible(), "Falta el enlace a WhatsApp")
		url = urlsplit(enlace.get_attribute("href"))
		self.assertEqual((url.netloc, url.path), ("wa.me", f"/{numero_de_contacto()}"))
		self.assertEqual(parse_qs(url.query)["text"][0], self.pagina.text_content("#result-msg"))
		pantalla = self.pagina.inner_text("body")
		for tecnico in TECNICOS:
			self.assertNotIn(tecnico, pantalla, f"Error técnico a la vista: {tecnico}")


class TestErpSinHorarios(PruebaDeCaminos):
	def _fallo_de_horarios(self, modo):
		self.erp(horarios=modo)
		self.abrir_con_agenda(hora=HOY_FIJO, esperar_horarios=False)
		if modo == "colgado":
			self.pagina.clock.run_for(3600)  # vence ESPERA_ERP (3,5 s)
		self.pagina.wait_for_selector("#agenda .ag-dia:not([disabled])", timeout=8000)

	# H-86b criterio 8 · agendar_demo.feature «el ERP no responde con horarios»
	def test_respaldo_de_lunes_a_viernes_sin_feriado_ni_fin_de_semana(self):
		for modo in ("colgado", "corta", "inactiva"):
			with self.subTest(erp=modo):
				self.pagina = self.contexto.new_page()
				self._fallo_de_horarios(modo)
				p = self.pagina
				self.assertIn("Te confirmamos la cita por WhatsApp o correo", p.inner_text("#agenda"))
				dias = p.locator("#agenda .ag-dia").evaluate_all(
					"bs => bs.map(b => ({n: +b.textContent, etiqueta: b.getAttribute('aria-label'), off: b.disabled}))"
				)
				self.assertIn("diciembre", p.inner_text("#agenda").lower())
				libres = [d for d in dias if not d["off"]]
				self.assertTrue(libres, "No hay días elegibles en el respaldo")
				for d in dias:
					if d["etiqueta"].startswith(("sábado", "domingo")):
						self.assertTrue(d["off"], f"El fin de semana no debe ser elegible: {d}")
					if d["n"] == 25:
						self.assertTrue(d["off"], "El feriado 2026-12-25 no debe ser elegible")
					if d["n"] <= 1:
						self.assertTrue(d["off"], "Hoy no es elegible (anticipo de 1 día)")
				self.assertTrue(any(d["etiqueta"].startswith("lunes") for d in libres))
				self.assertTrue(any(d["etiqueta"].startswith("viernes") for d in libres))
				self.assertEqual({d["n"] for d in dias if d["n"] in (24, 28)} & {d["n"] for d in libres}, {24, 28}, "El 24 y el 28 sí son hábiles")
				self.elegir_primer_horario()
				self.assertEqual(self.horas_ofrecidas(), [], "Tras elegir la hora ya no se listan horas")
				p.close()

	# H-86b criterio 8 · el lead lleva fecha_demo pero cita vacía y el sitio no dice «reservada»
	def test_el_lead_lleva_fecha_preferida_sin_cita_y_no_dice_reservada(self):
		for modo in ("colgado", "corta", "inactiva"):
			with self.subTest(erp=modo):
				self.pagina = self.contexto.new_page()
				self._fallo_de_horarios(modo)
				p = self.pagina
				elegido = self.elegir_primer_horario()
				self.assertIn(elegido["hora"], HORAS_DE_RESPALDO)
				self.llenar_datos()
				self.enviar("formulario")
				p.wait_for_function("() => document.getElementById('result-text').textContent.includes('recibimos')", timeout=5000)
				lead = self.leads()[0]
				self.assertEqual(lead["cita"], "", "Con horarios de respaldo no se reserva cita")
				self.assertEqual(lead["fecha_demo"], f"2026-12-{elegido['dia']:02d} {elegido['hora']}:00")
				texto = self.texto()
				self.assertIn("WhatsApp o correo", texto)
				self.assertNotIn("quedó reservada", texto)
				self.assertNotIn("Demo reservada en el calendario", p.text_content("#result-msg"), "El mensaje dice reservada sin reserva")
				self.assertIn("Fecha que prefiero", p.text_content("#result-msg"))
				self.assertEqual(p.evaluate("window.__citas"), [], "Sin reserva no hay conversión")
				p.close()


class TestLeadQueNoLlega(PruebaDeCaminos):
	def _comprobar_respaldo(self, elegido):
		p = self.pagina
		self.assertIn("No pudimos enviar tu solicitud", self.texto())
		msg = p.text_content("#result-msg")
		codigo = re.search(r"Solicitud (UT-[2-9A-HJ-KM-NP-Z]{4})", msg).group(1)  # el mismo que lleva el lead, si salió
		if self.leads():
			self.assertEqual(self.leads()[0]["codigo"], codigo)
		self.assertTrue(p.is_visible("#result-msg"), "El mensaje listo no se ve")
		for parte in (elegido["texto"], f"Nombre: {NOMBRE}", f"Empresa: {EMPRESA}", f"Celular: {CELULAR}", f"Correo: {CORREO}", "Plan de interés: Univia Smart"):
			self.assertIn(parte, msg)
		self.assertTrue(p.is_visible("#copy-msg"), "Falta el botón copiar")
		enlace = p.locator("#result-wa")
		self.assertTrue(enlace.is_visible(), "Falta el enlace a WhatsApp")
		url = urlsplit(enlace.get_attribute("href"))
		self.assertEqual((url.netloc, url.path), ("wa.me", f"/{numero_de_contacto()}"))
		self.assertEqual(parse_qs(url.query)["text"][0], msg, "El enlace de WhatsApp lleva otro texto que el mensaje listo")
		self.assertEqual(self.botones_desactivados(), 0, "Los botones siguen desactivados")
		pantalla = p.inner_text("body")
		for tecnico in TECNICOS:
			self.assertNotIn(tecnico, pantalla, f"Error técnico a la vista: {tecnico}")

	# H-86b criterio 9 · agendar_demo.feature «el lead no llega al ERP»
	def test_sin_respuesta_en_12_s_ofrece_el_respaldo_sin_error_tecnico(self):
		self.erp()
		elegido = self.preparar()
		self.cambiar_erp(silencio=True)
		self.pulsar_enviar("formulario")
		self.esperar(lambda: len(self.leads()) == 1, motivo="el lead no salió")
		self.pagina.clock.run_for(11900)
		self.assertIn("Enviando tu solicitud", self.texto(), "Antes de los 12 s sigue esperando")
		self.assertEqual(self.botones_desactivados(), 2, "Mientras espera los botones van desactivados")
		self.pagina.clock.run_for(200)
		self._comprobar_respaldo(elegido)

	def test_sin_univialeads_ofrece_el_respaldo_sin_error_tecnico(self):
		self.erp()
		elegido = self.preparar()
		self.pagina.evaluate("delete window.UniviaLeads")
		self.pulsar_enviar("formulario")
		self.pagina.wait_for_function("() => document.getElementById('result-text').textContent.includes('No pudimos')", timeout=3000)
		self.assertEqual(self.leads(), [], "Sin UniviaLeads no sale ningún lead")
		self._comprobar_respaldo(elegido)

	def test_enviar_que_rechaza_con_typeerror_ofrece_el_respaldo_sin_error_tecnico(self):
		self.erp()
		elegido = self.preparar()
		self.cambiar_erp(respuesta={"ok": False, "error": "TypeError: Failed to fetch"})
		self.enviar("formulario")
		self.pagina.clock.run_for(100)
		self._comprobar_respaldo(elegido)


class TestErrorLegibleDelCrm(PruebaDeCaminos):
	MENSAJE = "El celular no es válido: escribe 10 dígitos."

	# H-86b criterio 10 · agendar_demo.feature «el CRM rechaza un dato y el visitante entiende qué corregir»
	def test_muestra_el_mensaje_del_crm_junto_al_respaldo_y_conserva_lo_escrito(self):
		self.erp()
		self.preparar()
		self.cambiar_erp(respuesta={"ok": False, "error": self.MENSAJE})
		self.enviar("formulario")
		self.pagina.clock.run_for(100)
		texto = self.texto()
		self.assertIn(self.MENSAJE, texto)
		self.assertIn("Corrígelo y vuelve a enviarla", texto)
		self.assertTrue(self.pagina.is_visible("#result-wa"), "Falta el respaldo de WhatsApp")
		self.assertTrue(self.pagina.is_visible("#result-msg"))
		pantalla = self.pagina.inner_text("body")
		for tecnico in TECNICOS:
			self.assertNotIn(tecnico, pantalla)
		self.assertEqual(self.botones_desactivados(), 0)
		# conserva lo que escribió
		p = self.pagina
		self.assertEqual(
			[p.input_value(c) for c in ("#f-nombre", "#f-empresa", "#f-tel", "#f-correo")],
			[f"  {NOMBRE}  ", f"  {EMPRESA}  ", f"  {CELULAR}  ", CORREO],  # el campo de correo recorta los espacios solo
		)
		self.assertTrue(p.is_checked("#f-consent"))
		self.assertIsNotNone(p.evaluate("localStorage.getItem('univia-borrador')"), "El borrador no debe borrarse")

	# H-86b criterio 10 · «corrígelo y reenvíalo»: tras corregir, el reenvío funciona
	def test_tras_corregir_se_puede_reenviar(self):
		self.erp()
		self.preparar()
		self.cambiar_erp(respuesta={"ok": False, "error": self.MENSAJE})
		self.enviar("formulario")
		self.pagina.clock.run_for(100)
		self.cambiar_erp(respuesta={"ok": True})
		self.pagina.fill("#f-tel", "0988888888")
		self.pagina.click("button[data-via='formulario']")
		self.esperar(lambda: len(self.leads()) == 2, motivo="el reenvío no llegó")
		self.pagina.clock.run_for(100)
		self.assertEqual(self.leads()[1]["telefono"], "0988888888")
		self.assertIn("recibimos tu solicitud", self.texto())
		self.assertNotIn(self.MENSAJE, self.texto())


class TestSalidaPorWhatsApp(PruebaDeCaminos):
	# H-86b criterio 11 · agendar_demo.feature «el lead no llega al ERP» (salida por WhatsApp) y whatsapp.feature (ADR 0004)
	def test_envia_el_lead_abre_wa_me_con_el_codigo_y_sin_doble_ref(self):
		self.erp()
		self.preparar("/planes/?utm_source=meta&utm_campaign=meta-dic")  # sin ?prueba=1: sí intenta abrir WhatsApp
		self.assertFalse(self.pagina.evaluate("sessionStorage.getItem('univia-prueba')"), "Esta prueba corre sin modo prueba")
		self.enviar("wa")
		lead = self.leads()[0]
		self.assertEqual(lead["via"], "wa")
		self.assertFalse(lead["origen"].startswith("PRUEBA"))
		# control positivo: el detector de WhatsApp (externas del servidor de pruebas) sí ve la salida
		self.esperar(lambda: any("wa.me" in u for u in self.externas), 3000, "No se abrió wa.me: ¿el detector de externas ve las ventanas nuevas?")
		self.pagina.wait_for_timeout(500)  # por si hubiera una segunda apertura
		hacia_wa = [u for u in self.externas if urlsplit(u).netloc == "wa.me"]
		self.assertTrue(hacia_wa)
		for u in hacia_wa:
			partes = urlsplit(u)
			self.assertEqual(partes.path, f"/{numero_de_contacto()}")
			texto = unquote(parse_qs(partes.query)["text"][0])
			self.assertIn(f"Solicitud {lead['codigo']}", texto)
			self.assertNotIn("[ref:", texto, "El mensaje del formulario no lleva etiqueta de origen (ya va en el lead)")

	# H-86b criterio 11 · HALLAZGO: `window.open(url, '_blank', 'noopener')` devuelve siempre null, así que el sitio cree que
	# el navegador bloqueó la ventana y abre una segunda con un enlace temporal: WhatsApp se abre dos veces. Es un fallo
	# del sitio (landing.js, submit del formulario): no se arregla aquí. Esperada-roja hasta que Joffre decida el arreglo.
	@unittest.expectedFailure
	def test_whatsapp_se_abre_una_sola_vez(self):
		self.erp()
		self.preparar("/planes/")
		self.enviar("wa")
		self.esperar(lambda: any("wa.me" in u for u in self.externas), 3000, "No se abrió wa.me")
		self.pagina.wait_for_timeout(500)
		hacia_wa = [u for u in self.externas if urlsplit(u).netloc == "wa.me"]
		self.assertEqual(len(hacia_wa), 1, f"WhatsApp se abrió {len(hacia_wa)} veces")


if __name__ == "__main__":
	unittest.main()
