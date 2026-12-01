"""H-82a · el aviso de agenda se anuncia, aparece sin esperar y no deja el ícono suelto (univia-landing#82, criterios 3, 4 y 6).

Escenarios: agendar_demo.feature «lead.js no carga» y «el aviso de agenda se anuncia y aparece sin esperar» (repo privado
univia-landing-specs). El ERP está simulado con `route` (ADR 0007): ninguna prueba toca el ERP ni crea leads.
"""

import unittest

from tests.navegador.test_agenda_aviso import BOTON, FRASE, TITULO, PruebaDeAgenda

# Sigue cada región role="status": si el contenido llegó a un nodo que ya estaba en el DOM (vacío), `llenados` crece.
# Un nodo que nace con su texto ya puesto (insertado con hijos) no genera ningún registro dentro de él.
OBSERVADOR_STATUS = """
window.__status = {insertados: [], llenados: []};
function estadoDe(n) { var e = n && n.nodeType === 3 ? n.parentElement : n; return e && e.closest ? e.closest('[role="status"]') : null; }
new MutationObserver(function (ms) {
  ms.forEach(function (m) {
    m.addedNodes.forEach(function (n) {
      if (n.nodeType !== 1) return;
      var hallados = n.matches('[role="status"]') ? [n] : [];
      n.querySelectorAll('[role="status"]').forEach(function (s) { hallados.push(s); });
      hallados.forEach(function (s) { if (window.__status.insertados.indexOf(s) < 0) window.__status.insertados.push(s); });
    });
    var s = estadoDe(m.target);
    if (!s) return;
    var llegoTexto = m.type === 'characterData' || (m.type === 'childList' && m.addedNodes.length > 0);
    if (llegoTexto && window.__status.llenados.indexOf(s) < 0) window.__status.llenados.push(s);
  });
}).observe(document, {childList: true, subtree: true, characterData: true});
"""

# Retrasa `load` sin fin: una imagen local que la prueba nunca contesta.
IMAGEN_LENTA = """
document.addEventListener('DOMContentLoaded', function () {
  var i = document.createElement('img'); i.alt = ''; i.width = 1; i.height = 1; i.src = '/media/__imagen-lenta.png';
  document.body.appendChild(i);
});
"""

AVISO_VISTO = """
window.__avisoVisto = false;
new MutationObserver(function () {
  var a = document.getElementById('agenda');
  if (a && a.textContent.indexOf('Por ahora no podemos') >= 0) window.__avisoVisto = true;
}).observe(document, {childList: true, subtree: true, characterData: true});
"""


class TestAvisoSeAnuncia(PruebaDeAgenda):
	# H-82a criterio 3 · «el aviso de agenda se anuncia y aparece sin esperar»
	def test_la_region_status_existe_vacia_y_el_aviso_la_llena_sin_reemplazarla(self):
		self.erp_con_horarios()
		self.lead_js_no_carga()
		self.pagina.add_init_script(OBSERVADOR_STATUS)
		agenda = self.agenda_lista("/")
		llenados = self.pagina.evaluate("window.__status.llenados.length")
		self.assertEqual(
			llenados, 1,
			"El texto del aviso llegó junto con su región role=status: debe haber una región vacía en el DOM y el texto entrar después",
		)
		estado = agenda.locator("[role='status']")
		self.assertEqual(estado.count(), 1)
		mismo = self.pagina.evaluate("window.__status.llenados[0] === document.querySelector('#agenda [role=\"status\"]')")
		self.assertTrue(mismo, "La región que se llenó no es la que queda en la página (se reemplazó)")
		self.assertIn(TITULO, estado.inner_text())
		self.assertIn(FRASE, estado.inner_text())
		self.assertEqual(estado.locator("a").count(), 0, "El enlace no debe ir dentro del role=status")
		self.assertTrue(agenda.locator("a", has_text=BOTON).is_visible(), "El botón de WhatsApp no se ve")


