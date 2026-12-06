"""Pendientes de diseño de los planes V4 (H-DIS · RN-2 · RN-8 · RN-12 · ADR 0003).

Historia: specs/spec/historias/H-DIS-pendientes-diseno-v4.md (repo privado univia-landing-specs).
Propuesta: specs/diseno/planes-precios-v4-2026-11-30.md, hallazgos 5, 6, 7, 9, 10 y 11.
"""

import json
import re
import unittest

from tests.estaticas import sitio
from tests.estaticas.test_activacion import CONDICIONES, NOTA, visible

PRONTO = "Próximamente · Next"
# [H-116] Cambia el «para» de One (superada H-DIS criterio 7): nombra el módulo de su industria, «próximamente» (textos aprobados por Joffre)
ONE = "Empresas grandes con más usuarios, más acompañamiento y, próximamente, el módulo de su industria."
FAQ_HORAS = ("Todas las horas, también la individual, se usan durante 12 meses desde la compra; las no usadas no se "
	"acumulan, no se reembolsan ni se transfieren.")


def html(camino: str) -> str:
	return sitio.leer(sitio.RAIZ / camino)


class Plataforma(unittest.TestCase):
	# H-DIS criterio 1 · hallazgo 5
	def test_proximamente_con_etiqueta_propia(self):
		h = html("plataforma/index.html")
		self.assertNotRegex(h, r"<i>Próximamente</i>", "Queda «Próximamente» con el mismo estilo que un plan")
		self.assertEqual(len(re.findall(rf'<i class="pronto">{PRONTO}</i>', h)), 4)

	# H-DIS criterio 1 · hallazgo 5
	def test_nota_y_tarjeta_personas(self):
		t = visible("plataforma/index.html")
		self.assertIn("La etiqueta indica desde qué plan está disponible cada módulo, o si está en camino.", t)
		self.assertIn("Llega a Next sin costo extra", t)


class Activacion(unittest.TestCase):
	# H-DIS criterio 3 · hallazgo 7
	def test_nota_empieza_por_lo_que_tranquiliza(self):
		self.assertTrue(NOTA.startswith("* Confirmamos el valor y el plazo de la activación"), NOTA)


class Horas(unittest.TestCase):
	# H-DIS criterio 4 · hallazgo 9
	def test_condiciones_incluyen_la_hora_individual(self):
		self.assertIn("también la hora individual", CONDICIONES)

	# H-DIS criterio 4 · hallazgo 9 · HTML y JSON-LD
	def test_pregunta_frecuente(self):
		self.assertIn(FAQ_HORAS, visible("index.html"))
		faq = [b for b in sitio.json_ld(sitio.RAIZ / "index.html") if b.get("@type") == "FAQPage"][0]
		respuestas = json.dumps(faq, ensure_ascii=False)
		self.assertIn(FAQ_HORAS, respuestas)
		self.assertNotIn("Cada paquete tiene una vigencia", respuestas)


class Textos(unittest.TestCase):
	# H-DIS criterio 6 · hallazgo 11
	def test_cabecera_de_planes_del_inicio_con_iva(self):
		self.assertIn("Precios en dólares + IVA. Cada plan incluye todo lo del plan anterior.", visible("index.html"))

	# H-DIS criterio 7 · n.º 4 anterior · RN-2
	def test_one_sin_sectores(self):
		js = sitio.landing_js()
		self.assertIn(ONE, js)
		self.assertNotRegex(js, r"salud, educaci[oó]n, agricultura")

	# H-DIS criterio 8 · n.º 7 anterior
	def test_paquete_de_20_sin_boton_primario(self):
		boton = re.search(r'<a class="([^"]*)"[^>]*data-bolsa="paquete de 20 horas"', html("planes/index.html"))
		self.assertIsNotNone(boton)
		self.assertNotIn("btn-primary", boton.group(1))


if __name__ == "__main__":
	unittest.main()
