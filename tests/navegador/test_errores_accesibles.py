"""H-94 · errores del formulario accesibles (univia-landing#94 · RN-5 · CU-1).

Escenario: agendar_demo.feature «el lector de pantalla entiende qué corregir» (repo privado univia-landing-specs).
Texto del anuncio: specs/textos/h94-anuncio-errores.md. Reutiliza `PruebaDeFormulario` de H-88 (que no se toca) y el
ERP simulado: ningún lead real. No fija nombres de id ni de la región: se leen por relación (`aria-describedby` →
`.err` del mismo `.field`; región = `.sr-only[role="alert"]` que no sea el `#err` global de errores de script).
Páginas con formulario: `/`, `/planes/` y `/plataforma/` (criterio 6).
"""

import functools

from tests.navegador import test_validacion_y_bots as h88
from tests.navegador.erp_simulado import CELULAR, CORREO, EMPRESA, NOMBRE

PAGINAS = ("/?prueba=1", "/planes/?prueba=1", "/plataforma/?prueba=1")
REGION = '.sr-only[role="alert"]:not(#err)'
MENSAJES = {
	"f-nombre": h88.MSG_NOMBRE, "f-empresa": h88.MSG_EMPRESA, "f-tel": h88.MSG_TEL,
	"f-correo": h88.MSG_CORREO, "f-consent": h88.MSG_CONSENT,
}


def hay(n: int) -> str:
	return "Hay 1 campo por corregir." if n == 1 else f"Hay {n} campos por corregir."


def en_cada_pagina(prueba):
	"""Repite la prueba en `/`, `/planes/` y `/plataforma/`, con una pestaña nueva y el formulario abierto en cada una."""
	@functools.wraps(prueba)
	def corrida(self):
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.pagina = self.contexto.new_page()
				self.abrir_formulario(camino)
				prueba(self)
	return corrida


class PruebaAccesible(h88.PruebaDeFormulario):
	def invalido(self, id_campo: str):
		return self.pagina.evaluate("id => document.getElementById(id).getAttribute('aria-invalid')", id_campo)

	def con_invalido(self) -> list:
		"""Campos con `aria-invalid="true"`."""
		return [c for c in h88.CAMPOS if self.invalido(c) == "true"]

	def descrito_por(self, id_campo: str) -> list:
		"""Los elementos a los que apunta `aria-describedby`: lista de (id, texto)."""
		return self.pagina.evaluate(
			"""id => (document.getElementById(id).getAttribute('aria-describedby') || '').split(/\\s+/).filter(Boolean)
			.map(i => { const e = document.getElementById(i); return [i, e ? e.textContent : null]; })""", id_campo)

	def id_del_err(self, id_campo: str) -> str:
		return self.pagina.evaluate(
			"id => document.getElementById(id).closest('.field').querySelector('.err').id", id_campo)

	def aviso(self) -> str:
		"""Texto de la región viva oculta (falla si no existe o no es única)."""
		region = self.pagina.locator(REGION)
		self.assertEqual(region.count(), 1, "Debe haber una región viva `.sr-only` con role=alert (no el #err global)")
		return region.text_content()



class TestAriaInvalid(PruebaAccesible):
	# criterio 1 y 3 · «el lector de pantalla entiende qué corregir»
	@en_cada_pagina
	def test_solo_los_campos_con_error_llevan_aria_invalid_en_las_tres_paginas(self):
		self.llenar(nombre="", empresa="", telefono="123", correo=CORREO, consentimiento=False)
		self.enviar_sin_esperar()
		self.assertEqual(self.con_invalido(), ["f-nombre", "f-empresa", "f-tel", "f-consent"])
		self.assertNotEqual(self.invalido("f-correo"), "true", "El correo es válido")

	@en_cada_pagina
	def test_con_el_formulario_valido_ningun_campo_es_invalido(self):
		self.llenar()
		self.enviar()
		self.assertEqual(self.con_invalido(), [])

	@en_cada_pagina
	def test_al_corregir_un_campo_pierde_aria_invalid_y_los_demas_lo_conservan(self):
		self.llenar(nombre="", empresa="", telefono="123", correo="sin-arroba", consentimiento=False)
		self.enviar_sin_esperar()
		self.assertEqual(self.con_invalido(), list(h88.CAMPOS))
		self.pagina.fill("#f-nombre", NOMBRE)
		self.pagina.check("#f-consent")
		self.enviar_sin_esperar()
		self.assertEqual(self.con_invalido(), ["f-empresa", "f-tel", "f-correo"])
		self.assertEqual(self.error_de("f-nombre"), "")
		self.assertEqual(self.error_de("f-consent"), "")

	@en_cada_pagina
	def test_el_foco_sigue_yendo_al_primer_campo_con_error(self):
		# criterio 5 (H-88 se mantiene)
		self.llenar(nombre=NOMBRE, empresa="", correo="x", consentimiento=False)
		self.enviar_sin_esperar()
		self.assertEqual(self.foco(), "f-empresa")
		self.assertEqual(self.con_invalido(), ["f-empresa", "f-correo", "f-consent"])


