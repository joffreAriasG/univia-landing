"""Los planes se ven sin JavaScript (H-156, univia-landing#156 · RN-1, RN-8, RN-11, RN-12 · CU-1 · ADR 0003).

Historia: specs/spec/historias/H-156-planes-en-el-html.md (repo privado univia-landing-specs), criterios 1 a 5, 7, 9 y 10.
Escenarios: precios.feature «las tarjetas no mueven la página al cargar» y los propuestos A, B y C de la historia.
La red externa va bloqueada (servidor.py): ningún lead ni petición al ERP.
"""

import unittest

from tests.estaticas import sitio
from tests.estaticas.test_modulos import lista_en_planes
from tests.navegador import test_planes_sin_saltos as saltos  # el módulo, para no volver a correr sus clases
from tests.navegador.servidor import PruebaEnNavegador

PAGINAS = ("/", "/planes/")
ANCHOS = ((375, 812), (1440, 900))

# Filas de la tabla como texto, igual con o sin JavaScript.
TABLA = """() => [...document.querySelectorAll('#plan-table tr')].map(tr =>
	[tr.className, ...[...tr.children].map(c => c.textContent.replace(/\\s+/g, ' ').trim())])"""

# Criterio 7 · «Marcado equivalente»: mismo árbol (etiquetas, atributos ordenados y texto). El texto se normaliza:
# los saltos de línea con su sangría (formato del HTML escrito) se quitan, los demás espacios seguidos valen uno y los
# nodos de solo espacios no cuentan. `servido` sale del HTML tal como lo entrega el servidor (DOMParser no corre scripts).
CANONICOS = """async () => {
	const limpio = t => t.replace(/[ \\t\\r]*\\n\\s*/g, '').replace(/[ \\t]+/g, ' ');
	const canon = n => {
		if (n.nodeType === 3) return limpio(n.nodeValue);
		const at = [...n.attributes].map(a => [a.name, a.value]).sort((a, b) => a[0] < b[0] ? -1 : 1);
		const hijos = [];
		for (const h of n.childNodes) {
			if (h.nodeType !== 1 && h.nodeType !== 3) continue;
			const c = canon(h);
			if (typeof c === 'string') {
				if (!c.trim()) continue;
				if (typeof hijos[hijos.length - 1] === 'string') { hijos[hijos.length - 1] += c; continue; }
			}
			hijos.push(c);
		}
		return [n.localName, at, hijos];
	};
	const servido = new DOMParser().parseFromString(await (await fetch(location.href, {cache: 'no-store'})).text(), 'text/html');
	const foto = d => ['plans', 'plan-table'].map(id => d.getElementById(id)).map(e => e ? canon(e) : null);
	return {servido: foto(servido), pintado: foto(document)};
}"""

HREFS = "() => [...document.querySelectorAll('#plans .plan a.btn')].map(a => a.getAttribute('href'))"


def nombres() -> list[str]:
	import re
	return re.findall(r"\{id:'\w+', nombre:'([^']*)'", sitio.bloque_planes())


def usuarios() -> list[str]:
	import re
	return re.findall(r"\busuarios:(\d+)", sitio.bloque_planes())


class _Base(PruebaEnNavegador):
	def nueva(self, ancho: int, alto: int, js: bool = True, sin_landing: bool = False):
		"""Contexto propio con el mismo bloqueo de red. `sin_landing`: landing.js no llega (la primera pintura)."""
		contexto = self.navegador.new_context(viewport={"width": ancho, "height": alto}, java_script_enabled=js)
		self.addCleanup(contexto.close)
		contexto.route("**/*", self._solo_local)
		if sin_landing:
			contexto.route("**/assets/js/landing.js*", lambda ruta: ruta.abort())
		self.pagina = contexto.new_page()
		return self.pagina

	def cargar(self, camino: str, ancho: int = 1440, alto: int = 900, **opciones):
		self.nueva(ancho, alto, **opciones)
		respuesta = self.pagina.goto(self.base + camino, wait_until="load")
		self.assertLess(respuesta.status, 400, f"{camino} responde {respuesta.status}")
		return self.pagina

	def cuatro_tarjetas(self, donde: str):
		cartas = self.pagina.locator("#plans article.plan")
		self.assertEqual(cartas.count(), 4, f"{donde}: deben verse 4 tarjetas de planes y hay {cartas.count()}")
		return [cartas.nth(i) for i in range(4)]


