"""El lead conserva la campaña y la página de entrada cuando el visitante entra por el blog (H-ORIG · RN-5, RN-4, RN-6 · CU-4, CU-1, CU-3, CU-6).

Historia: specs/spec/historias/H-ORIG-blog-conserva-origen.md (repo privado univia-landing-specs). Escenarios de
`contenido.feature` («el origen se conserva al ir del blog a la agenda», «la página de entrada no se pisa en la misma
visita», «entrar por la política de datos también guarda el origen»), `agendar_demo.feature`, `solicitud_sin_agenda.feature`,
`whatsapp.feature` y `cookies_y_medicion.feature`.

El ERP (`lead.js`, `agenda.horarios`) está simulado con `route` (`erp_simulado.py`, ADR 0007): ningún lead real, datos
ficticios. Se navega con clics reales (no se abre la segunda URL a mano) para que cuente `sessionStorage` de la visita.
Los 3 s del filtro anti-bot se saltan con `page.clock`.

Modo prueba: el blog no guarda `?prueba=1` (eso lo hace `landing.js` al llegar a una página con formulario), así que
cuando la visita empieza en el blog la prueba deja `univia-prueba` en `sessionStorage` para que el lead salga «PRUEBA · …».
"""

import unittest

from tests.navegador.erp_simulado import PruebaConErpSimulado
from tests.navegador.servidor import PruebaEnNavegador
from tests.navegador.test_medicion import PruebaDeMedicion
from tests.navegador.test_whatsapp import PruebaWhatsApp

INDICE_DEL_BLOG = "/blog/"
MENU = "header.top ul a[href$='{}']:visible"
SESSION_STORAGE_BLOQUEADO = (
	"Object.defineProperty(window, 'sessionStorage', {configurable: true,"
	" get() { throw new DOMException('bloqueado', 'SecurityError'); }});"
)


def sin_prueba(origen: str) -> str:
	return origen.removeprefix("PRUEBA · ")


class PruebaDeOrigen(PruebaConErpSimulado):
	def preparar(self):
		self.erp()
		self.pagina.add_init_script(
			"window.__citas = []; document.addEventListener('univia:cita', e => window.__citas.push(e.detail));"
		)
		self.pagina.clock.install()

	def entrar(self, camino: str, modo_prueba: bool = True):
		"""Primera página de la visita. `modo_prueba` deja la marca de `?prueba=1` aunque la página no la guarde."""
		self.abrir(camino)
		if modo_prueba:
			self.pagina.evaluate("sessionStorage.setItem('univia-prueba', '1')")

	def ir_a(self, selector: str):
		"""Clic real en un enlace del sitio; espera a que cargue la página siguiente."""
		with self.pagina.expect_navigation(wait_until="domcontentloaded"):
			self.pagina.locator(selector).first.click()

	def esperar_agenda(self):
		self.pagina.wait_for_selector("#agenda .ag-dia:not([disabled])", timeout=8000)

	def enviar_con_agenda(self) -> str:
		self.esperar_agenda()
		self.elegir_primer_horario()
		self.llenar_datos()
		self.enviar("formulario")
		return self.leads()[0]["origen"]

	def enviar_sin_agenda(self) -> str:
		"""«Prefiero que me contacten para coordinar»: solicitud sin horario."""
		self.esperar_agenda()
		self.pagina.click("#agenda .ag-sin")
		self.llenar_datos()
		self.enviar("formulario")
		return self.leads()[0]["origen"]


class TestDelBlogALaAgenda(PruebaDeOrigen):
	# H-ORIG criterio 1 · contenido.feature «el origen se conserva al ir del blog a la agenda» · agendar_demo.feature
	# «la cita queda reservada y el lead lleva su origen» · RN-5 · CU-4
	def test_1_del_articulo_a_la_agenda_el_lead_lleva_fuente_campana_y_entrada(self):
		self.preparar()
		self.entrar("/blog/excel-o-erp/?utm_source=meta&utm_medium=paid&utm_campaign=meta-dic&prueba=1")
		self.ir_a("header.top a.btn[href$='#agenda']:visible")  # «Agenda tu demo» del artículo
		origen = self.enviar_con_agenda()
		self.assertTrue(origen.startswith("PRUEBA · inicio"), f"El origen no empieza por «PRUEBA · inicio»: {origen!r}")
		for esperado in ("source=meta", "medium=paid", "campaign=meta-dic", "entrada=/blog/excel-o-erp/"):
			self.assertIn(esperado, origen, f"Al venir del blog el lead perdió {esperado!r}: {origen!r}")