class TestAriaDescribedby(PruebaAccesible):
	# criterio 2 · el campo apunta a su mensaje, con id estable
	@en_cada_pagina
	def test_cada_campo_con_error_apunta_a_su_mensaje(self):
		self.llenar(nombre="", empresa="", telefono="123", correo="sin-arroba", consentimiento=False)
		self.enviar_sin_esperar()
		for campo in h88.CAMPOS:
			with self.subTest(campo=campo):
				id_err = self.id_del_err(campo)
				self.assertTrue(id_err, "El `.err` del campo debe tener id")
				self.assertIn((id_err, MENSAJES[campo]), [tuple(x) for x in self.descrito_por(campo)])

	@en_cada_pagina
	def test_los_ids_de_los_mensajes_son_estables_entre_envios_y_unicos(self):
		self.llenar(nombre="", empresa="", telefono="123", correo="x", consentimiento=False)
		self.enviar_sin_esperar()
		antes = [self.id_del_err(c) for c in h88.CAMPOS]
		self.pagina.fill("#f-nombre", NOMBRE)
		self.enviar_sin_esperar()
		self.assertEqual([self.id_del_err(c) for c in h88.CAMPOS], antes, "Los ids no deben cambiar")
		self.assertEqual(len(set(antes)), len(antes), "Cada campo, su propio id")
		self.assertTrue(all(antes), "Todos con id")

	@en_cada_pagina
	def test_el_campo_valido_no_apunta_a_un_mensaje_vacio(self):
		self.llenar(nombre="", telefono=CELULAR)
		self.enviar_sin_esperar()
		for campo in ("f-empresa", "f-tel", "f-correo", "f-consent"):
			with self.subTest(campo=campo):
				self.assertEqual(self.error_de(campo), "")
				for _id, texto in self.descrito_por(campo):
					self.assertTrue(texto, f"{campo} apunta a un mensaje vacío ({_id})")
		# y el que sí falla apunta a su mensaje
		self.assertIn(h88.MSG_NOMBRE, [t for _i, t in self.descrito_por("f-nombre")])

	@en_cada_pagina
	def test_al_corregir_el_mensaje_queda_vacio_y_no_se_describe_con_el(self):
		self.llenar(nombre="", consentimiento=True)
		self.enviar_sin_esperar()
		self.assertIn(h88.MSG_NOMBRE, [t for _i, t in self.descrito_por("f-nombre")])
		self.pagina.fill("#f-nombre", NOMBRE)
		self.enviar()
		self.assertEqual(self.error_de("f-nombre"), "")
		for _id, texto in self.descrito_por("f-nombre"):
			self.assertTrue(texto, "No debe apuntar a un mensaje vacío")


class TestRegionViva(PruebaAccesible):
	# criterio 4 · texto de specs/textos/h94-anuncio-errores.md
	def test_anuncia_cuantos_campos_hay_por_corregir_en_las_tres_paginas(self):
		casos = (
			({"nombre": ""}, 1),
			({"nombre": "", "empresa": ""}, 2),
			({"nombre": "", "empresa": "", "telefono": "1"}, 3),
			({"nombre": "", "empresa": "", "telefono": "1", "correo": "x"}, 4),
			({"nombre": "", "empresa": "", "telefono": "1", "correo": "x", "consentimiento": False}, 5),
		)
		for camino in PAGINAS:
			for datos, n in casos:
				with self.subTest(pagina=camino, campos=n):
					self.pagina = self.contexto.new_page()
					self.abrir_formulario(camino)
					self.llenar(**datos)
					self.enviar_sin_esperar()
					self.assertEqual(self.aviso(), hay(n))

	@en_cada_pagina
	def test_el_consentimiento_cuenta_como_un_campo(self):
		self.llenar(consentimiento=False)
		self.enviar_sin_esperar()
		self.assertEqual(self.aviso(), "Hay 1 campo por corregir.")

	@en_cada_pagina
	def test_la_region_es_oculta_y_asertiva(self):
		self.assertEqual(self.pagina.locator(REGION).count(), 1)
		self.assertEqual(self.aviso(), "", "Sin errores, vacía desde el inicio")
		self.assertEqual(self.pagina.locator(REGION).get_attribute("role"), "alert")

	@en_cada_pagina
	def test_con_todo_valido_la_region_queda_vacia(self):
		self.llenar(nombre="")
		self.enviar_sin_esperar()
		self.assertEqual(self.aviso(), "Hay 1 campo por corregir.")
		self.pagina.fill("#f-nombre", NOMBRE)
		self.enviar()
		self.assertEqual(self.aviso(), "")

	@en_cada_pagina
	def test_al_corregir_algunos_el_total_baja(self):
		self.llenar(nombre="", empresa="", telefono="1")
		self.enviar_sin_esperar()
		self.assertEqual(self.aviso(), hay(3))
		self.pagina.fill("#f-empresa", EMPRESA)
		self.enviar_sin_esperar()
		self.assertEqual(self.aviso(), hay(2))

	@en_cada_pagina
	def test_al_reenviar_con_los_mismos_errores_se_vacia_y_se_reescribe(self):
		self.llenar(nombre="", empresa="")
		self.enviar_sin_esperar()
		self.assertEqual(self.aviso(), hay(2))
		# se vigila la región: tras el segundo envío debe haber cambios (vaciar y volver a escribir)
		self.pagina.evaluate(
			"""sel => { window.__cambios = [];
			new MutationObserver(rs => rs.forEach(r => window.__cambios.push(r.type)))
			.observe(document.querySelector(sel), {childList: true, characterData: true, subtree: true}); }""", REGION)
		self.enviar_sin_esperar()
		self.assertEqual(self.aviso(), hay(2), "El texto final es el mismo")
		self.assertGreaterEqual(
			len(self.pagina.evaluate("window.__cambios")), 1,
			"Debe vaciarse y reescribirse para que el lector de pantalla lo repita")
