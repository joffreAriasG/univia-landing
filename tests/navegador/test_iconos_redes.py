"""H-RED-2 criterios 6, 7 y 8 · los íconos de redes del pie se dibujan junto al nombre y la fila no se rompe.

Historia: specs/spec/historias/H-RED-2-iconos-redes-en-el-pie.md (repo privado). Las URLs no se abren: el servidor de
prueba bloquea todo lo que no es localhost.
"""

from tests.estaticas import sitio
from tests.navegador.servidor import PruebaEnNavegador

# Las 13 páginas por su ruta (así las encuentra la tabla AFECTA de scripts/pruebas_navegador.py).
PAGINAS = (
	"/", "/planes/", "/plataforma/", "/nosotros/", "/politica-de-datos/", "/blog/",
	"/blog/cierre-contable-mensual/", "/blog/como-elegir-un-erp/", "/blog/control-de-inventario/", "/blog/excel-o-erp/",
	"/blog/notas-de-credito-y-retenciones/", "/blog/que-es-el-ats/", "/blog/que-es-un-erp/",
)
ESCRITORIO = ("/", "/blog/que-es-el-ats/", "/politica-de-datos/")

MEDIR = """() => [...document.querySelectorAll('footer ul.redes a')].map((a) => {
  const caja = (r) => ({izquierda: r.left, derecha: r.right, arriba: r.top, ancho: r.width, alto: r.height});
  const texto = [...a.childNodes].find((n) => n.nodeType === 3 && n.textContent.trim());
  const rango = document.createRange();
  rango.selectNodeContents(texto);
  const svg = a.querySelector('svg');
  return {enlace: caja(a.getBoundingClientRect()), nombre: caja(rango.getBoundingClientRect()),
    texto: texto.textContent.trim(), icono: svg ? caja(svg.getBoundingClientRect()) : null,
    em: parseFloat(getComputedStyle(a).fontSize)};
})"""


class PruebaDeIconos(PruebaEnNavegador):
	def medir(self, camino):
		self.abrir(camino)
		enlaces = self.pagina.evaluate(MEDIR)
		self.assertEqual(len(enlaces), 3, "El pie debe tener los 3 enlaces de redes")
		return enlaces

	def comprobar_iconos(self, camino):
		for e in self.medir(camino):
			with self.subTest(pagina=camino, red=e["texto"]):
				icono, nombre = e["icono"], e["nombre"]
				self.assertIsNotNone(icono, "El enlace no tiene ícono <svg>")
				self.assertGreater(icono["ancho"], 0)
				self.assertGreater(icono["alto"], 0)
				self.assertAlmostEqual(icono["ancho"], 1.125 * e["em"], delta=1.5)
				self.assertAlmostEqual(icono["alto"], icono["ancho"], delta=0.5)
				self.assertLessEqual(icono["derecha"], nombre["izquierda"] + 0.5, "El ícono va a la izquierda del nombre")
				self.assertAlmostEqual(icono["arriba"] + icono["alto"] / 2, nombre["arriba"] + nombre["alto"] / 2, delta=2,
					msg="El ícono no está centrado en la línea del nombre")


class TestIconosRedesMovil(PruebaDeIconos):
	ancho, alto = 375, 812

	# H-RED-2 criterio 6: a 375 px cada ícono se dibuja, cuadrado, a la izquierda del nombre y centrado
	def test_6_icono_junto_al_nombre(self):
		self.assertEqual(sorted(PAGINAS), sorted(sitio.ruta(p) for p in sitio.paginas()))
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.comprobar_iconos(camino)


class TestIconosRedesEscritorio(PruebaDeIconos):
	# H-RED-2 criterio 6: lo mismo a 1440 px en inicio, un artículo y la política
	def test_6_icono_junto_al_nombre(self):
		for camino in ESCRITORIO:
			with self.subTest(pagina=camino):
				self.comprobar_iconos(camino)


class TestFilaUnicaMovil(PruebaDeIconos):
	ancho, alto = 375, 812

	# H-RED-2 criterio 7: a 375 px los 3 enlaces caben en una sola fila
	def test_7_una_sola_fila(self):
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				enlaces = [e["enlace"] for e in self.medir(camino)]
				for e in enlaces:
					self.assertAlmostEqual(e["arriba"], enlaces[0]["arriba"], delta=1, msg="Los enlaces no caben en una fila")


class TestAltoDeToqueEscritorio(PruebaDeIconos):
	# H-RED-2 criterio 8: a 1440 px cada enlace mide al menos 24 px de alto
	def test_8_alto_minimo(self):
		for camino in ESCRITORIO:
			with self.subTest(pagina=camino):
				for e in self.medir(camino):
					self.assertGreaterEqual(e["enlace"]["alto"], 24)
