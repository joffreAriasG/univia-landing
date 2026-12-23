"""H-RED-3 criterios 1 a 4, 6, 8 y 10 · cada ícono de redes toma el color de su red solo al apuntar o con foco.

Historia: specs/spec/historias/H-RED-3-color-redes-al-pasar.md (repo privado). Las redes no se abren: el servidor de
prueba bloquea todo lo que no es localhost.
"""

from urllib.parse import urlsplit

from tests.navegador.servidor import PruebaEnNavegador

# Las 13 páginas por su ruta (así las encuentra la tabla AFECTA de scripts/pruebas_navegador.py).
PAGINAS = (
	"/", "/planes/", "/plataforma/", "/nosotros/", "/politica-de-datos/", "/blog/",
	"/blog/cierre-contable-mensual/", "/blog/como-elegir-un-erp/", "/blog/control-de-inventario/", "/blog/excel-o-erp/",
	"/blog/notas-de-credito-y-retenciones/", "/blog/que-es-el-ats/", "/blog/que-es-un-erp/",
)
# Una página con landing.css y dos con blog.css (artículo y política).
MUESTRA = ("/", "/blog/que-es-el-ats/", "/politica-de-datos/")
TAMANOS = ((375, 812), (1440, 900))
ESQUEMAS = ("light", "dark")

GRIS = {"light": "rgb(85, 84, 79)", "dark": "rgb(191, 191, 189)"}  # --muted
BLANCO = "rgb(255, 255, 255)"
AZUL_LINKEDIN, AZUL_FACEBOOK, ROSA = "rgb(10, 102, 194)", "rgb(8, 102, 255)", "rgb(214, 41, 118)"
NADA = "none"
REDES = ("LinkedIn", "Facebook", "Instagram")


def en_reposo(gris):
	"""Lo que se pinta de cada ícono, forma por forma: (relleno, trazo). Lo que no pinta nada no cuenta."""
	return [
		[(gris, NADA)],
		[(gris, NADA)],
		[(NADA, gris), (NADA, gris), (gris, NADA)],
	]


CON_COLOR = [
	[(BLANCO, NADA), (AZUL_LINKEDIN, NADA)],
	[(BLANCO, NADA), (AZUL_FACEBOOK, NADA)],
	[(NADA, ROSA), (NADA, ROSA), (ROSA, NADA)],
]

MEDIR = """() => [...document.querySelectorAll('footer ul.redes a')].map((a) => {
  const svg = a.querySelector('svg');
  const caja = a.getBoundingClientRect();
  const s = getComputedStyle(a);
  return {
    formas: [...svg.querySelectorAll('path, rect, circle, ellipse, polygon, line, polyline')]
      .map((f) => { const e = getComputedStyle(f); return [e.fill, e.stroke]; })
      .filter(([relleno, trazo]) => relleno !== 'none' || trazo !== 'none'),
    svg: getComputedStyle(svg).color,
    nombre: s.color,
    subrayado: s.textDecorationLine,
    caja: [caja.left + scrollX, caja.top + scrollY, caja.width, caja.height].map(Math.round),
    contorno: [s.outlineStyle, s.outlineWidth, s.outlineColor],
  };
})"""

PUNTO_DEL_NOMBRE = """(a) => {
  const texto = [...a.childNodes].find((n) => n.nodeType === 3 && n.textContent.trim());
  const rango = document.createRange();
  rango.selectNodeContents(texto);
  const r = rango.getBoundingClientRect();
  return [r.left + r.width / 2, r.top + r.height / 2];
}"""


