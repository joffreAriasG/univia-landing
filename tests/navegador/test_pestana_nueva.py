"""H-82b · los enlaces de WhatsApp avisan que abren otra pestaña (univia-landing#82, criterio 5 · WCAG 3.2.5 y 2.5.3).

Escenario: whatsapp.feature «los enlaces de WhatsApp avisan que abren otra pestaña». Texto: specs/textos/h82b-pestana-nueva.md.
Se prueba en el navegador porque `landing.js`, `articulo.js` y `agenda.js` arman el `href` y el aviso al cargar.
El ERP está simulado y `lead.js` no carga (así sale el aviso de agenda); ninguna prueba crea leads (ADR 0007).
"""

import unittest

from tests.estaticas import sitio
from tests.navegador.test_agenda_aviso import PAGINAS as PAGINAS_CON_AGENDA
from tests.navegador.test_agenda_aviso import PruebaDeAgenda

AVISO = "(se abre en una pestaña nueva)"

# Por cada `a[target=_blank]` con `wa.me`: nombre accesible (aria-label o contenido, sin ícono aria-hidden),
# texto visible (sin lo que está recortado a ≤1 px) y si el aviso queda a la vista.
MEDIR = r"""() => {
  const norm = (t) => (t || '').replace(/\s+/g, ' ').trim();
  const oculto = (e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return (r.width <= 1 && r.height <= 1) || (s.clip && s.clip !== 'auto' && s.position === 'absolute') || (s.clipPath && s.clipPath !== 'none'); };
  const texto = (n, solo_visible) => {
    if (n.nodeType === 3) return n.textContent;
    if (n.nodeType !== 1 || n.getAttribute('aria-hidden') === 'true') return '';
    if (solo_visible && oculto(n)) return '';
    return Array.from(n.childNodes).map((h) => texto(h, solo_visible)).join('');
  };
  return Array.from(document.querySelectorAll('a[target="_blank"]')).filter((a) => a.href.includes('wa.me')).map((a) => {
    const etiqueta = a.getAttribute('aria-label');
    const nombre = norm(etiqueta !== null && etiqueta !== '' ? etiqueta : texto(a, false));
    const visible = norm(texto(a, true));
    const aviso_a_la_vista = Array.from(a.querySelectorAll('*')).some((e) => e.textContent.includes('pestaña nueva') && !oculto(e));
    return {id: a.id, clase: a.className, nombre, visible, aviso_a_la_vista, con_etiqueta: etiqueta !== null && etiqueta !== ''};
  });
}"""


class TestAvisoPestanaNueva(PruebaDeAgenda):
	def enlaces_a_whatsapp(self, camino: str) -> list[dict]:
		self.erp_con_horarios()
		self.lead_js_no_carga()
		self.abrir(camino)
		self.pagina.wait_for_load_state("load")
		if camino in PAGINAS_CON_AGENDA:  # el aviso de agenda se crea por JS al terminar el HTML
			self.pagina.wait_for_selector("#agenda a.ag-wa", timeout=8000)
		if camino.startswith("/blog/") and camino != "/blog/":  # `articulo.js` arma el `href` de compartir
			self.pagina.wait_for_function("() => { const a = document.getElementById('sh-wa'); return !!a && a.href.includes('wa.me'); }", timeout=5000)
		self.pagina.wait_for_function("() => !document.querySelector('.js-wa[href=\"#\"]')", timeout=5000)  # `landing.js` puso el `wa.me`
		return self.pagina.evaluate(MEDIR)

	# H-82b criterio 5 · «los enlaces de WhatsApp avisan que abren otra pestaña»
	def test_todo_enlace_de_whatsapp_en_pestana_nueva_lo_avisa_en_su_nombre(self):
		paginas = [sitio.ruta(p) for p in sitio.paginas()]
		self.assertEqual(len(paginas), 13, "Se esperaban las 13 páginas del sitio")  # [H-NOS] 12 + /nosotros/
		hallados = {"compartir": 0, "agenda": 0, "otros": 0}
		for camino in paginas:
			enlaces = self.enlaces_a_whatsapp(camino)
			for e in enlaces:
				hallados["compartir" if e["id"] == "sh-wa" else "agenda" if "ag-wa" in e["clase"] else "otros"] += 1
				with self.subTest(pagina=camino, enlace=e["id"] or e["clase"] or e["nombre"]):
					self.assertTrue(e["nombre"].endswith(" " + AVISO), f"El nombre accesible no termina en «{AVISO}»: {e['nombre']!r}")
					self.assertEqual(e["nombre"].count(AVISO), 1, f"El aviso debe aparecer una sola vez: {e['nombre']!r}")
					base = e["nombre"].removesuffix(AVISO).strip()
					self.assertLessEqual(e["nombre"].count("WhatsApp"), max(base.count("WhatsApp"), 1), f"«WhatsApp» repetido: {e['nombre']!r}")
					self.assertFalse(e["aviso_a_la_vista"], "El aviso se ve en el botón: debe estar oculto (sr-only)")
					self.assertNotIn("pestaña nueva", e["visible"], f"El texto visible cambió: {e['visible']!r}")
					if not e["con_etiqueta"]:  # con texto visible: el nombre empieza con lo que se ve (WCAG 2.5.3)
						self.assertEqual(e["nombre"], f"{e['visible']} {AVISO}", "El nombre debe ser el texto visible más el aviso")
					else:
						self.assertTrue(e["nombre"].startswith(e["visible"]), "La etiqueta debe empezar por el texto visible")
		self.assertEqual(hallados["compartir"], 7, "Se esperaban los 7 «Compartir por WhatsApp» de los artículos")
		self.assertEqual(hallados["agenda"], 4, "Se esperaba el enlace del aviso de agenda en inicio, planes, plataforma y nosotros")  # [H-NOS] 3 → 4 (OK de Joy, 2026-12-13)
		self.assertGreaterEqual(hallados["otros"], 23, "Se esperaban al menos los 23 enlaces estáticos (botones y flotante)")


if __name__ == "__main__":
	unittest.main()
