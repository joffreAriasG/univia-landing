"""H-86a · contenido del lead de la agenda (univia-landing#86, criterios 1 a 5 · RN-1, RN-5 · CU-1).

Escenarios: agendar_demo.feature «la cita queda reservada y el lead lleva su origen» y «en modo prueba el lead llega
marcado y no se abre WhatsApp» (repo privado univia-landing-specs). Es una historia de solo pruebas: describen lo que
el sitio ya hace. El ERP está simulado con `route` (ayudante `erp_simulado.py`, ADR 0007): ningún lead real.
La agenda se usa con clics reales; no se falsea `window.__agenda`.
"""

import re
import unittest

from tests.navegador.erp_simulado import CELULAR, CORREO, EMPRESA, NOMBRE, PruebaConErpSimulado

CODIGO = re.compile(r"^UT-[2-9A-HJ-KM-NP-Z]{4}$")
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:00$")


class PruebaDeContenido(PruebaConErpSimulado):
	def enviar_demo(self, camino="/planes/?utm_source=meta&utm_campaign=meta-dic&prueba=1", **datos):
		"""Elige el primer horario con clics, llena el formulario y envía con «Solo enviar solicitud»."""
		self.abrir_con_agenda(camino)
		elegido = self.elegir_primer_horario()
		self.llenar_datos(**datos)
		self.enviar("formulario")
		lead = self.leads()[0]
		return elegido, lead


class TestCitaDelLead(PruebaDeContenido):
	# H-86a criterio 1 · agendar_demo.feature «la cita queda reservada y el lead lleva su origen»
	def test_cita_y_fecha_demo_en_formato_del_erp_y_via_formulario(self):
		self.erp()
		elegido, lead = self.enviar_demo()
		ano_mes = sorted(self.dias_erp)[0][:7]  # el primer día libre que ofrece el ERP falso
		esperada = f"{ano_mes}-{elegido['dia']:02d} {elegido['hora']}:00"
		self.assertRegex(lead["cita"], FECHA)
		self.assertRegex(lead["fecha_demo"], FECHA)
		self.assertEqual(lead["cita"], esperada)
		self.assertEqual(lead["fecha_demo"], esperada)
		self.assertEqual(lead["via"], "formulario")
		self.assertEqual(len(self.leads()), 1, "Debe llegar un solo lead")


class TestOrigenDelLead(PruebaDeContenido):
	# H-86a criterio 2 · ADR 0004 · agendar_demo.feature «la cita queda reservada y el lead lleva su origen»
	def test_origen_lleva_pagina_fuente_y_campana_sin_entrada(self):
		self.erp()
		_, lead = self.enviar_demo()
		origen = lead["origen"]
		self.assertIn("planes", origen)
		self.assertIn("source=meta", origen)
		self.assertIn("campaign=meta-dic", origen)
		self.assertNotIn("entrada=", origen, "Llegó directo a /planes/: no hay página de entrada distinta")


