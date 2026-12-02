"""H-88 · validación de campos y protección contra bots del formulario (univia-landing#88 · RN-5 · CU-1).

Escenarios: agendar_demo.feature «el formulario señala qué corregir antes de enviar» y «un bot no genera leads»
(repo privado univia-landing-specs). Historia de solo pruebas: describen lo que `landing.js` hace hoy (`validar()` y
el `submit`: validar primero, filtrar después). El ERP está simulado (`erp_simulado.py`, ADR 0007): ningún lead real.
Si una prueba revela un fallo del sitio va con `expectedFailure` y su motivo; el arreglo es otra historia.

Con `?prueba=1`, salvo el criterio 10, que prueba la salida por WhatsApp sin modo prueba (la red externa la bloquea
`servidor.py` y `self.externas` anota lo que se intentó abrir). Los 3 s se manejan con `page.clock`, sin dormir.
"""

import unittest
from datetime import datetime

from tests.navegador.erp_simulado import CELULAR, CORREO, EMPRESA, NOMBRE, PruebaConErpSimulado

PLANES = "/planes/?prueba=1"
MSG_NOMBRE = "Escribe tu nombre"
MSG_EMPRESA = "Escribe el nombre de tu empresa"
MSG_TEL = "Escribe un número de 9 a 13 dígitos"
MSG_CORREO = "Revisa el correo: falta la @ o el dominio"
MSG_CONSENT = "Necesitamos tu autorización para poder atenderte"
BLOQUEO = "Recibimos tu solicitud."
CAMPOS = ("f-nombre", "f-empresa", "f-tel", "f-correo", "f-consent")
INICIO = datetime(2026, 12, 1, 10, 0, 0)


class PruebaDeFormulario(PruebaConErpSimulado):
	def abrir_formulario(self, camino: str = PLANES):
		"""ERP simulado + reloj de Playwright (para los 3 s) + página abierta, sin esperar la agenda."""
		self.erp()
		self.abrir_con_agenda(camino)
		self.elegir_primer_horario()  # el formulario (paso 2) aparece al elegir el horario

	def llenar(self, nombre=NOMBRE, empresa=EMPRESA, telefono=CELULAR, correo=CORREO, plan="Univia Smart",
	           ciudad="", mensaje="", consentimiento=True):
		p = self.pagina
		p.fill("#f-nombre", nombre)
		p.fill("#f-empresa", empresa)
		p.fill("#f-tel", telefono)
		p.fill("#f-correo", correo)
		p.fill("#f-ciudad", ciudad)
		p.select_option("#f-plan", plan)
		p.fill("#f-msg", mensaje)
		p.set_checked("#f-consent", consentimiento)

	def poner_trampa(self, valor: str = "http://spam.example"):
		"""El campo `.hp` está fuera de pantalla: se le da valor por script, sin tocar el CSS del sitio."""
		self.pagina.evaluate("v => { document.getElementById('f-web').value = v; }", valor)

	def error_de(self, id_campo: str) -> str:
		return self.pagina.evaluate(
			"id => document.getElementById(id).closest('.field').querySelector('.err').textContent", id_campo)

	def marcado_bad(self, id_campo: str) -> bool:
		return self.pagina.evaluate("id => document.getElementById(id).closest('.field').classList.contains('bad')", id_campo)

	def con_bad(self) -> list:
		return [c for c in CAMPOS if self.marcado_bad(c)]

	def con_error(self) -> list:
		return [c for c in CAMPOS if self.error_de(c)]

	def foco(self) -> str:
		return self.pagina.evaluate("document.activeElement && document.activeElement.id")

	def texto_resultado(self) -> str:
		return self.pagina.inner_text("#result-text")

	def resultado_visible(self) -> bool:
		return self.pagina.locator("#result").is_visible()

	def botones_desactivados(self) -> int:
		return self.pagina.locator("form#lead button[type=submit]:disabled").count()

	def borrador(self):
		return self.pagina.evaluate("localStorage.getItem('univia-borrador')")

	def hacia_whatsapp(self) -> list:
		return [u for u in self.externas if "wa.me" in u or "whatsapp" in u]

	def sin_lead(self, motivo: str = ""):
		self.assertEqual(self.leads(), [], f"No debía llegar ningún lead. {motivo}")
		self.assertEqual(self.externas, [], "No debía haber red externa")

	def enviar_sin_esperar(self, via: str = "formulario"):
		"""Pasados los 3 s, pulsa y deja correr un poco el reloj para que el ERP falso conteste (si hubiera lead)."""
		self.pulsar_enviar(via)
		self.pagina.clock.run_for(200)


