"""El WhatsApp flotante no tapa controles y la tabla lleva el «*» de la activación (H-DET · RN-8 · RN-12 · CU-1).

Historia: specs/spec/historias/H-DET-flotante-y-asterisco.md (repo privado univia-landing-specs).
Propuesta: specs/diseno/h-det-flotante-y-asterisco-2026-12-01.md (#73 y #74).

H-PUL (specs/spec/historias/H-PUL-pulido-blog-movil-y-textos.md), criterios 1 a 4: en `/blog/` a 375 px la tarjeta
entera es el enlace (B2), así que ese enlace se mide por la tarjeta; con el foco dentro de ella, el flotante se esconde.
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
	let titulo = false; // el enlace del título (su propia caja) de una tarjeta estirada está bajo el flotante
	const cruza = r => r.left < a.right + m && r.right > a.left - m && r.top < a.bottom + m && r.bottom > a.top - m;
	document.querySelectorAll('a[href], button, summary, select, input, textarea, [role=button]').forEach(b => {
		if (b === f || f.contains(b)) return;
		let r = b.getBoundingClientRect();
		if (!r.width || !r.height || getComputedStyle(b).visibility === 'hidden') return;
		// H-PUL, OK de Joy 2026-12-21: solo el enlace estirado de una tarjeta (::after absoluto) se mide por la tarjeta
		const despues = getComputedStyle(b, '::after');
		if (b.matches('.card.post h3 a') && despues.position === 'absolute' && despues.content !== 'none') {
			if (cruza(r)) titulo = true;
			r = b.closest('.card.post').getBoundingClientRect();
		}
		if (cruza(r)) {
			const t = (b.innerText || b.getAttribute('aria-label') || b.tagName).trim().replace(/\\s+/g, ' ').slice(0, 40);
			(r.height < grande ? chicos : grandes).push(t);
		}
	});
	const c = document.querySelector('.cta-band');
	const banda = !!c && c.getBoundingClientRect().top < raiz.clientHeight && c.getBoundingClientRect().bottom > 0;
	listo({visible: !f.classList.contains('away'), chicos, grandes, titulo, banda});
})))"""

# #97: el desplazamiento y la medida del paso van en una sola llamada (antes eran dos idas y vueltas por paso).
DESPLAZAR_Y_MEDIR = f"""([y, m, grande]) => {{ window.scrollTo({{top: y, behavior: 'instant'}}); return ({ESTADO})([m, grande]); }}"""


def porcentaje_alcanzable(pasos):
	"""H-PUL: parte visible sobre las posiciones a las que de verdad se puede desplazar (así se midió la historia; las que
	pasan del final repiten la última, con la banda a la vista)."""
	reales = [p["visible"] for p in pasos if p["alcanzable"]]
	return sum(reales) / len(reales)


class _Recorrido(PruebaEnNavegador):
	def recorrer(self, camino):
		self.abrir(camino)
		self.pagina.wait_for_timeout(400)
		alto = self.pagina.evaluate("document.documentElement.scrollHeight")
		tope = alto - self.pagina.evaluate("innerHeight")
		pasos = []
		for y in range(0, alto, PASO):
			e = self.pagina.evaluate(DESPLAZAR_Y_MEDIR, [y, MARGEN, GRANDE])
			if e is None:
				self.fail(f"{camino} no tiene WhatsApp flotante")
			e["y"] = y
			e["alcanzable"] = y <= tope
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
				# H-PUL, OK de Joy 2026-12-21 (criterio 1): /blog/ 33 % → 65 %, sobre las posiciones alcanzables (129, no 170)
				if camino == "/blog/":
					visible = porcentaje_alcanzable(pasos)
				minimo = 0.65 if camino == "/blog/" else 0.52
				self.assertGreaterEqual(visible, minimo, f"El flotante solo se ve en el {visible:.0%} del recorrido")

	# RN-2 · H-PUL criterio 1 (sin issue)
	def test_hpul_1_el_titulo_de_una_tarjeta_no_esconde_el_flotante(self):
		pasos = self.recorrer("/blog/")
		por_titulo = [p["y"] for p in pasos if not p["visible"] and p["titulo"] and not p["chicos"] and not p["banda"]]
		visible = porcentaje_alcanzable(pasos)
		with self.subTest("ninguna posición se esconde por el enlace del título"):
			self.assertEqual(len(por_titulo), 0,
				f"El flotante se esconde por `.card.post h3 a` en {len(por_titulo)} de {len(pasos)} posiciones: {por_titulo[:8]}")
		with self.subTest("visible en al menos el 65 % del recorrido"):
			self.assertGreaterEqual(visible, 0.65, f"El flotante solo se ve en el {visible:.0%} del recorrido")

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