class TestSinJavaScript(_Base):
	# H-156 · control: de verdad no corre JavaScript (landing.js reescribiría #bill-y)
	def test_control_el_contexto_no_corre_js(self):
		self.cargar("/", js=False)
		self.assertEqual(self.pagina.evaluate("document.getElementById('bill-y').textContent"), "Pago anual (con descuento)")

	# RN-1 · RN-8 · RN-11 · RN-12 · H-156 criterios 1 y 3
	def test_1_y_3_se_ven_las_4_tarjetas_con_sus_cifras(self):
		modulos, industrias = lista_en_planes("modulos"), lista_en_planes("industrias")
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.cargar(camino, js=False)
				cartas = self.cuatro_tarjetas(f"{camino} sin JavaScript")
				for i, (ident, p) in enumerate(sitio.planes().items()):
					self.assertTrue(cartas[i].is_visible(), f"{camino} {ident}: la tarjeta no se ve")
					visto = " ".join(cartas[i].inner_text().split()).lower()  # inner_text: solo lo visible
					esperados = [
						nombres()[i], f"{sitio.usd(p['mensual'])} al mes + IVA", "Costo de implementación", "$0,00",
						f"Activación: {sitio.usd(p['activacion'])} + IVA", f"{usuarios()[i]} usuarios · 1 empresa (RUC)",
						f"{int(p['horasActivacion'])} h de activación", *modulos[ident], *industrias[ident],
					]
					for esperado in esperados:
						self.assertIn(esperado.lower(), visto, f"{camino} {ident}: no se ve «{esperado}»")

	# H-156 criterio 3 · en el celular la tarjeta del inicio es compacta: lo demás está en el HTML pero no a la vista
	def test_3_en_el_celular_la_tarjeta_del_inicio_es_compacta(self):
		self.cargar("/", 375, 812, js=False)
		cartas = self.cuatro_tarjetas("/ sin JavaScript a 375 px")
		for i, carta in enumerate(cartas):
			with self.subTest(tarjeta=i):
				for visible in ("h3", ".price", ".arranque", ".datos li:first-child", "a.btn"):
					self.assertTrue(carta.locator(visible).is_visible(), f"No se ve {visible}")
				ocultos = [".for", ".datos li:nth-child(2)", ".cola > ul:not(.datos):not(.industrias)"]
				if i == 3:
					ocultos += [".grupo-titulo", ".industrias", ".industrias-cierre"]
				for oculto in ocultos:
					self.assertEqual(carta.locator(oculto).count(), 1, f"{oculto} debe venir en el HTML")
					self.assertFalse(carta.locator(oculto).is_visible(), f"{oculto} no debe verse en el celular")

	# RN-1 · RN-8 · H-156 criterio 2 · la tabla sin JavaScript es la misma que con JavaScript
	def test_2_la_tabla_es_la_misma_que_con_javascript(self):
		con_js = self.cargar("/planes/").evaluate(TABLA)
		self.assertEqual(len(con_js), 10, "Control: con JavaScript la tabla tiene 10 filas")
		sin_js = self.cargar("/planes/", js=False).evaluate(TABLA)
		self.assertEqual(len(sin_js), len(con_js), f"Sin JavaScript la tabla tiene {len(sin_js)} filas y con JavaScript {len(con_js)}")
		self.assertEqual(sin_js, con_js)
		self.assertTrue(self.pagina.locator("#plan-table").is_visible())

	# CU-1 · H-156 criterio 4 · el selector mensual/anual no se ve, no ocupa sitio ni recibe foco
	def test_4_sin_js_el_selector_no_se_ve_ni_recibe_foco(self):
		for camino in PAGINAS:
			for ancho, alto in ANCHOS:
				with self.subTest(pagina=camino, ancho=ancho):
					self.cargar(camino, ancho, alto, js=False)
					self.assertFalse(self.pagina.locator(".billing").is_visible(), "El selector de pago se ve sin JavaScript")
					self.assertEqual(self.pagina.evaluate("document.querySelector('.billing').getClientRects().length"), 0,
						"El selector oculto sigue ocupando su espacio")
					for boton in ("bill-m", "bill-y"):
						enfocado = self.pagina.evaluate(
							f"(() => {{ const b = document.getElementById('{boton}'); b.focus(); return document.activeElement === b; }})()")
						self.assertFalse(enfocado, f"#{boton} recibe el foco sin JavaScript")

	# CU-1 · H-156 criterio 5 · sin JavaScript «Quiero <plan>» lleva a #contacto, donde WhatsApp y correo funcionan
	def test_5_sin_js_quiero_plan_lleva_a_contacto(self):
		for camino in PAGINAS:
			for ancho, alto in ANCHOS:
				with self.subTest(pagina=camino, ancho=ancho):
					self.cargar(camino, ancho, alto, js=False)
					hrefs = self.pagina.evaluate(HREFS)
					self.assertEqual(hrefs, ["#contacto"] * 4, f"{camino}: los 4 botones «Quiero <plan>» deben ir a #contacto")
					self.pagina.locator("#plans .plan a.btn").first.click()
					self.assertTrue(self.pagina.url.endswith("#contacto"), self.pagina.url)
					self.assertTrue(self.pagina.locator("#contacto a.js-wa").first.is_visible(), "WhatsApp no se ve en #contacto")
					self.assertTrue(self.pagina.locator("#mail-val").is_visible(), "El correo no se ve en #contacto")