class TestDatosDelLead(PruebaDeContenido):
	# H-86a criterio 3 · agendar_demo.feature «la cita queda reservada…»; solicitud_sin_agenda.feature (solo el plan)
	def test_plan_datos_sin_espacios_y_consentimiento_iso(self):
		self.erp()
		_, lead = self.enviar_demo(plan="Univia Smart", con_espacios=True)
		self.assertEqual(lead["plan"], "Univia Smart")
		self.assertEqual(lead["nombre"], NOMBRE)
		self.assertEqual(lead["empresa"], EMPRESA)
		self.assertEqual(lead["telefono"], CELULAR)
		self.assertEqual(lead["correo"], CORREO)
		self.assertRegex(lead["consentimiento"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")


class TestCodigoDelLead(PruebaDeContenido):
	# H-86a criterio 4 · agendar_demo.feature «la cita queda reservada…» (línea del código UT-)
	def test_codigo_valido_igual_en_confirmacion_y_mensaje_y_distinto_por_carga(self):
		self.erp()
		_, lead = self.enviar_demo()
		codigo = lead["codigo"]
		self.assertRegex(codigo, CODIGO)
		self.pagina.wait_for_function("() => document.getElementById('result-text').textContent.includes('reservada')", timeout=5000)
		self.assertIn(codigo, self.pagina.inner_text("#result-text"), "La confirmación no muestra el código")
		mensaje = self.pagina.text_content("#result-msg")
		self.assertIn(f"Solicitud {codigo}", mensaje, "El mensaje listo para WhatsApp lleva otro código")
		# segunda carga, página nueva: otro código
		self.pagina = self.contexto.new_page()
		_, lead2 = self.enviar_demo()
		self.assertRegex(lead2["codigo"], CODIGO)
		self.assertNotEqual(lead2["codigo"], codigo)


class TestAlfabetoDelCodigo(PruebaDeContenido):
	# H-86a criterio 4 · el alfabeto completo es válido: sin 0, O, 1, I, L (no depende del azar)
	def test_todo_el_alfabeto_del_codigo_es_valido(self):
		self.erp()
		# `crypto.getRandomValues` determinista: cada código recorre 4 posiciones consecutivas del alfabeto
		self.pagina.add_init_script(
			"(() => { let c = 0;"
			" crypto.getRandomValues = a => { for (let i = 0; i < a.length; i++) a[i] = c++; return a; }; })()"
		)
		self.abrir_con_agenda()
		self.elegir_primer_horario()
		self.llenar_datos()
		self.enviar("formulario")
		for n in range(2, 10):  # 9 envíos x 4 = 36 posiciones: pasa por las 31 letras del alfabeto
			self.pagina.wait_for_function("() => !document.querySelector('form#lead button[type=submit]:disabled')")
			self.pagina.click("button[data-via='formulario']")
			self.pagina.wait_for_function(f"() => window.__leads.length >= {n}", timeout=5000)
			self.pagina.clock.run_for(100)
		codigos = [l["codigo"] for l in self.leads()]
		self.assertEqual(len(codigos), 9)
		for c in codigos:
			self.assertRegex(c, CODIGO)
		usadas = {ch for c in codigos for ch in c[3:]}
		self.assertEqual(len(usadas), 31, f"El alfabeto debería tener 31 letras distintas: {sorted(usadas)}")


class TestConfirmacion(PruebaDeContenido):
	# H-86a criterio 5 · agendar_demo.feature «la cita queda reservada…»
	def test_texto_de_reserva_botones_activos_y_borrador_borrado(self):
		self.erp()
		self.abrir_con_agenda()
		elegido = self.elegir_primer_horario()
		self.llenar_datos()
		borrador = self.pagina.evaluate("localStorage.getItem('univia-borrador')")
		self.assertIsNotNone(borrador, "Antes de enviar debe haber un borrador local")
		self.enviar("formulario")
		self.pagina.wait_for_function("() => document.getElementById('result-text').textContent.includes('reservada')", timeout=5000)
		texto = self.pagina.inner_text("#result-text")
		self.assertIn(f"Tu demo quedó reservada para el {elegido['texto']}", texto)
		self.assertIn(f"Te enviamos la confirmación a {CORREO}", texto)
		self.assertEqual(self.pagina.locator("form#lead button[type=submit]:disabled").count(), 0, "Los botones siguen desactivados")
		self.assertIsNone(self.pagina.evaluate("localStorage.getItem('univia-borrador')"), "El borrador local no se borró")

	# H-86a criterio 5 · agendar_demo.feature «en modo prueba el lead llega marcado y no se abre WhatsApp»
	def test_modo_prueba_marca_el_lead_y_no_abre_whatsapp(self):
		self.erp()
		self.abrir_con_agenda("/planes/?prueba=1")
		self.elegir_primer_horario()
		self.llenar_datos()
		self.enviar("wa")
		lead = self.leads()[0]
		self.assertEqual(lead["via"], "wa")
		self.assertTrue(lead["origen"].startswith("PRUEBA · "), lead["origen"])
		self.assertTrue(lead["mensaje"].startswith("[PRUEBA] "), lead["mensaje"])
		self.pagina.wait_for_timeout(500)
		hacia_wa = [u for u in self.externas if "wa.me" in u or "whatsapp" in u]
		self.assertEqual(hacia_wa, [], "En modo prueba no se debe abrir WhatsApp")
		self.assertIn("no se abrió WhatsApp", self.pagina.inner_text("#result-text"))

	# H-86a criterio 5 (borde) · el modo prueba también marca el lead de «Solo enviar solicitud»
	def test_modo_prueba_tambien_marca_el_envio_al_crm(self):
		self.erp()
		_, lead = self.enviar_demo()
		self.assertTrue(lead["origen"].startswith("PRUEBA · "), lead["origen"])
		self.assertTrue(lead["mensaje"].startswith("[PRUEBA] "), lead["mensaje"])


if __name__ == "__main__":
	unittest.main()