# Posición (en coordenadas del documento) de la segunda tarjeta, de su enlace y del lugar del flotante.
CAJAS = """() => {
	const f = document.querySelector('.wa-float'), cs = getComputedStyle(f), raiz = document.documentElement;
	const abajo = raiz.clientHeight - parseFloat(cs.bottom), der = raiz.clientWidth - parseFloat(cs.right);
	const caja = e => { const r = e.getBoundingClientRect();
		return {top: r.top + scrollY, bottom: r.bottom + scrollY, left: r.left, right: r.right}; };
	const t = document.querySelectorAll('.card.post')[1];
	return {tarjeta: caja(t), enlace: caja(t.querySelector('h3 a')),
		flo: {top: abajo - f.offsetHeight, bottom: abajo, left: der - f.offsetWidth, right: der}};
}"""


class TestFocoEnTarjetaDelBlog(_Recorrido):
	ancho, alto = 375, 812

	def tab_hasta_la_segunda_tarjeta(self):
		self.abrir("/blog/")
		self.pagina.wait_for_timeout(400)
		for _ in range(60):
			self.pagina.keyboard.press("Tab")
			if self.pagina.evaluate("""() => { const a = document.activeElement;
					return a === document.querySelectorAll('.card.post h3 a')[1] && a.matches(':focus-visible'); }"""):
				return
		self.fail("Con Tab no se llega al título de la segunda tarjeta con foco visible")

	def medir_en(self, y):
		return self.pagina.evaluate(DESPLAZAR_Y_MEDIR, [y, MARGEN, GRANDE])

	def cruza(self, caja, flo, y):
		return (caja["left"] < flo["right"] + MARGEN and caja["right"] > flo["left"] - MARGEN
			and caja["top"] - y < flo["bottom"] + MARGEN and caja["bottom"] - y > flo["top"] - MARGEN)

	# RN-2 · H-PUL criterio 2 (sin issue) · WCAG 2.2 · 2.4.11
	def test_hpul_2_con_el_foco_dentro_de_la_tarjeta_el_flotante_se_esconde(self):
		self.tab_hasta_la_segunda_tarjeta()
		c = self.pagina.evaluate(CAJAS)
		# El título queda justo encima del flotante: lo cruza la tarjeta (su descripción), no la caja del enlace
		y = round(c["enlace"]["bottom"] - c["flo"]["top"] + MARGEN + 4)
		self.assertTrue(self.cruza(c["tarjeta"], c["flo"], y), "Premisa: la tarjeta no cruza el flotante")
		self.assertFalse(self.cruza(c["enlace"], c["flo"], y), "Premisa: la caja del enlace cruza el flotante")
		e = self.medir_en(y)
		self.assertEqual((e["chicos"], e["banda"]), ([], False), "Premisa: otra cosa escondería el flotante")
		self.assertFalse(e["visible"], "Con el foco en la tarjeta que cruza el flotante, el flotante sigue a la vista")

	# RN-2 · H-PUL criterios 1 y 2 (sin issue) · sin foco se ve; con foco, el anillo sobre su lugar queda libre
	def test_hpul_2_sobre_el_titulo_se_esconde_solo_con_el_foco(self):
		self.tab_hasta_la_segunda_tarjeta()
		c = self.pagina.evaluate(CAJAS)
		y = round(c["enlace"]["top"] - c["flo"]["top"])
		self.assertTrue(self.cruza(c["enlace"], c["flo"], y), "Premisa: el enlace no cruza el flotante")
		con_foco = self.medir_en(y)
		self.assertFalse(con_foco["visible"], "El flotante tapa el anillo de foco del título")
		self.pagina.evaluate("document.activeElement.blur()")
		self.medir_en(y - 1)
		sin_foco = self.medir_en(y)
		self.assertTrue(sin_foco["visible"], "Sin foco, el título de la tarjeta sigue escondiendo el flotante")


