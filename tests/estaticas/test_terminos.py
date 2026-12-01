"""Descripciones y términos al día con H-MOD y H-ACT (H-TER · RN-1 · RN-2 · RN-12 · ADR 0003).

Historia: specs/spec/historias/H-TER-descripciones-y-terminos-v4.md (repo privado univia-landing-specs).
"""

import html
import re
import unittest

from tests.estaticas import sitio
from tests.estaticas.test_modulos import PERSONAS, PRONTO_TEXTO
from tests.estaticas.test_promesas import texto

META = re.compile(r'<meta\s+(?:name|property)="(?:description|og:description|twitter:description)"\s+content="([^"]*)"')
PLAN = r"(?:Univia\s+)?(Start|Smart|Next|One)"
# Una cifra pegada al nombre de un plan: «$840 en Smart», «24 en Smart», «8 horas (Start)», «100 horas en Univia One»
CIFRA_DE_PLAN = re.compile(rf"(\$?\d[\d.]*(?:,\d{{2}})?)(?:\s+horas?(?:\s+de\s+trabajo)?)?\s+(?:en\s+{PLAN}|\({PLAN}\))")


def metas(camino: str) -> list[str]:
	return [html.unescape(m) for m in META.findall(sitio.leer(sitio.RAIZ / camino))]


def plano(camino: str) -> str:
	return " ".join(texto(sitio.RAIZ / camino).split())


def cifras_validas(plan: dict) -> set[str]:
	"""Lo que puede ir pegado al nombre de un plan: su activación, horas de activación y mensualidad.

	[H-79] La capacitación ya no es una cifra válida: los planes no publican horas de capacitación incluidas.
	"""
	valores = {plan.get("activacion"), plan.get("mensual")}
	formatos = set()
	for v in valores - {None}:
		formatos |= {sitio.usd(v), sitio.usd(v).removesuffix(",00")}
	v = plan.get("horasActivacion")
	if v is not None:
		formatos.add(str(int(v)))
	return formatos


def cifras_ajenas(contenido: str) -> list[str]:
	planes = {p.capitalize(): v for p, v in sitio.planes().items()}
	malas = []
	for m in CIFRA_DE_PLAN.finditer(contenido):
		nombre = m.group(2) or m.group(3)
		if m.group(1) not in cifras_validas(planes[nombre]):
			malas.append(f"«{m.group(0)}»")
	return malas


class DescripcionesAlDia(unittest.TestCase):
	# H-TER criterio 1 · RN-12
	def test_planes_habla_de_activacion_y_paquetes(self):
		for m in metas("planes/index.html"):
			with self.subTest(meta=m[:60]):
				self.assertIn("activación, mensualidad, módulos incluidos y paquetes de horas", m)
				self.assertNotRegex(m, r"(?i)implementaci[oó]n|bolsas?")

	# H-TER criterio 2 · RN-2: ninguna descripción ofrece RR. HH. o nómina
	def test_ninguna_descripcion_ofrece_personas(self):
		malas = [f"{sitio.ruta(p)}: «{m[:90]}»" for p in sitio.paginas()
			for m in metas(str(p.relative_to(sitio.RAIZ))) if PERSONAS.search(m) and not PRONTO_TEXTO.search(m)
			and "/blog/" not in sitio.ruta(p)]
		self.assertEqual(malas, [])


class InicioAlDia(unittest.TestCase):
	# H-TER criterio 3
	def test_boton_pregunta_y_condiciones(self):
		t = plano("index.html")
		activacion = "La activación incluye " + ", ".join(
			f"{int(p['horasActivacion'])}{' horas de trabajo' if i == 0 else ''} en {n.capitalize()}"
			for i, (n, p) in enumerate(sitio.planes().items()))
		activacion = activacion.replace(", 100 en One", " y 100 en One")
		for esperado in ("Ver la comparativa completa y los paquetes de horas", "¿Cuánto trabajo toma la activación?",
				activacion + "; el plazo se confirma al terminar el análisis.", "ni se transfieren"):
			with self.subTest(texto=esperado):
				self.assertIn(esperado, t)
		self.assertNotIn("¿Cuánto se demora la implementación?", t)


class CifrasDelPlanQueNombran(unittest.TestCase):
	# H-TER criterio 4 · RN-1: cada cifra junto a un plan es la de ese plan en PLANES
	def test_cifras_escritas_a_mano(self):
		malas = []
		for p in sitio.paginas():
			for frase in cifras_ajenas(" ".join(texto(p).split())):
				malas.append(f"{sitio.ruta(p)}: {frase}")
		self.assertEqual(malas, [])

	# La regla, con ejemplos: si estas fallan, la de arriba no es de fiar
	def test_la_regla_detecta_cifra_de_otro_plan(self):
		self.assertEqual(len(cifras_ajenas("La activación cuesta $280 en Smart.")), 1)
		self.assertEqual(len(cifras_ajenas("toma 9 horas en Start")), 1)
		self.assertEqual(cifras_ajenas("$840 en Smart, 24 en Smart, 8 horas (Start), 100 horas en Univia One"), [])


class BlogSinNomina(unittest.TestCase):
	# H-TER criterio 5 · RN-2
	def test_consejo_de_modulos(self):
		t = plano("blog/como-elegir-un-erp/index.html")
		self.assertIn("(CRM, punto de venta, manufactura)", t)
		self.assertNotRegex(t, r"(?i)sumar módulos \([^)]*n[oó]mina")


if __name__ == "__main__":
	unittest.main()