class TestConJavaScript(_Base):
	# CU-1 · H-156 criterios 5 y 9 · con JavaScript sigue yendo a #agenda y fija el plan (hoy ya se cumple)
	def test_5_con_js_quiero_plan_va_a_agenda_y_fija_el_plan(self):
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.cargar(camino)
				self.assertEqual(self.pagina.evaluate(HREFS), ["#agenda"] * 4)
				botones = self.pagina.locator("#plans .plan a.btn")
				for i, nombre in enumerate(nombres()):
					botones.nth(i).click()
					self.assertEqual(self.pagina.evaluate("document.getElementById('f-plan').value"), nombre)
				self.assertTrue(self.pagina.url.endswith("#agenda"), self.pagina.url)

	# RN-1 · H-156 criterio 7 · lo servido y lo pintado por landing.js son equivalentes, salvo el href de los 4 botones
	def test_7_el_html_servido_es_equivalente_al_pintado(self):
		def enlaces(nodo):
			"""Los `href` de los botones «Quiero <plan>» (a.btn) del árbol canónico, como listas modificables."""
			if isinstance(nodo, str):
				return
			etiqueta, atributos, hijos = nodo
			if etiqueta == "a" and any(n == "class" and "btn" in v.split() for n, v in atributos):
				yield next(a for a in atributos if a[0] == "href")
			for h in hijos:
				yield from enlaces(h)

		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.cargar(camino)
				datos = self.pagina.evaluate(CANONICOS)
				(plans, tabla), pintado = datos["servido"], datos["pintado"]
				self.assertEqual(len(plans[2]), 4, f"{camino}: el HTML servido trae {len(plans[2])} tarjetas en #plans y deben ser 4")
				if camino == "/planes/":
					self.assertEqual(len(tabla[2]), 10, f"{camino}: el HTML servido trae {len(tabla[2])} filas en #plan-table")
				servidos, pintados = list(enlaces(plans)), list(enlaces(pintado[0]))
				self.assertEqual([h[1] for h in servidos], ["#contacto"] * 4, "Lo servido debe llevar a #contacto")
				self.assertEqual([h[1] for h in pintados], ["#agenda"] * 4)
				for h in servidos:
					h[1] = "#agenda"  # la única diferencia declarada
				self.assertEqual(plans, pintado[0], f"{camino}: #plans servido y pintado no son equivalentes")
				self.assertEqual(tabla, pintado[1], f"{camino}: #plan-table servido y pintado no son equivalentes")

	# H-156 criterios 4 y 10 · con JavaScript el selector está desde la primera pintura (antes de que llegue landing.js)
	def test_4_con_js_el_selector_esta_desde_la_primera_pintura(self):
		for camino in PAGINAS:
			for ancho, alto in ANCHOS:
				with self.subTest(pagina=camino, ancho=ancho):
					self.cargar(camino, ancho, alto, sin_landing=True)
					self.assertTrue(self.pagina.locator(".billing").is_visible(), "El selector depende de landing.js para verse")

	# H-156 criterio 10 · sin parpadeo: las tarjetas ya están antes de que llegue landing.js y ocupan lo mismo
	def test_10_las_tarjetas_estan_antes_de_que_llegue_landing_js(self):
		alto_plans = "document.getElementById('plans').getBoundingClientRect().height"
		for camino in PAGINAS:
			for ancho, alto in ANCHOS:
				with self.subTest(pagina=camino, ancho=ancho):
					despues = self.cargar(camino, ancho, alto).evaluate(alto_plans)
					self.cargar(camino, ancho, alto, sin_landing=True)
					self.cuatro_tarjetas(f"{camino} a {ancho} px antes de landing.js")
					self.assertAlmostEqual(self.pagina.evaluate(alto_plans), despues, delta=1,
						msg="#plans cambia de alto cuando landing.js repinta")

	# H-156 criterio 10 · precios.feature «las tarjetas no mueven la página al cargar» (misma medición que H-50; hoy ya se cumple)
	def test_10_cls_y_sin_hueco(self):
		for camino in PAGINAS:
			for ancho, alto in ANCHOS:
				with self.subTest(pagina=camino, ancho=ancho):
					self.nueva(ancho, alto)
					self.contexto = self.pagina.context  # `medir` de H-50 abre su página en self.contexto
					cls, _ = saltos.TestSinSaltosMovil.medir(self, camino)
					self.assertLessEqual(cls, 0.02)
					self.cargar(camino, ancho, alto)
					if not (camino == "/" and ancho <= 760):  # el inicio en celular no reserva alto
						self.assertLessEqual(self.pagina.evaluate(saltos.HUECO), 1, "Queda un hueco bajo las tarjetas")


if __name__ == "__main__":
	unittest.main()