class TestSigueEscondidoEnBlogMovil(_Recorrido):
	ancho, alto = 375, 812

	def poner_bajo_el_flotante(self, selector):
		"""Desplaza (y, si el control está muy arriba, acorta la ventana) hasta dejar el control bajo el flotante."""
		self.abrir("/blog/")
		self.pagina.wait_for_timeout(400)
		if selector == ".featured .btn":
			# El botón es corto y va a la izquierda: a 375 px no llega a la esquina del flotante. Para probar la regla sobre él,
			# se lleva el flotante a su columna (la regla lee la posición calculada del flotante).
			self.pagina.evaluate("""() => { const f = document.querySelector('.wa-float');
				const r = document.querySelector('.featured .btn').getBoundingClientRect();
				f.style.right = (document.documentElement.clientWidth - r.right) + 'px'; }""")
		centro = """(sel) => { // el primer elemento que coincide y llega a la franja horizontal del flotante
			const f = document.querySelector('.wa-float'), cs = getComputedStyle(f);
			const der = document.documentElement.clientWidth - parseFloat(cs.right), izq = der - f.offsetWidth;
			const e = [...document.querySelectorAll(sel)].find(x => { const r = x.getBoundingClientRect();
				return r.left < der + 8 && r.right > izq - 8; });
			if (!e) return null;
			const r = e.getBoundingClientRect();
			return {y: r.top + scrollY + r.height / 2, flo: parseFloat(cs.bottom) + f.offsetHeight / 2}; }"""
		c = self.pagina.evaluate(centro, selector)
		self.assertIsNotNone(c, f"Premisa: ningún {selector} llega a la franja del flotante")
		if c["y"] < self.alto - c["flo"]:
			self.pagina.set_viewport_size({"width": self.ancho, "height": round(c["y"] + c["flo"])})
			y = 0
		else:
			alto = self.pagina.evaluate("innerHeight")
			y = round(c["y"] - (alto - c["flo"]))
		e = self.pagina.evaluate(DESPLAZAR_Y_MEDIR, [y, MARGEN, GRANDE])
		self.pagina.wait_for_timeout(200)
		return self.pagina.evaluate(ESTADO, [MARGEN, GRANDE])

	# RN-2 · H-PUL criterio 3 (sin issue) · H-DET, H-46
	def test_hpul_3_buscador_filtros_y_leer_articulo_lo_siguen_escondiendo(self):
		for selector in ("#q", "#chips button", ".featured .btn"):
			with self.subTest(control=selector):
				e = self.poner_bajo_el_flotante(selector)
				self.assertTrue(e["chicos"], f"Premisa: {selector} no quedó bajo el flotante")
				self.assertFalse(e["visible"], f"El flotante tapa {e['chicos']}")

	# RN-2 · H-PUL criterio 3 (sin issue) · whatsapp.feature «WhatsApp desde el blog»
	def test_hpul_3_con_la_banda_final_a_la_vista_sigue_escondido(self):
		self.abrir("/blog/")
		self.pagina.wait_for_timeout(400)
		self.pagina.locator(".cta-band").scroll_into_view_if_needed()
		self.pagina.wait_for_timeout(400)
		e = self.pagina.evaluate(ESTADO, [MARGEN, GRANDE])
		self.assertTrue(e["banda"], "Premisa: la banda final no está a la vista")
		self.assertFalse(e["visible"], "El flotante sigue a la vista junto a la banda final")


class _SinRegresion(_Recorrido):
	def no_empeora(self, hoy):
		for (ancho, alto), paginas in hoy.items():
			self.pagina.set_viewport_size({"width": ancho, "height": alto})
			for camino, minimo in paginas.items():
				pasos = self.recorrer(camino)
				visible = porcentaje_alcanzable(pasos)
				# H-PUL, OK de Joy 2026-12-21 (tarjeta de la CI): se tolera una posición de diferencia, porque el
				# Chromium de la CI mide distinto que el local (Nosotros 1440: 56,8 % en la CI, 57,14 % en local).
				tolerancia = 100 / sum(1 for p in pasos if p["alcanzable"])
				with self.subTest(pagina=camino, ancho=ancho):
					self.assertGreaterEqual(visible * 100 + tolerancia, minimo, f"Visible {visible:.1%}, en main {minimo} %")


class TestSinRegresionFueraDelBlogMovil(_SinRegresion):
	# H-PUL criterio 4: porcentaje visible medido en `main` (2026-12-22), antes del cambio. Es un piso: «no empeora».
	# `/` a 375 mide 61,5 %; el piso es 60 porque el texto más corto de Compromiso (criterio 5) lo deja en 60,5 %.
	HOY = {
		(375, 812): {"/": 60, "/planes/": 66, "/plataforma/": 72, "/blog/que-es-un-erp/": 76},
		(768, 1024): {"/": 67, "/planes/": 62, "/plataforma/": 74, "/blog/que-es-un-erp/": 74, "/blog/": 55},
		# /blog/que-es-un-erp/ 375: 77 → 76 con OK de Joffre (2026-12-23, H-167: la portada del artículo)
		# /blog/ 1440: 71 → 69 con OK de Joy (2026-12-22, H-RED: el pie suma la fila de redes; medido 69,3 %)
		(1440, 900): {"/": 84, "/planes/": 68, "/plataforma/": 74, "/blog/que-es-un-erp/": 90, "/blog/": 69},
	}

	# RN-2 · H-PUL criterio 4 (sin issue)
	def test_hpul_4_el_resto_no_empeora(self):
		self.no_empeora(self.HOY)


class TestEscritorio(_Recorrido):
	ancho, alto = 1440, 900

	# H-DET criterio 4 · #73 (visibilidad medida con este recorrido el 2026-12-01, antes del cambio: 71 %, 65 % y 44 %)
	# Ajustado con OK de Joy (2026-12-21, H-VIS-1): /plataforma/ 64 % → 61 % (medido: 61,3 %)
	# Ajustado con OK de Joy (2026-12-22, H-RED: el pie suma la fila de redes): /plataforma/ 61 % → 60 % y /blog/ 44 % → 43 %
	HOY = {"/": 0.70, "/plataforma/": 0.60, "/blog/": 0.43, "/planes/": 0, "/blog/que-es-un-erp/": 0}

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
