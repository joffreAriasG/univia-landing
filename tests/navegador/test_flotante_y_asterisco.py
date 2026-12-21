"""El WhatsApp flotante no tapa controles y la tabla lleva el «*» de la activación (H-DET · RN-8 · RN-12 · CU-1).

Historia: specs/spec/historias/H-DET-flotante-y-asterisco.md (repo privado univia-landing-specs).
Propuesta: specs/diseno/h-det-flotante-y-asterisco-2026-12-01.md (#73 y #74).
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

PAGINAS = ("/", "/planes/", "/plataforma/", "/blog/", "/blog/que-es-un-erp/")
PASO = 20
MARGEN = 8
GRANDE = 120  # px: pósteres de video y portadas del blog no esconden el flotante

# Un paso del recorrido: si el flotante está visible y qué controles quedan bajo su lugar (visible o no).
ESTADO = """([m, grande]) => new Promise(listo => requestAnimationFrame(() => requestAnimationFrame(() => {
	const f = document.querySelector('.wa-float');
	if (!f) return listo(null);
	const cs = getComputedStyle(f), raiz = document.documentElement;
	const der = raiz.clientWidth - parseFloat(cs.right), abajo = raiz.clientHeight - parseFloat(cs.bottom);
	const a = {left: der - f.offsetWidth, right: der, top: abajo - f.offsetHeight, bottom: abajo};
	const chicos = [], grandes = [];
	document.querySelectorAll('a[href], button, summary, select, input, textarea, [role=button]').forEach(b => {
		if (b === f || f.contains(b)) return;
		const r = b.getBoundingClientRect();
		if (!r.width || !r.height || getComputedStyle(b).visibility === 'hidden') return;
		if (r.left < a.right + m && r.right > a.left - m && r.top < a.bottom + m && r.bottom > a.top - m) {
			const t = (b.innerText || b.getAttribute('aria-label') || b.tagName).trim().replace(/\\s+/g, ' ').slice(0, 40);
			(r.height < grande ? chicos : grandes).push(t);
		}
	});
	listo({visible: !f.classList.contains('away'), chicos, grandes});
})))"""

# #97: el desplazamiento y la medida del paso van en una sola llamada (antes eran dos idas y vueltas por paso).
DESPLAZAR_Y_MEDIR = f"""([y, m, grande]) => {{ window.scrollTo({{top: y, behavior: 'instant'}}); return ({ESTADO})([m, grande]); }}"""


class _Recorrido(PruebaEnNavegador):
	def recorrer(self, camino):
		self.abrir(camino)
		self.pagina.wait_for_timeout(400)
		alto = self.pagina.evaluate("document.documentElement.scrollHeight")
		pasos = []
		for y in range(0, alto, PASO):
			e = self.pagina.evaluate(DESPLAZAR_Y_MEDIR, [y, MARGEN, GRANDE])
			if e is None:
				self.fail(f"{camino} no tiene WhatsApp flotante")
			e["y"] = y
			pasos.append(e)
		return pasos


class TestMovil(_Recorrido):
	ancho, alto = 375, 812

	# H-DET criterios 1 y 2 · #73
	def test_flotante_no_tapa_controles_y_se_sigue_viendo(self):
		for camino in PAGINAS:
			pasos = self.recorrer(camino)
			choques = [f"{p['y']}: {p['chicos']}" for p in pasos if p["visible"] and p["chicos"]]
			visible = sum(p["visible"] for p in pasos) / len(pasos)
			with self.subTest(pagina=camino):
				self.assertEqual(choques[:8], [], f"El WhatsApp flotante tapa controles en {len(choques)} pasos")
				# Ajustado con OK de Joy (2026-12-21, H-VIS-1): 55 % → 52 % (medido en /: 54,8 %)
				# Ajustado con OK de Joy (2026-12-21, H-VIS-4): /blog/ 52 % → 33 % (medido: 33,5 %). Con la tarjeta horizontal
				# (criterio 4.3) las portadas grandes pasan a miniatura y los títulos ocupan el lugar del flotante.
				minimo = 0.33 if camino == "/blog/" else 0.52
				self.assertGreaterEqual(visible, minimo, f"El flotante solo se ve en el {visible:.0%} del recorrido")

	# H-DET criterio 3 · #73
	def test_flotante_visible_sobre_portadas_y_videos(self):
		vistos = 0
		for camino in ("/", "/blog/"):
			for p in self.recorrer(camino):
				if p["grandes"] and not p["chicos"]:
					vistos += 1
					with self.subTest(pagina=camino, y=p["y"]):
						self.assertTrue(p["visible"], f"Se esconde sobre {p['grandes']}")
		self.assertGreater(vistos, 0, "El recorrido no pasó por ninguna portada o póster")

	# H-DET criterio 1 · #73 (qa): abrir el menú o una pregunta sin desplazar también revisa el flotante
	def test_flotante_al_abrir_menu_o_pregunta(self):
		for camino, accion in (("/", "#burger"), ("/blog/", "#burger"), ("/", "details:not([open]) summary")):
			self.abrir(camino)
			self.pagina.wait_for_timeout(400)
			if accion.startswith("details"):
				self.pagina.locator(accion).first.scroll_into_view_if_needed()
				self.pagina.wait_for_timeout(200)
			self.pagina.locator(accion).first.click()
			self.pagina.wait_for_timeout(700)
			e = self.pagina.evaluate(ESTADO, [MARGEN, GRANDE])
			with self.subTest(pagina=camino, accion=accion):
				self.assertFalse(e["visible"] and e["chicos"], f"Tapa {e['chicos']}")

	# H-DET criterio 1 · #73 (qa, ronda 2): cerrar el menú con Escape también revisa el flotante
	def test_flotante_al_cerrar_menu_con_escape(self):
		for camino in ("/blog/que-es-un-erp/", "/"):
			self.abrir(camino)
			self.pagina.wait_for_timeout(400)
			self.pagina.click("#burger")
			self.pagina.wait_for_timeout(300)
			self.pagina.keyboard.press("Escape")
			self.pagina.wait_for_timeout(700)
			e = self.pagina.evaluate(ESTADO, [MARGEN, GRANDE])
			with self.subTest(pagina=camino):
				self.assertFalse(e["visible"] and e["chicos"], f"Tapa {e['chicos']}")

	# H-DET criterio 7 · #74
	def test_asterisco_de_la_tabla_sigue_a_la_vista_al_deslizar(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plan-table tr")
		ast = self.pagina.locator("#plan-table th a.ast")
		self.assertEqual(ast.count(), 1, "La etiqueta de la fila de activación no lleva «*»")
		ast.scroll_into_view_if_needed()
		self.pagina.evaluate("""() => { let e = document.querySelector('#plan-table');
			while (e && e.scrollWidth <= e.clientWidth) e = e.parentElement; if (e) e.scrollLeft = e.scrollWidth; }""")
		dentro = self.pagina.evaluate("""() => { const r = document.querySelector('#plan-table th a.ast').getBoundingClientRect();
			return r.width > 0 && r.left >= 0 && r.right <= document.documentElement.clientWidth; }""")
		self.assertTrue(dentro, "Con la tabla deslizada, el «*» queda fuera de la pantalla")


class TestEscritorio(_Recorrido):
	ancho, alto = 1440, 900

	# H-DET criterio 4 · #73 (visibilidad medida con este recorrido el 2026-12-01, antes del cambio: 71 %, 65 % y 44 %)
	# Ajustado con OK de Joy (2026-12-21, H-VIS-1): /plataforma/ 64 % → 61 % (medido: 61,3 %)
	HOY = {"/": 0.70, "/plataforma/": 0.61, "/blog/": 0.44, "/planes/": 0, "/blog/que-es-un-erp/": 0}

	def test_flotante_en_escritorio(self):
		for camino, minimo in self.HOY.items():
			pasos = self.recorrer(camino)
			choques = [f"{p['y']}: {p['chicos']}" for p in pasos if p["visible"] and p["chicos"]]
			visible = sum(p["visible"] for p in pasos) / len(pasos)
			with self.subTest(pagina=camino):
				self.assertEqual(choques[:8], [])
				self.assertGreaterEqual(visible, minimo, f"Visible {visible:.0%}, hoy {minimo:.0%}")

	# H-DET criterio 6 · #74
	def test_fila_de_activacion_lleva_un_asterisco(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plan-table tr")
		fila = self.pagina.evaluate("""() => { const tr = [...document.querySelectorAll('#plan-table tr')]
			.find(t => t.querySelector('th').innerText.startsWith('Activación'));
			return tr && {th: [...tr.querySelectorAll('th a.ast')].map(a => a.getAttribute('href')),
				td: tr.querySelectorAll('td a.ast').length, tdTexto: [...tr.querySelectorAll('td')].some(t => t.innerText.includes('*'))}; }""")
		self.assertIsNotNone(fila, "No hay fila de activación")
		self.assertEqual(fila["th"], ["#nota-activacion"])
		self.assertEqual((fila["td"], fila["tdTexto"]), (0, False), "Una celda lleva «*»")


class _Salto:
	# H-DET criterio 8 · #74
	def test_asterisco_de_la_tabla_muestra_nota_y_fila(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plan-table th a.ast", timeout=3000)
		self.pagina.click("#plan-table th a.ast")
		self.pagina.wait_for_timeout(400)
		vista = self.pagina.evaluate("""() => { const alto = document.documentElement.clientHeight,
			dentro = e => { const r = e.getBoundingClientRect(); return r.top >= 0 && r.bottom <= alto; };
			const fila = document.querySelector('#plan-table th a.ast').closest('tr');
			return {nota: dentro(document.getElementById('nota-activacion')), fila: dentro(fila)}; }""")
		self.assertEqual(vista, {"nota": True, "fila": True})


class TestSaltoMovil(_Salto, PruebaEnNavegador):
	ancho, alto = 375, 812


class TestSaltoEscritorio(_Salto, PruebaEnNavegador):
	ancho, alto = 1440, 900


if __name__ == "__main__":
	unittest.main()
