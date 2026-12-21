"""Pendientes de diseño de los planes V4 (H-DIS · RN-2 · RN-8 · RN-12 · ADR 0003).

Historia: specs/spec/historias/H-DIS-pendientes-diseno-v4.md (repo privado univia-landing-specs).
Propuesta: specs/diseno/planes-precios-v4-2026-11-30.md, hallazgos 5, 6, 7, 9, 10 y 11.
"""

import json
import re
import unittest

from tests.estaticas import sitio
from tests.estaticas.test_activacion import CONDICIONES, NOTA, visible

# [H-V5] Cambia el «para» de One (superada H-116 y H-DIS criterio 7, decisión de Joy 2026-12-09): módulos por industria, sin «tu/su industria»
ONE = "Empresas grandes con más usuarios, más acompañamiento y módulos por industria."
PERSONAS = ["Reclutamiento", "Asistencia y turnos", "Evaluaciones de rendimiento", "Nómina"]
FAQ_HORAS = ("Todas las horas, también la individual, se usan durante 12 meses desde la compra; las no usadas no se "
	"acumulan, no se reembolsan ni se transfieren.")


def html(camino: str) -> str:
	return sitio.leer(sitio.RAIZ / camino)


class Plataforma(unittest.TestCase):
	# [H-V5] Se invierte (superada H-DIS criterio 1, decisión de Joy 2026-12-09) · criterio 7: las etiquetas de «Personas» son `<i>Next</i>`, sin clase
	def test_etiquetas_de_personas_sin_estilo_propio(self):
		h = html("plataforma/index.html")
		self.assertNotRegex(h, r"<i[^>]*>[^<]*Próximamente", "Queda una etiqueta «Próximamente»")
		# Ajustado con OK de Joy (2026-12-21, H-VIS-4): el h3 de cada módulo lleva su ícono SVG delante del nombre
		m = re.search(r'<article class="mod"><h3>(?:<svg\b(?:(?!</svg>).)*</svg>)?Personas</h3>\s*<ul>(.*?)</ul>', h, re.S)
		self.assertIsNotNone(m, "«Personas» debe ser `article.mod` sin nota, como las demás tarjetas")
		self.assertEqual(re.findall(r"<li>(.*?)</li>", m.group(1), re.S), [f"{x} <i>Next</i>" for x in PERSONAS])

	# [H-V5] Cambia (superada H-DIS criterio 1) · criterio 7: la intro de «Módulos clave» y sin la nota «Llega a Next sin costo extra»
	def test_nota_y_tarjeta_personas(self):
		t = visible("plataforma/index.html")
		self.assertIn("La etiqueta indica desde qué plan está incluido cada módulo.", t)
		self.assertNotIn("en camino", t)
		self.assertNotIn("Llega a Next sin costo extra", t)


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

	# H-DIS criterio 7 · n.º 4 anterior · RN-2 · [H-V5] el texto de ONE cambia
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