class TestDelBlogAOtrasPaginas(PruebaDeOrigen):
	# H-ORIG criterio 2 · contenido.feature «el origen se conserva al ir del blog a la agenda» · solicitud_sin_agenda.feature
	# (origen del lead) · RN-5 · CU-3
	def test_2_del_indice_del_blog_a_planes_sin_agendar(self):
		self.preparar()
		self.entrar(INDICE_DEL_BLOG + "?utm_campaign=meta-dic")
		self.ir_a(MENU.format("/planes/"))
		origen = sin_prueba(self.enviar_sin_agenda())
		self.assertTrue(origen.startswith("planes"), f"El origen no empieza por «planes»: {origen!r}")
		self.assertIn("campaign=meta-dic", origen)
		self.assertIn("entrada=/blog/", origen)

	# H-ORIG criterio 2 · vuelve a la forma original de H-NOS criterio 10
	def test_2_de_un_articulo_a_nosotros(self):
		self.preparar()
		self.entrar("/blog/que-es-el-ats/?utm_source=meta&utm_campaign=meta-dic")
		self.ir_a(MENU.format("/nosotros/"))
		self.pagina.wait_for_selector("#agenda .ag-dia:not([disabled])", timeout=8000)
		origen = sin_prueba(self.enviar_con_agenda())
		self.assertTrue(origen.startswith("nosotros"), f"El origen no empieza por «nosotros»: {origen!r}")
		self.assertIn("campaign=meta-dic", origen)
		self.assertIn("entrada=/blog/que-es-el-ats/", origen)

	# H-ORIG criterio 3 · contenido.feature «la página de entrada no se pisa en la misma visita» · RN-5 · supuesto 2
	def test_3_la_entrada_no_se_pisa_y_la_ultima_campana_gana(self):
		self.preparar()
		self.entrar("/blog/control-de-inventario/")
		self.abrir("/blog/que-es-el-ats/?utm_campaign=linkedin-ats")
		self.ir_a(MENU.format("/planes/"))
		origen = sin_prueba(self.enviar_con_agenda())
		self.assertTrue(origen.startswith("planes"), origen)
		self.assertIn("campaign=linkedin-ats", origen)
		self.assertIn("entrada=/blog/control-de-inventario/", origen)


class TestLlegadaDirecta(PruebaDeOrigen):
	# H-ORIG criterio 4 · agendar_demo.feature «la cita queda reservada y el lead lleva su origen» · RN-5 (regresión: hoy ya pasa)
	def test_4_directo_a_planes_con_utm_no_lleva_entrada(self):
		self.preparar()
		self.abrir("/planes/?utm_source=meta&utm_campaign=meta-dic&prueba=1")
		origen = self.enviar_con_agenda()
		self.assertIn("planes", origen)
		self.assertIn("source=meta", origen)
		self.assertIn("campaign=meta-dic", origen)
		self.assertNotIn("entrada=", origen)

	# H-ORIG criterio 4 · sin UTM ni otra página antes, el origen es solo la página (como hoy)
	def test_4_directo_a_planes_sin_utm_es_solo_la_pagina(self):
		self.preparar()
		self.abrir("/planes/?prueba=1")
		self.assertEqual(self.enviar_con_agenda(), "PRUEBA · planes")


class TestPoliticaDeDatos(PruebaDeOrigen):
	# H-ORIG criterio 5 · contenido.feature «entrar por la política de datos también guarda el origen» · RN-5 · supuesto 1
	def test_5_entrar_por_la_politica_y_pasar_a_contacto(self):
		self.preparar()
		self.entrar("/politica-de-datos/?utm_campaign=meta-dic")
		self.ir_a(MENU.format("#contacto"))
		origen = sin_prueba(self.enviar_sin_agenda())
		self.assertTrue(origen.startswith("inicio"), origen)
		self.assertIn("campaign=meta-dic", origen)
		self.assertIn("entrada=/politica-de-datos/", origen)

	# H-ORIG criterio 5 · abrir la política a mitad de la visita no cambia la entrada ni la campaña (regresión: hoy ya pasa)
	def test_5_abrir_la_politica_a_mitad_de_la_visita_no_cambia_nada(self):
		self.preparar()
		self.abrir("/planes/?utm_campaign=meta-dic&prueba=1")
		self.ir_a("footer a[href$='politica-de-datos/']")
		self.ir_a(MENU.format("#contacto"))
		origen = sin_prueba(self.enviar_sin_agenda())
		self.assertIn("campaign=meta-dic", origen)
		self.assertIn("entrada=/planes/", origen)