class TestConsentimiento(PruebaDeFormulario):
	# criterio 1 · «el formulario señala qué corregir antes de enviar»
	def test_sin_consentimiento_no_hay_lead_marca_la_casilla_y_le_da_el_foco(self):
		self.abrir_formulario()
		self.llenar(consentimiento=False)
		self.enviar_sin_esperar()
		self.sin_lead()
		self.assertEqual(self.con_bad(), ["f-consent"])
		self.assertEqual(self.error_de("f-consent"), MSG_CONSENT)
		self.assertEqual(self.foco(), "f-consent", "El foco debe ir a la casilla")


class TestCelular(PruebaDeFormulario):
	# criterio 2 · RN-5 · «el formulario señala qué corregir antes de enviar»
	def test_celular_de_8_digitos_no_pasa_muestra_el_mensaje_y_toma_el_foco(self):
		self.abrir_formulario()
		self.llenar(telefono="12345678")
		self.enviar_sin_esperar()
		self.sin_lead()
		self.assertEqual(self.con_bad(), ["f-tel"])
		self.assertEqual(self.error_de("f-tel"), MSG_TEL)
		self.assertEqual(self.foco(), "f-tel")

	def test_celulares_de_9_a_13_digitos_tras_limpiar_si_pasan(self):
		for escrito in ("0999999999", "+593 99 981 3244", "099-999-9999", "(02) 2345678"):
			with self.subTest(celular=escrito):
				self.pagina = self.contexto.new_page()
				self.abrir_formulario()
				self.llenar(telefono=escrito)
				self.enviar()
				self.assertEqual(self.con_bad(), [])
				leads = self.leads()
				self.assertEqual(len(leads), 1, "El celular válido debía llegar como lead")
				self.assertEqual(leads[0]["telefono"], escrito.strip())

	def test_celulares_fuera_de_rango_o_con_letras_no_pasan(self):
		for escrito in ("12345678", "12345678901234", "09999x9999", ""):
			with self.subTest(celular=escrito):
				self.pagina = self.contexto.new_page()
				self.abrir_formulario()
				self.llenar(telefono=escrito)
				self.enviar_sin_esperar()
				self.assertEqual(self.leads(), [])
				self.assertEqual(self.error_de("f-tel"), MSG_TEL)


class TestNombreEmpresaCorreo(PruebaDeFormulario):
	# criterio 3 · «el formulario señala qué corregir antes de enviar» (mensaje por campo y foco al primero)
	def test_cada_campo_invalido_muestra_su_mensaje_y_el_foco_va_al_primero(self):
		for correo in ("sin-arroba", "a@b", "a b@c.com"):
			with self.subTest(correo=correo):
				self.pagina = self.contexto.new_page()
				self.abrir_formulario()
				self.llenar(nombre="     ", empresa="", correo=correo)
				self.enviar_sin_esperar()
				self.sin_lead()
				self.assertEqual(self.error_de("f-nombre"), MSG_NOMBRE)
				self.assertEqual(self.error_de("f-empresa"), MSG_EMPRESA)
				self.assertEqual(self.error_de("f-correo"), MSG_CORREO)
				self.assertEqual(self.con_bad(), ["f-nombre", "f-empresa", "f-correo"])
				self.assertEqual(self.foco(), "f-nombre", "El foco va al primer campo inválido en el orden de la página")

	def test_el_foco_sigue_el_orden_de_la_pagina_no_el_de_los_errores(self):
		self.abrir_formulario()
		self.llenar(telefono="123", correo="sin-arroba")
		self.enviar_sin_esperar()
		self.assertEqual(self.con_bad(), ["f-tel", "f-correo"])
		self.assertEqual(self.foco(), "f-tel")

	def test_correo_minimo_a_b_punto_c_pasa(self):
		self.abrir_formulario()
		self.llenar(correo="a@b.c")
		self.enviar()
		self.assertEqual(self.con_bad(), [])
		self.assertEqual(len(self.leads()), 1)


