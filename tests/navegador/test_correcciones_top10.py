"""H-68B · correcciones del qa y el revisor sobre el top 10 de diseño (PR #68), a tamaño real.

Historia: specs/spec/historias/H-68B-correcciones-top10.md (repo privado univia-landing-specs).
"""

import unittest

from tests.estaticas import sitio
from tests.navegador.servidor import PruebaEnNavegador


def articulos() -> list[str]:
	return [sitio.ruta(p) for p in sitio.paginas() if sitio.ruta(p).startswith("/blog/") and sitio.ruta(p) != "/blog/"]


def luminancia(color: str) -> float:
	"""Luminancia relativa de `rgb(...)`, `rgba(...)` o `color(srgb r g b / a)`."""
	dentro = color[color.index("(") + 1 : color.index(")")]
	if dentro.startswith("srgb"):
		c = [float(x) for x in dentro.split("/")[0].split()[1:4]]
	else:
		c = [int(float(x)) / 255 for x in dentro.split(",")[:3]]
	c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
	return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contraste(a: str, b: str) -> float:
	la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
	return (la + 0.05) / (lb + 0.05)


FONDO_DETRAS = """(e) => {
	let n = e.parentElement;
	while (n) { const c = getComputedStyle(n).backgroundColor; if (c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') return c; n = n.parentElement; }
	return getComputedStyle(document.body).backgroundColor;
}"""


class TestInicioMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	def planes(self):
		p = self.abrir("/")
		p.wait_for_function("document.querySelectorAll('#plans .plan').length === 4")
		return p

	# Criterio 3 · RN-11: las filas compactas muestran los usuarios de cada plan
	def test_usuarios_visibles(self):
		p = self.planes()
		textos = p.evaluate("[...document.querySelectorAll('#plans .plan')].map(c => c.innerText)")
		usuarios = p.evaluate("window.__univia.PLANES.map(x => x.usuarios)")
		for texto, n in zip(textos, usuarios):
			with self.subTest(usuarios=n):
				self.assertIn(f"{n} usuarios", texto)

	# Criterio 6 (rechazo 2 del qa) · ningún «+ IVA» de las tarjetas empieza renglón, con pago mensual ni anual
	def test_iva_no_empieza_renglon_en_ningun_modo(self):
		p = self.planes()
		for modo in ("bill-m", "bill-y"):
			with self.subTest(modo=modo):
				p.click(f"#{modo}")
				p.wait_for_timeout(100)
				fallas = p.evaluate(
					"""() => {
						const fallas = [];
						for (const c of document.querySelectorAll('#plans .plan')) {
							const w = document.createTreeWalker(c, NodeFilter.SHOW_TEXT); let n;
							while ((n = w.nextNode())) {
								const s = n.data.replace(/ /g, ' ');
								let i = s.indexOf('+ IVA');
								while (i >= 0) {
									const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1);
									const caja = n.parentElement.getBoundingClientRect(), x = r.getBoundingClientRect().left;
									if (x - caja.left < 4) fallas.push(c.querySelector('h3').textContent + ': ' + n.parentElement.textContent);
									i = s.indexOf('+ IVA', i + 1);
								}
							}
						}
						return fallas;
					}"""
				)
				self.assertEqual(fallas, [], "«+ IVA» empieza renglón")

	# Criterio 6 · «+ IVA» no empieza renglón en la línea de activación
	def test_iva_no_empieza_renglon(self):
		p = self.planes()
		inicios = p.evaluate(
			"""() => [...document.querySelectorAll('#plans .plan .costo')].map(c => {
				const w = document.createTreeWalker(c, NodeFilter.SHOW_TEXT); let n;
				while ((n = w.nextNode())) {
					const i = n.data.indexOf('+ IVA'); if (i < 0) continue;
					const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1);
					return r.getBoundingClientRect().left - c.getBoundingClientRect().left;
				}
				return null;
			})"""
		)
		self.assertEqual(len(inicios), 4)
		for x in inicios:
			self.assertIsNotNone(x, "La línea de activación no dice «+ IVA»")
			self.assertGreater(x, 4, "«+ IVA» empieza un renglón nuevo")

	# Criterio 7 · las tarjetas del inicio son filas: el botón va a la derecha del precio
	def test_planes_en_filas(self):
		p = self.planes()
		filas = p.evaluate(
			"""[...document.querySelectorAll('#plans .plan')].map(c => {
				const b = c.querySelector('.btn').getBoundingClientRect(), pr = c.querySelector('.price').getBoundingClientRect();
				return [b.left > pr.left + pr.width / 2, c.offsetHeight];
			})"""
		)
		for derecha, alto in filas:
			self.assertTrue(derecha, "El botón no está a la derecha del precio")
			self.assertLess(alto, 240, f"La tarjeta mide {alto} px")

	# Criterio 7 · la oferta conserva «+ IVA» y no tiene botón lima
	def test_oferta_con_iva_sin_lima(self):
		p = self.abrir("/")
		oferta = p.locator(".hero .oferta")
		self.assertIn("+ IVA", oferta.inner_text())
		lima = oferta.evaluate("e => [...e.querySelectorAll('*')].some(x => getComputedStyle(x).backgroundColor === 'rgb(245, 255, 134)')")
		self.assertFalse(lima, "La oferta tiene un botón lima")

	# Criterio 4 · el calendario sigue antes de 7.000 px
	# H-MED2 (Joy, 2026-12-22): la fila de desarrollos a medida suma ~250 px; el tope base sube de 7.000 a 7.250.
	def test_calendario_antes_de_7000(self):
		p = self.planes()
		y = p.evaluate("document.getElementById('agenda').getBoundingClientRect().top + scrollY")
		self.assertLess(y, 7250, f"El calendario empieza a {y:.0f} px")

	# Criterio 5 y 7 · «Saltar al contenido» aparece con Tab y el contenido no queda bajo la cabecera
	def test_saltar_con_tab(self):
		p = self.abrir("/")
		p.keyboard.press("Tab")
		saltar = p.locator(".saltar")
		self.assertTrue(saltar.evaluate("e => e === document.activeElement"), "El primer Tab no cae en «Saltar al contenido»")
		caja = saltar.bounding_box()
		self.assertGreaterEqual(caja["y"], 0)
		self.assertLess(caja["y"], self.alto)
		p.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
		p.keyboard.press("Enter")
		p.wait_for_timeout(300)
		cabecera = p.evaluate("document.querySelector('header.top').getBoundingClientRect().bottom")
		destino = p.evaluate("document.querySelector('main').firstElementChild.querySelector('h1, .eyebrow').getBoundingClientRect().top")
		self.assertGreaterEqual(destino, cabecera - 1, "Tras saltar, el inicio del contenido queda bajo la cabecera")