class PruebaDeColor(PruebaEnNavegador):
	def preparar(self, camino, esquema="light", tamano=(1440, 900)):
		self.pagina.emulate_media(color_scheme=esquema)
		self.pagina.set_viewport_size({"width": tamano[0], "height": tamano[1]})
		self.abrir(camino)
		# el aviso de cookies es fijo y puede tapar el pie
		self.pagina.evaluate("() => document.querySelectorAll('.ck-aviso').forEach((e) => e.remove())")
		self.enlaces = self.pagina.locator("footer ul.redes a")
		self.assertEqual(self.enlaces.count(), 3, "El pie debe tener los 3 enlaces de redes")
		self.enlaces.first.scroll_into_view_if_needed()

	def medir(self):
		return self.pagina.evaluate(MEDIR)

	def formas(self, medida):
		return [[tuple(f) for f in e["formas"]] for e in medida]

	def soltar(self):
		self.pagina.mouse.move(0, 0)
		self.pagina.evaluate("() => document.activeElement && document.activeElement.blur()")

	def tabular_a(self, i):
		"""Deja el foco en el enlace `i` llegando con el teclado (así vale `:focus-visible`)."""
		self.enlaces.nth(i).focus()
		self.pagina.keyboard.press("Shift+Tab")
		self.pagina.keyboard.press("Tab")
		self.assertTrue(self.enlaces.nth(i).evaluate("(a) => a === document.activeElement && a.matches(':focus-visible')"))

	def apuntar(self, i, donde):
		enlace = self.enlaces.nth(i)
		if donde == "icono":
			enlace.locator("svg").hover()
		else:
			self.pagina.mouse.move(*enlace.evaluate(PUNTO_DEL_NOMBRE))
		self.assertTrue(enlace.evaluate("(a) => a.matches(':hover')"), "El cursor no quedó sobre el enlace")

	def solo_uno_con_color(self, gris, i):
		esperado = en_reposo(gris)
		esperado[i] = CON_COLOR[i]
		return esperado


class TestEnReposo(PruebaDeColor):
	# RN-4 · H-RED-3 criterio 1: sin apuntar, íconos y nombres en --muted y el relleno blanco no se pinta (13 páginas)
	def test_1_gris_en_reposo(self):
		for camino in PAGINAS:
			for tamano in TAMANOS:
				for esquema in ESQUEMAS:
					with self.subTest(pagina=camino, ancho=tamano[0], esquema=esquema):
						self.preparar(camino, esquema, tamano)
						medida = self.medir()
						self.assertEqual(self.formas(medida), en_reposo(GRIS[esquema]))
						for e in medida:
							self.assertEqual((e["svg"], e["nombre"]), (GRIS[esquema], GRIS[esquema]))


class TestAlApuntar(PruebaDeColor):
	# H-RED-3 criterio 2: al apuntar al ícono o al nombre, solo ese ícono toma su color y dibujo
	def test_2_color_al_apuntar(self):
		for camino in MUESTRA:
			for esquema in ESQUEMAS:
				self.preparar(camino, esquema)
				self.assertTrue(self.pagina.evaluate("() => matchMedia('(hover: hover)').matches"))
				for i, red in enumerate(REDES):
					for donde in ("icono", "nombre"):
						with self.subTest(pagina=camino, esquema=esquema, red=red, donde=donde):
							self.soltar()
							self.apuntar(i, donde)
							self.assertEqual(self.formas(self.medir()), self.solo_uno_con_color(GRIS[esquema], i))


class TestConTeclado(PruebaDeColor):
	# H-RED-3 criterio 3: con foco por teclado, el mismo color que al apuntar y el contorno de foco de siempre
	def test_3_color_con_foco(self):
		for camino in MUESTRA:
			for tamano in TAMANOS:
				for esquema in ESQUEMAS:
					self.preparar(camino, esquema, tamano)
					tinta = {"light": "rgb(38, 38, 38)", "dark": "rgb(233, 229, 220)"}[esquema]  # --ink
					for i, red in enumerate(REDES):
						with self.subTest(pagina=camino, ancho=tamano[0], esquema=esquema, red=red):
							self.soltar()
							self.tabular_a(i)
							medida = self.medir()
							self.assertEqual(medida[i]["contorno"], ["solid", "3px", tinta])
							self.assertEqual(self.formas(medida), self.solo_uno_con_color(GRIS[esquema], i))


class TestNombreSinCambios(PruebaDeColor):
	# H-RED-3 criterio 4: al apuntar o con foco, el nombre sigue gris y subrayado y el enlace no se mueve ni crece
	def test_4_nombre_y_caja_iguales(self):
		def lo_fijo(medida):
			return [(e["nombre"], e["subrayado"], e["caja"]) for e in medida]

		for camino in MUESTRA:
			for esquema in ESQUEMAS:
				self.preparar(camino, esquema)
				self.soltar()
				reposo = lo_fijo(self.medir())
				self.assertEqual([(n, s) for n, s, _ in reposo], [(GRIS[esquema], "underline")] * 3)
				for i, red in enumerate(REDES):
					with self.subTest(pagina=camino, esquema=esquema, red=red):
						self.soltar()
						self.apuntar(i, "nombre")
						self.assertEqual(lo_fijo(self.medir()), reposo)
						self.soltar()
						self.tabular_a(i)
						self.assertEqual(lo_fijo(self.medir()), reposo)


