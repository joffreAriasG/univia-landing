"""Pendientes de diseño de los planes V4 en el navegador (H-DIS · RN-2 · RN-12 · CU-1 · ADR 0003).

Historia: specs/spec/historias/H-DIS-pendientes-diseno-v4.md (repo privado univia-landing-specs).
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador


class TestEscritorio(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# [H-V5] Se invierte (superada H-DIS criterio 1, decisión de Joy 2026-12-09): las etiquetas de «Personas» y «Por industria»
	# se ven igual que las de un plan, sin gris ni borde punteado (H-V5 criterio 7)
	def test_etiquetas_de_personas_e_industria_como_las_de_un_plan(self):
		self.abrir("/plataforma/")
		datos = self.pagina.evaluate("""() => {
			const tarjeta = n => [...document.querySelectorAll('.mods .mod')].find(a => a.querySelector('h3').textContent.trim() === n);
			const e = x => { const c = getComputedStyle(x);
				return {borde: c.borderTopStyle, cursiva: c.fontStyle, fondo: c.backgroundColor, color: c.color, relleno: c.padding}; };
			const filas = n => [...tarjeta(n).querySelectorAll('li')].map(li => ({texto: li.textContent.trim(), color: getComputedStyle(li).color,
				etiqueta: li.querySelector('i') ? e(li.querySelector('i')) : null, clase: li.querySelector('i') ? li.querySelector('i').className : null,
				fondoTarjeta: getComputedStyle(tarjeta(n)).backgroundColor}));
			return {referencia: filas('Finanzas')[0], personas: filas('Personas'), industria: filas('Por industria')}; }""")
		ref = datos["referencia"]
		for nombre in ("personas", "industria"):
			self.assertTrue(datos[nombre], f"No hay filas en la tarjeta {nombre}")
			for fila in datos[nombre]:
				with self.subTest(tarjeta=nombre, fila=fila["texto"]):
					self.assertIsNotNone(fila["etiqueta"], "La fila no tiene etiqueta de plan")
					self.assertEqual(fila["clase"], "", "La etiqueta lleva clase propia (estilo de «en camino»)")
					self.assertEqual(fila["etiqueta"], ref["etiqueta"], "La etiqueta no se ve como la de un plan")
					self.assertEqual(fila["color"], ref["color"], "La fila va en gris")
					self.assertEqual(fila["fondoTarjeta"], ref["fondoTarjeta"], "La tarjeta no se ve como las demás")

	# [H-V5] Se invierte (superada H-DIS criterio 2, decisión de Joy 2026-12-09): Next ya no lleva «Próximamente»; el borde
	# (línea divisoria) se exige al subtítulo del bloque de industrias de One (diseño H-V5 hallazgo 2)
	def test_one_separa_las_industrias_con_una_linea(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			borde = self.pagina.evaluate("""() => { const t = [...document.querySelectorAll('#plans *')]
				.find(e => e.children.length === 0 && e.textContent.trim() === 'Módulos por industria incluidos');
				return t ? parseFloat(getComputedStyle(t).borderTopWidth) : -1; }""")
			with self.subTest(pagina=camino):
				self.assertNotEqual(borde, -1, "One no muestra el subtítulo «Módulos por industria incluidos»")
				self.assertGreaterEqual(borde, 1, "El subtítulo de las industrias no tiene línea divisoria")

	# H-DIS criterio 8 · n.º 7 anterior
	def test_paquete_de_20_no_es_primario(self):
		self.abrir("/planes/")
		clases = self.pagina.get_attribute('[data-bolsa="paquete de 20 horas"]', "class")
		self.assertNotIn("btn-primary", clases)


class TestMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	# H-DIS criterio 3 · hallazgo 7
	def test_nota_de_activacion_corta(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			lineas = self.pagina.evaluate("""() => { const n = document.querySelector('.nota-activacion');
				return Math.round(n.getBoundingClientRect().height / parseFloat(getComputedStyle(n).lineHeight)); }""")
			with self.subTest(pagina=camino):
				self.assertLessEqual(lineas, 3)

	# H-DIS criterio 3 · el «*» lleva a la nota y «$X + IVA*» no se parte (2.ª ronda del disenador)
	def test_asterisco_enlaza_la_nota_y_el_costo_cabe(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			datos = self.pagina.evaluate("""() => [...document.querySelectorAll('#plans .costo')].map(c => {
				const a = c.querySelector('a.ast'), destino = a && document.querySelector(a.getAttribute('href'));
				return {destino: destino ? destino.className : null, alto: c.getBoundingClientRect().height,
					linea: parseFloat(getComputedStyle(c).lineHeight)}; })""")
			for i, d in enumerate(datos):
				with self.subTest(pagina=camino, tarjeta=i):
					self.assertEqual(d["destino"], "nota-activacion", "El «*» no lleva a la nota")
					if camino == "/":
						self.assertLess(d["alto"], d["linea"] * 1.5, "En el inicio la línea de costo se parte")

	# H-DIS criterio 3 · al tocar el «*» la nota no queda bajo la cabecera fija (2.ª ronda)
	def test_asterisco_deja_ver_la_nota(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan a.ast")
		self.pagina.click("#plans .plan a.ast")
		self.pagina.wait_for_timeout(900)
		nota, cabecera = self.pagina.evaluate("""() => [document.getElementById('nota-activacion').getBoundingClientRect().top,
			document.querySelector('header.top').getBoundingClientRect().bottom]""")
		self.assertGreaterEqual(nota, cabecera, "La nota queda tapada por la cabecera")

	# H-DIS criterio 5 · hallazgo 10
	def test_enlace_de_empresas_se_puede_tocar(self):
		self.abrir("/planes/")
		alto = self.pagina.evaluate("() => document.querySelector('.mas-empresas a').getBoundingClientRect().height")
		self.assertGreaterEqual(alto, 44)

	# H-DIS criterio 9 · n.º 12 anterior
	def test_whatsapp_no_tapa_los_botones(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			alto = self.pagina.evaluate("document.documentElement.scrollHeight")
			choques = []
			for y in range(0, alto, 120):
				self.pagina.evaluate(f"window.scrollTo(0, {y})")
				self.pagina.wait_for_timeout(60)
				choque = self.pagina.evaluate("""() => { const f = document.querySelector('.wa-float');
					if (!f || f.classList.contains('away')) return null; const a = f.getBoundingClientRect();
					for (const b of document.querySelectorAll('#plans .plan .btn, .hour-card .btn')) {
						const r = b.getBoundingClientRect(); if (!r.width) continue;
						if (r.left < a.right && r.right > a.left && r.top < a.bottom && r.bottom > a.top) return b.innerText.trim(); }
					return null; }""")
				if choque:
					choques.append(f"{y}: {choque}")
			with self.subTest(pagina=camino):
				self.assertEqual(choques, [], "El WhatsApp flotante tapa un botón")


if __name__ == "__main__":
	unittest.main()