class TestCorregirYReenviar(PruebaDeFormulario):
	# criterio 4 · «el formulario señala qué corregir antes de enviar» (corrige, reenvía y no pierde lo escrito)
	def test_al_corregir_se_limpian_los_errores_llega_un_lead_y_no_se_pierde_lo_escrito(self):
		self.abrir_formulario()
		self.llenar(nombre="Ana Prueba", empresa="", telefono="123", correo="sin-arroba", ciudad="Quito",
		            mensaje="Quiero ver el módulo de compras", consentimiento=False)
		self.enviar_sin_esperar()
		self.sin_lead()
		self.assertEqual(self.con_bad(), list(CAMPOS[1:]))
		# lo escrito sigue en los campos y en el borrador local
		p = self.pagina
		self.assertEqual(p.input_value("#f-nombre"), "Ana Prueba")
		self.assertEqual(p.input_value("#f-tel"), "123")
		self.assertEqual(p.input_value("#f-correo"), "sin-arroba")
		self.assertEqual(p.input_value("#f-ciudad"), "Quito")
		self.assertEqual(p.input_value("#f-msg"), "Quiero ver el módulo de compras")
		self.assertIn("Ana Prueba", self.borrador())
		# corrige todo y reenvía
		p.fill("#f-empresa", EMPRESA)
		p.fill("#f-tel", CELULAR)
		p.fill("#f-correo", CORREO)
		p.check("#f-consent")
		self.enviar()
		self.assertEqual(self.con_error(), [], "Los mensajes deben quedar vacíos")
		self.assertEqual(self.con_bad(), [], "Las clases bad deben desaparecer")
		leads = self.leads()
		self.assertEqual(len(leads), 1, "El lead debe llegar una sola vez")
		self.assertEqual(leads[0]["nombre"], "Ana Prueba")
		self.assertEqual(leads[0]["ciudad"], "Quito")
		self.assertEqual(leads[0]["mensaje"].replace("[PRUEBA] ", ""), "Quiero ver el módulo de compras")


class TestOpcionales(PruebaDeFormulario):
	# criterio 5 · comportamiento de `validar()` (ciudad y mensaje son opcionales)
	def test_sin_ciudad_ni_mensaje_y_plan_aun_no_lo_se_el_lead_llega(self):
		self.abrir_formulario()
		self.llenar(plan="Aún no lo sé", ciudad="", mensaje="")
		self.enviar()
		self.assertEqual(self.con_bad(), [])
		leads = self.leads()
		self.assertEqual(len(leads), 1)
		self.assertEqual(leads[0]["plan"], "Aún no lo sé")
		self.assertEqual(leads[0]["ciudad"], "")
		self.assertEqual(leads[0]["mensaje"].replace("[PRUEBA]", "").strip(), "")


class TestCampoTrampa(PruebaDeFormulario):
	def assertBloqueoSilencioso(self):
		"""El bot ve lo mismo que cualquiera: el aviso de siempre, sin errores ni respaldo."""
		self.assertEqual(self.leads(), [], "No debía llegar ningún lead")
		self.assertEqual(self.externas, [])
		self.assertEqual(self.texto_resultado(), BLOQUEO)
		self.assertTrue(self.resultado_visible(), "El aviso debe verse")
		self.assertEqual(self.con_error(), [])
		self.assertEqual(self.con_bad(), [])
		self.assertEqual(self.pagina.evaluate("document.getElementById('result').classList.contains('falla')"), False)
		self.assertEqual(self.pagina.inner_text("#result-msg").strip(), "", "No debe mostrarse un mensaje de reserva")
		self.assertFalse(self.pagina.locator("#result-wa").is_visible())

	# criterio 6 · «un bot no genera leads»
	def test_campo_trampa_lleno_muestra_el_aviso_y_no_hay_lead(self):
		self.abrir_formulario()
		self.llenar()
		self.poner_trampa()
		self.enviar_sin_esperar()
		self.assertBloqueoSilencioso()

	# criterio 8 · el bot no se entera de por qué
	def test_el_bloqueo_no_revela_nada_no_desactiva_botones_ni_borra_el_borrador(self):
		self.abrir_formulario()
		self.llenar()
		self.poner_trampa()
		self.enviar_sin_esperar()
		self.assertEqual(self.botones_desactivados(), 0, "Los botones deben seguir activos")
		self.assertIn(NOMBRE, self.borrador() or "", "El borrador local no debe borrarse: no fue un éxito")
		self.assertNotRegex(self.texto_resultado().lower(), r"bot|spam|robot|autom|bloque|sospech|trampa")
		self.assertNotIn("Listo,", self.texto_resultado())

	# criterio 9 · el orden actual es validar primero y filtrar después
	def test_bot_con_datos_invalidos_ve_los_errores_de_validacion(self):
		self.abrir_formulario()
		self.llenar(telefono="123")
		self.poner_trampa()
		self.enviar_sin_esperar()
		self.sin_lead()
		self.assertEqual(self.error_de("f-tel"), MSG_TEL)
		self.assertEqual(self.foco(), "f-tel")
		self.assertFalse(self.resultado_visible(), "El aviso de bloqueo no debe aparecer: gana la validación")