class TestTactil(PruebaDeColor):
	ancho, alto = 375, 812

	def setUp(self):
		self.externas = []
		self.contexto = self.navegador.new_context(
			viewport={"width": self.ancho, "height": self.alto}, has_touch=True, is_mobile=True)
		self.addCleanup(self.contexto.close)
		self.contexto.route("**/*", self._solo_local)
		self.pagina = self.contexto.new_page()

	# H-RED-3 criterio 6: tocar un enlace y volver deja los tres íconos en gris (sin :hover pegado)
	def test_6_gris_despues_de_tocar(self):
		for camino in MUESTRA:
			self.preparar(camino, tamano=(self.ancho, self.alto))
			self.assertTrue(self.pagina.evaluate("() => matchMedia('(hover: none)').matches"))
			for i, red in enumerate(REDES):
				with self.subTest(pagina=camino, red=red):
					with self.contexto.expect_page() as nueva:
						self.enlaces.nth(i).tap()
					nueva.value.close()
					self.pagina.bring_to_front()
					self.assertEqual(self.formas(self.medir()), en_reposo(GRIS["light"]))


class TestColoresForzados(PruebaDeColor):
	def setUp(self):
		self.externas = []
		self.contexto = self.navegador.new_context(
			viewport={"width": self.ancho, "height": self.alto}, forced_colors="active")
		self.addCleanup(self.contexto.close)
		self.contexto.route("**/*", self._solo_local)
		self.pagina = self.contexto.new_page()

	def comprobar_formas(self):
		"""Cada forma se pinta solo con el color que el sistema le da a su enlace: ni blanco ni colores de las redes."""
		medida = self.medir()
		for red, e in zip(REDES, medida):
			color = e["svg"]
			self.assertNotIn(color, (AZUL_LINKEDIN, AZUL_FACEBOOK, ROSA), red)
		formas = self.formas(medida)
		li, fb, ig = (e["svg"] for e in medida)
		self.assertEqual(formas, [[(li, NADA)], [(fb, NADA)], [(NADA, ig), (NADA, ig), (ig, NADA)]])

	# H-RED-3 criterio 8: con forced-colors, los íconos conservan su forma en reposo, al apuntar y con Tab
	def test_8_colores_forzados(self):
		for camino in MUESTRA:
			for esquema in ESQUEMAS:
				self.preparar(camino, esquema)
				self.assertTrue(self.pagina.evaluate("() => matchMedia('(forced-colors: active)').matches"))
				with self.subTest(pagina=camino, esquema=esquema, estado="reposo"):
					self.soltar()
					self.comprobar_formas()
				for i, red in enumerate(REDES):
					with self.subTest(pagina=camino, esquema=esquema, red=red, estado="apuntado"):
						self.soltar()
						self.apuntar(i, "icono")
						self.comprobar_formas()
					with self.subTest(pagina=camino, esquema=esquema, red=red, estado="foco"):
						self.soltar()
						self.tabular_a(i)
						self.comprobar_formas()


class TestSinPeticionesARedes(PruebaDeColor):
	DOMINIOS = ("linkedin.com", "licdn.com", "facebook.com", "fbcdn.net", "instagram.com", "cdninstagram.com")

	# RN-4 · H-RED-3 criterio 10: cargar y pasar el cursor por las redes no pide nada a LinkedIn, Facebook ni Instagram
	def test_10_apuntar_no_pide_nada_a_las_redes(self):
		for camino in MUESTRA:
			with self.subTest(pagina=camino):
				self.preparar(camino)
				for i in range(3):
					self.apuntar(i, "icono")
				self.pagina.wait_for_timeout(300)
				pedidas = [u for u in self.externas if (urlsplit(u).hostname or "").endswith(self.DOMINIOS)]
				self.assertEqual(pedidas, [])
