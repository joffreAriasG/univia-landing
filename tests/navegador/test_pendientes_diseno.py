"""Pendientes de diseño de los planes V4 en el navegador (H-DIS · RN-2 · RN-12 · CU-1 · ADR 0003).

Historia: specs/spec/historias/H-DIS-pendientes-diseno-v4.md (repo privado univia-landing-specs).
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador


class TestEscritorio(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-DIS criterio 1 · hallazgo 5
	def test_proximamente_no_se_ve_como_un_plan(self):
		self.abrir("/plataforma/")
		estilos = self.pagina.evaluate("""() => {
			const e = s => { const x = document.querySelector(s); if (!x) return null; const c = getComputedStyle(x);
				return {borde: c.borderTopStyle, cursiva: c.fontStyle, fondo: c.backgroundColor}; };
			return {plan: e('.mod li i:not(.pronto)'), pronto: e('.mod li i.pronto')}; }""")
		self.assertIsNotNone(estilos["pronto"], "No hay etiqueta `.pronto` en /plataforma/")
		self.assertNotEqual(estilos["plan"], estilos["pronto"], "«Próximamente» se ve igual que la etiqueta de un plan")

	# H-DIS criterio 2 · hallazgo 6
	def test_next_separa_proximamente_con_una_linea(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			borde = self.pagina.evaluate("""() => { const t = document.querySelector('#plans .pronto-titulo');
				return t ? parseFloat(getComputedStyle(t).borderTopWidth) : 0; }""")
			with self.subTest(pagina=camino):
				self.assertGreaterEqual(borde, 1, "«Próximamente» no tiene línea divisoria")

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