class TestSaltarEscritorio(PruebaEnNavegador):
	# Criterio 5 y 7e a 1440 px · tras «Saltar al contenido» el foco pasa a main y nada queda bajo la cabecera
	def test_saltar_con_tab(self):
		for camino in ("/", "/blog/que-es-un-erp/"):
			with self.subTest(pagina=camino):
				p = self.abrir(camino)
				p.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
				p.keyboard.press("Tab")
				self.assertTrue(p.locator(".saltar").evaluate("e => e === document.activeElement"))
				p.keyboard.press("Enter")
				p.wait_for_timeout(300)
				self.assertEqual(p.evaluate("document.activeElement.tagName"), "MAIN", "El foco no pasa al contenido")
				cabecera = p.evaluate("document.querySelector('header.top, header').getBoundingClientRect().bottom")
				destino = p.evaluate("document.querySelector('main').getBoundingClientRect().top")
				self.assertGreaterEqual(destino, cabecera - 1, "Tras saltar, el contenido queda bajo la cabecera")


class TestArticulosMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	# Criterio 7 · marcador dentro y compartir de 44 px en los 7 artículos
	def test_marcador_y_compartir_en_todos(self):
		for camino in articulos():
			with self.subTest(pagina=camino):
				p = self.abrir(camino)
				self.assertEqual(p.locator(".faq summary").first.evaluate("e => getComputedStyle(e).listStylePosition"), "inside")
				medidas = p.evaluate("[...document.querySelectorAll('.share a, .share button')].map(e => {const r = e.getBoundingClientRect(); return Math.min(r.width, r.height);})")
				self.assertEqual(len(medidas), 3)
				self.assertTrue(all(m >= 44 for m in medidas), f"Compartir mide {medidas}")


class TestFocoVisible(PruebaEnNavegador):
	# Criterio 7 · el foco contrasta con lo que tiene detrás, también en la oferta y el «Demo» de la cabecera
	def test_foco_contrasta(self):
		casos = [("/", ".hero .oferta"), ("/", "header.top .nav-right .btn-primary"), ("/blog/que-es-un-erp/", ".inline-cta a"), ("/blog/", ".cta-band a")]
		for camino, selector in casos:
			with self.subTest(pagina=camino, elemento=selector):
				p = self.abrir(camino)
				el = p.locator(selector).first
				el.focus()
				p.keyboard.press("Shift+Tab")
				p.keyboard.press("Tab")
				estilo = el.evaluate("e => [getComputedStyle(e).outlineStyle, getComputedStyle(e).outlineColor]")
				self.assertNotEqual(estilo[0], "none", "Sin contorno de foco")
				fondo = el.evaluate(FONDO_DETRAS)
				self.assertGreaterEqual(contraste(estilo[1], fondo), 3, f"Foco {estilo[1]} sobre {fondo}")


if __name__ == "__main__":
	unittest.main()