class TestEtiquetaDeWhatsApp(PruebaWhatsApp):
	# H-ORIG criterio 6 · whatsapp.feature «el mensaje inicial lleva la etiqueta de origen» y «la campaña se conserva al
	# navegar» · ADR 0004 · RN-5 (regresión: hoy ya pasa)
	def test_6_del_articulo_a_planes_la_etiqueta_conserva_la_campana(self):
		self.abrir("/blog/que-es-el-ats/?utm_campaign=linkedin-ats")
		mensaje = self.mensaje_al_tocar("a[href*='wa.me/593']")
		self.assertTrue(mensaje.endswith("[ref: blog/que-es-el-ats · linkedin-ats]"), f"Mensaje: {mensaje!r}")
		with self.pagina.expect_navigation(wait_until="domcontentloaded"):
			self.pagina.locator(MENU.format("/planes/")).first.click()
		mensaje = self.mensaje_al_tocar(".wa-float")
		self.assertTrue(mensaje.endswith("[ref: planes · linkedin-ats]"), f"Mensaje: {mensaje!r}")


class TestMedicionDelWhatsApp(PruebaDeMedicion):
	# H-ORIG criterio 6 · whatsapp.feature «el clic a WhatsApp se mide solo con cookies aceptadas» · RN-4 (regresión)
	def test_6_con_cookies_aceptadas_whatsapp_click_lleva_la_campana(self):
		self.abrir("/blog/que-es-el-ats/?utm_campaign=linkedin-ats")
		self.decidir(acepta=True)
		self.pagina.locator("a[href*='wa.me/593']").first.click()
		self.pagina.wait_for_timeout(300)
		clics = [d for n, d in self.eventos()["ga"] if n == "whatsapp_click"]
		self.assertEqual(len(clics), 1, self.eventos()["ga"])
		self.assertEqual(clics[0].get("campana"), "linkedin-ats")


class TestSinConsentimiento(PruebaEnNavegador):
	# H-ORIG criterio 9 · cookies_y_medicion.feature «sin peticiones a terceros antes de aceptar» · RN-4 (regresión)
	def test_9_sin_decidir_las_cookies_no_hay_peticiones_externas_ni_cookies_ni_localstorage(self):
		for camino in ("/blog/que-es-el-ats/?utm_source=meta&utm_campaign=meta-dic", "/politica-de-datos/?utm_campaign=meta-dic"):
			with self.subTest(pagina=camino):
				self.abrir(camino)
				self.pagina.wait_for_timeout(500)
				self.assertEqual(self.pagina.evaluate("localStorage.length"), 0, "Se escribió en localStorage")
		fuera = [u for u in self.externas if "univiatech.com" not in u]
		self.assertEqual(fuera, [], "Peticiones fuera del sitio antes de decidir las cookies")
		self.assertEqual(self.contexto.cookies(), [], "Se escribió una cookie antes de decidir")


class TestSessionStorageBloqueado(PruebaDeOrigen, PruebaWhatsApp):
	# H-ORIG criterio 10 · sin escenario · el navegador bloquea sessionStorage (modo privado estricto, políticas)
	def bloquear(self):
		self.pagina.add_init_script(SESSION_STORAGE_BLOQUEADO)

	def errores_al_abrir(self, camino: str) -> list:
		errores: list = []
		self.pagina.on("pageerror", lambda e: errores.append(f"pageerror: {e}"))
		self.pagina.on("console", lambda m: errores.append(f"console: {m.text}") if m.type == "error" else None)
		self.abrir(camino)
		self.pagina.wait_for_timeout(500)
		return errores

	def test_10_articulo_inicio_y_planes_no_muestran_errores(self):
		self.preparar()
		for camino in ("/blog/que-es-el-ats/?utm_campaign=meta-dic", "/", "/planes/?utm_campaign=meta-dic"):
			with self.subTest(pagina=camino):
				self.pagina = self.contexto.new_page()
				self.pagina.add_init_script(SESSION_STORAGE_BLOQUEADO)
				self.assertEqual(self.errores_al_abrir(camino), [])

	def test_10_el_whatsapp_del_articulo_sigue_con_directo(self):
		self.bloquear()
		self.abrir("/blog/que-es-el-ats/?utm_campaign=meta-dic")
		mensaje = self.mensaje_al_tocar("a[href*='wa.me/593']")
		self.assertTrue(mensaje.endswith("[ref: blog/que-es-el-ats · directo]"), f"Mensaje: {mensaje!r}")

	def test_10_el_lead_de_planes_se_envia_con_el_origen_planes(self):
		self.preparar()
		self.bloquear()
		self.abrir("/planes/")
		origen = self.enviar_con_agenda()
		self.assertEqual(origen, "planes")


if __name__ == "__main__":
	unittest.main()
