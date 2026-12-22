"""H-RED criterio 5 · los enlaces a redes del pie se tocan bien en el celular y no desbordan.

Historia: specs/spec/historias/H-RED-redes-en-el-pie.md (repo privado). Las URLs no se abren: el servidor de prueba
bloquea todo lo que no es localhost.
"""

from tests.estaticas import sitio
from tests.navegador.servidor import PruebaEnNavegador

# Las 13 páginas por su ruta (así las encuentra la tabla AFECTA de scripts/pruebas_navegador.py).
PAGINAS = (
	"/", "/planes/", "/plataforma/", "/nosotros/", "/politica-de-datos/", "/blog/",
	"/blog/cierre-contable-mensual/", "/blog/como-elegir-un-erp/", "/blog/control-de-inventario/", "/blog/excel-o-erp/",
	"/blog/notas-de-credito-y-retenciones/", "/blog/que-es-el-ats/", "/blog/que-es-un-erp/",
)

MEDIR = """() => {
  const lista = document.querySelector('footer ul.redes');
  if (!lista) return null;
  const pie = document.querySelector('footer .fcontact').getBoundingClientRect();
  const enlaces = [...lista.querySelectorAll('a')].map((a) => { const r = a.getBoundingClientRect();
    return {alto: r.height, derecha: r.right, izquierda: r.left}; });
  return {enlaces, pie_derecha: pie.right, pie_izquierda: pie.left,
    desborde: document.documentElement.scrollWidth - window.innerWidth};
}"""


class TestRedesEnElPieMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	# H-RED criterio 5: ≥ 44 px de alto a 375 px, alineados a la izquierda, sin desborde
	def test_5_tamano_de_toque_y_sin_desborde(self):
		self.assertEqual(sorted(PAGINAS), sorted(sitio.ruta(p) for p in sitio.paginas()))
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.abrir(camino)
				m = self.pagina.evaluate(MEDIR)
				self.assertIsNotNone(m, "El pie no tiene ul.redes")
				self.assertTrue(m["enlaces"], "La lista de redes no tiene enlaces")
				for e in m["enlaces"]:
					self.assertGreaterEqual(e["alto"], 44)
				self.assertLessEqual(abs(m["enlaces"][0]["izquierda"] - m["pie_izquierda"]), 1)
				self.assertLessEqual(m["desborde"], 0)


class TestRedesEnElPieEscritorio(PruebaEnNavegador):
	# H-RED criterio 5: a 1440 px la lista queda alineada a la derecha, como el resto del pie
	def test_5_alineado_a_la_derecha(self):
		for camino in ("/", "/blog/que-es-el-ats/", "/politica-de-datos/"):
			with self.subTest(pagina=camino):
				self.abrir(camino)
				m = self.pagina.evaluate(MEDIR)
				self.assertIsNotNone(m, "El pie no tiene ul.redes")
				self.assertLessEqual(abs(m["enlaces"][-1]["derecha"] - m["pie_derecha"]), 1)
				self.assertLessEqual(m["desborde"], 0)
