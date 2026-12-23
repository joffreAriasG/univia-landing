"""Activación y horas adicionales (H-ACT · H-78 · H-79 · RN-8 · RN-12 · ADR 0003).

Escenarios: precios.feature (repo privado univia-landing-specs). Textos: specs/textos/planes-act.md.
"""

import json
import unittest

from tests.estaticas import sitio
from tests.estaticas.test_promesas import BLOQUES, ETIQUETAS, hallazgos, texto

PLANES = {  # id: (activación, horas de activación)
	"start": (280, 8), "smart": (840, 24), "next": (2170, 62), "one": (3500, 100),
}
CAPACITACION = {"start": 4, "smart": 8, "next": 14, "one": 20}  # [H-84] horas de la activación que son de capacitación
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

	# H-84 criterio 1 · RN-1 · RN-12 · sustituye a H-79 `test_planes_sin_capacitacion`: PLANES declara las horas de
	# capacitación de la activación, con un campo que no sea `capacitacion:` (H-79 lo prohíbe como beneficio incluido)
	def test_planes_declaran_horas_de_capacitacion_de_la_activacion(self):
		leido = {i: p.get("horasCapacitacion") for i, p in sitio.planes().items()}
		self.assertEqual(leido, {i: float(h) for i, h in CAPACITACION.items()}, "PLANES no declara `horasCapacitacion`")
		for i, p in sitio.planes().items():
			with self.subTest(plan=i):
				self.assertLess(p.get("horasCapacitacion", float("inf")), p["horasActivacion"],
					"La capacitación es una parte de las horas de activación, no horas aparte")
		self.assertNotRegex(sitio.bloque_planes(), r"\bcapacitacion\s*:", "El campo no puede llamarse `capacitacion` (H-79)")

	# H-84 criterio 1 · RN-1: las horas viven solo en PLANES; ningún HTML ni JS las escribe a mano como «N de M horas»
	def test_horas_de_capacitacion_no_se_repiten_a_mano(self):
		for camino in ("index.html", "planes/index.html", "plataforma/index.html", "blog/como-elegir-un-erp/index.html"):
			with self.subTest(pagina=camino):
				# [H-156] sin el bloque que sincronizar_planes.py escribe desde PLANES
				pagina = sitio.RAIZ / camino
				a_mano = ETIQUETAS.sub(" ", BLOQUES.sub(" ", sitio.sin_planes_escritos(pagina, sitio.leer(pagina))))
				a_mano = " ".join((a_mano + " " + json.dumps(sitio.json_ld(pagina), ensure_ascii=False)).split())
				self.assertNotRegex(a_mano, r"\b\d+ de \d+ horas\b")
		self.assertNotRegex(sitio.landing_js(), r"['\"]\s*\d+ de \d+ horas")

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