class TestFiltroDe3Segundos(PruebaDeFormulario):
	def abrir_con_reloj_quieto(self):
		"""Reloj parado desde antes de cargar: `cargada` = ahora, y el tiempo solo avanza con `run_for`."""
		self.erp()
		p = self.pagina
		p.clock.install(time=INICIO)
		p.clock.pause_at(datetime(2026, 12, 1, 10, 0, 1))
		self.abrir(PLANES)
		p.wait_for_selector("#agenda .ag-dia:not([disabled])", timeout=8000)
		self.elegir_primer_horario()
		self.llenar()

	# criterio 7 · «un bot no genera leads» (sin adelantar el reloj)
	def test_antes_de_3_segundos_pasa_lo_mismo_que_con_el_campo_trampa(self):
		self.abrir_con_reloj_quieto()
		self.pagina.click("button[data-via='formulario']")
		self.pagina.clock.run_for(200)
		self.sin_lead()
		self.assertEqual(self.texto_resultado(), BLOQUEO)
		self.assertTrue(self.resultado_visible())
		self.assertEqual(self.con_error(), [])
		self.assertEqual(self.botones_desactivados(), 0)

	# criterio 7 (borde) · a 2 999 ms sigue bloqueado
	def test_borde_a_2999_ms_sigue_bloqueado(self):
		self.abrir_con_reloj_quieto()
		self.pagina.clock.run_for(2999)
		self.pagina.click("button[data-via='formulario']")
		self.pagina.clock.run_for(100)
		self.sin_lead()
		self.assertEqual(self.texto_resultado(), BLOQUEO)

	# criterio 7 (borde) · a 3 000 ms el lead sí llega
	def test_borde_a_3000_ms_el_lead_llega(self):
		self.abrir_con_reloj_quieto()
		self.pagina.clock.run_for(3000)
		self.pagina.click("button[data-via='formulario']")
		self.pagina.wait_for_function("() => window.__leads.length > 0", timeout=5000)
		self.pagina.clock.run_for(100)
		self.assertEqual(len(self.leads()), 1, "A 3 000 ms el lead debe llegar")

	# criterio 8 · mismo texto que con el campo trampa
	def test_el_texto_del_filtro_es_el_mismo_que_el_del_campo_trampa(self):
		self.abrir_con_reloj_quieto()
		self.pagina.click("button[data-via='formulario']")
		self.pagina.clock.run_for(100)
		texto_filtro = self.texto_resultado()
		self.pagina = self.contexto.new_page()
		self.abrir_formulario()
		self.llenar()
		self.poner_trampa()
		self.enviar_sin_esperar()
		self.assertEqual(texto_filtro, self.texto_resultado())
		self.assertIsNotNone(self.borrador())


class TestSalidaPorWhatsApp(PruebaDeFormulario):
	"""criterio 10 · «Enviar por WhatsApp» pasa por la misma validación y filtro. Sin `?prueba=1`: la red externa está
	bloqueada y lo que se intente abrir queda en `self.externas`."""

	def abrir_sin_prueba(self):
		self.abrir_formulario("/planes/")

	def esperar_posible_apertura(self):
		self.pagina.wait_for_timeout(400)  # tiempo real, para que una pestaña que se abriera alcance a pedir wa.me

	def test_control_con_todo_valido_si_se_abre_whatsapp(self):
		self.abrir_sin_prueba()
		self.llenar()
		self.pulsar_enviar("wa")
		self.esperar_posible_apertura()
		self.assertTrue(self.hacia_whatsapp(), "Con datos válidos la prueba debe ver el intento de abrir wa.me")
		self.assertEqual(len(self.leads()), 1)

	def test_datos_invalidos_no_abren_whatsapp_ni_emiten_lead(self):
		self.abrir_sin_prueba()
		self.llenar(telefono="123", consentimiento=False)
		self.pulsar_enviar("wa")
		self.esperar_posible_apertura()
		self.assertEqual(self.hacia_whatsapp(), [])
		self.assertEqual(self.leads(), [])
		self.assertEqual(self.con_bad(), ["f-tel", "f-consent"])
		self.assertEqual(self.foco(), "f-tel")

	def test_campo_trampa_no_abre_whatsapp_ni_emite_lead(self):
		self.abrir_sin_prueba()
		self.llenar()
		self.poner_trampa()
		self.pulsar_enviar("wa")
		self.esperar_posible_apertura()
		self.assertEqual(self.hacia_whatsapp(), [])
		self.assertEqual(self.leads(), [])
		self.assertEqual(self.texto_resultado(), BLOQUEO)

	def test_antes_de_3_segundos_no_abre_whatsapp_ni_emite_lead(self):
		self.erp()
		p = self.pagina
		p.clock.install(time=INICIO)
		p.clock.pause_at(datetime(2026, 12, 1, 10, 0, 1))
		self.abrir("/planes/")
		p.wait_for_selector("#agenda .ag-dia:not([disabled])", timeout=8000)
		self.elegir_primer_horario()
		self.llenar()
		p.click("button[data-via='wa']")
		self.esperar_posible_apertura()
		self.assertEqual(self.hacia_whatsapp(), [])
		self.assertEqual(self.leads(), [])
		self.assertEqual(self.texto_resultado(), BLOQUEO)


if __name__ == "__main__":
	unittest.main()
