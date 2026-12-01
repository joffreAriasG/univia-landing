"""Activación y horas adicionales (H-ACT · H-78 · H-79 · RN-8 · RN-12 · ADR 0003).

Escenarios: precios.feature (repo privado univia-landing-specs). Textos: specs/textos/planes-act.md.
"""

import unittest

from tests.estaticas import sitio
from tests.estaticas.test_promesas import hallazgos, texto

PLANES = {  # id: (activación, horas de activación)  [H-79: sin horas de capacitación]
	"start": (280, 8), "smart": (840, 24), "next": (2170, 62), "one": (3500, 100),
}
PAQUETES = {"individual": (1, 35.0), "bolsa-10": (10, 31.5), "bolsa-20": (20, 29.75)}
NOTA = ("* Confirmamos el valor y el plazo de la activación al revisar tu información. Pueden variar si empiezas "
	"desde cero o migras datos de otro sistema.")  # H-DIS
CONDICIONES = ("Usa tus horas durante 12 meses desde la compra, también la hora individual. Las horas no usadas no se "
	"acumulan ni se reembolsan, y no se transfieren a otra cuenta.")  # H-DIS
ANTERIOR = [r"d[ií]as? laborables?", r"sin costo de implementaci[oó]n", r"implementaci[oó]n inmediata",
	r"h(oras)? de soporte y capacitaci[oó]n", r"\b50 horas", r"bolsas?\b[^.]{0,30}\b100 horas", r"\b100 horas a \$",
	 r"\$(500|1\.500|3\.000|40|36|34)(?![\d.])"]


def visible(camino: str) -> str:
	return " ".join(texto(sitio.RAIZ / camino).split())


class FuenteUnica(unittest.TestCase):
	# H-ACT criterio 1 · H-79 criterio 1
	def test_planes_con_activacion_y_horas(self):
		leido = {i: (p.get("activacion"), p.get("horasActivacion")) for i, p in sitio.planes().items()}
		self.assertEqual(leido, PLANES)

	# H-79 criterios 1 y 8 · se prueba la ausencia, no se borra la verificación
	def test_planes_sin_capacitacion(self):
		self.assertNotRegex(sitio.bloque_planes(), r"(?i)capacitaci", "PLANES todavía declara capacitación")

	# H-ACT criterio 1
	def test_planes_sin_campos_anteriores(self):
		self.assertEqual({i: sorted({"impl", "dias", "horas"} & set(p)) for i, p in sitio.planes().items()},
			{i: [] for i in PLANES})

	# H-ACT criterio 2
	def test_paquetes_de_horas(self):
		self.assertEqual(sitio.paquetes(), PAQUETES)


class HorasAdicionales(unittest.TestCase):
	# H-ACT criterio 5
	def test_precios_y_totales_en_planes(self):
		t = visible("planes/index.html")
		for esperado in ("Hora individual", "$35,00", "Paquete de 10 horas", "$31,50", "$315,00",
				"Paquete de 20 horas", "$29,75", "$595,00"):
			with self.subTest(texto=esperado):
				self.assertIn(esperado, t)

	# H-ACT · condiciones aprobadas (propuesta 3)
	def test_condiciones(self):
		self.assertIn(CONDICIONES, visible("planes/index.html"))

	# H-ACT criterio 6
	def test_nota_de_variacion(self):
		for camino in ("index.html", "planes/index.html"):
			with self.subTest(pagina=camino):
				self.assertIn(NOTA, visible(camino))


class SinValoresAnteriores(unittest.TestCase):
	# H-ACT criterio 7
	def test_no_quedan_valores_anteriores(self):
		self.assertEqual(hallazgos(ANTERIOR), [])


if __name__ == "__main__":
	unittest.main()