class TestAvisoSinEsperar(PruebaDeAgenda):
	# H-82a criterio 4 · «lead.js no carga»: se decide al terminar el HTML, sin esperar `load` ni un plazo
	def test_el_aviso_sale_antes_de_load_y_en_menos_de_un_segundo(self):
		self.erp_con_horarios()
		self.lead_js_no_carga()
		colgadas = []
		self.contexto.route("**/__imagen-lenta.png*", lambda r: colgadas.append(r))  # ni responde ni corta: `load` no llega
		self.pagina.add_init_script(IMAGEN_LENTA)
		self.abrir("/")
		try:
			self.pagina.wait_for_function(
				"() => { const a = document.getElementById('agenda'); return !!a && a.textContent.includes('Por ahora no podemos mostrarte la agenda'); }",
				timeout=1000,
			)
		except Exception as error:
			estado = self.pagina.evaluate("document.readyState")
			self.fail(f"El aviso no salió en 1 s tras DOMContentLoaded (readyState={estado}): sigue esperando `load` o un plazo. {error}")
		self.assertNotEqual(self.pagina.evaluate("document.readyState"), "complete", "La prueba no retrasó `load`: no prueba nada")
		self.assertTrue(colgadas, "La imagen lenta nunca se pidió: la prueba no retrasó `load`")

	# H-82a criterio 4 · resguardo: con lead.js presente sigue sin aviso aunque `load` tarde
	def test_con_lead_js_y_load_lento_sigue_sin_aviso(self):
		self.erp_con_horarios()
		self.lead_js_carga()
		self.contexto.route("**/__imagen-lenta.png*", lambda r: None)
		self.pagina.add_init_script(IMAGEN_LENTA)
		self.pagina.add_init_script(AVISO_VISTO)
		self.abrir("/")
		self.pagina.wait_for_function("() => { const a = document.getElementById('agenda'); return a && a.querySelector('.ag-dia'); }", timeout=5000)
		self.assertFalse(self.pagina.evaluate("window.__avisoVisto"), "Apareció el aviso con lead.js cargado")


class TestAvisoEnCelularChico(PruebaDeAgenda):
	ancho, alto = 320, 700

	MEDIDAS = """b => {
		const svg = b.querySelector('svg');
		const texto = [...b.childNodes].find(n => n.nodeType === 3 && n.textContent.trim());
		const r = document.createRange(); r.selectNodeContents(texto);
		const primero = [...r.getClientRects()].filter(x => x.width > 0).sort((p, q) => p.top - q.top || p.left - q.left)[0];
		const s = svg.getBoundingClientRect();
		return {
			separacion: primero.left - s.right,
			mismaFila: s.top < primero.bottom && s.bottom > primero.top,
			alto: b.getBoundingClientRect().height,
			svgIzq: s.left, svgDer: s.right, textoIzq: primero.left,
		};
	}"""

	# H-82a criterio 6 · el ícono queda junto al texto (≤ 12 px), en la misma fila, botón ≥ 44 px, sin desborde
	def test_icono_junto_al_texto_a_320_y_375(self):
		self.erp_con_horarios()
		self.lead_js_no_carga()
		for ancho in (320, 375):
			with self.subTest(ancho=ancho):
				self.pagina = self.contexto.new_page()
				self.pagina.set_viewport_size({"width": ancho, "height": self.alto})
				agenda = self.agenda_lista("/")
				boton = agenda.locator("a", has_text=BOTON)
				self.assertEqual(boton.count(), 1, "No hay botón de WhatsApp en el aviso")
				medidas = boton.evaluate(self.MEDIDAS)
				self.assertTrue(medidas["mismaFila"], f"El ícono no comparte fila con el primer renglón del texto: {medidas}")
				self.assertGreaterEqual(medidas["separacion"], 0, f"El texto empieza antes del borde del ícono: {medidas}")
				self.assertLessEqual(medidas["separacion"], 12, f"El ícono se separa del texto a {ancho} px: {medidas}")
				self.assertGreaterEqual(medidas["alto"], 44, f"Botón de menos de 44 px a {ancho} px")
				desborde = self.pagina.evaluate("document.documentElement.scrollWidth - window.innerWidth")
				self.assertLessEqual(desborde, 0, f"Hay desborde horizontal a {ancho} px")
				self.pagina.close()


if __name__ == "__main__":
	unittest.main()
