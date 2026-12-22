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


# H-PUL: cada forma en que los tres artículos escriben horas de activación: (artículo, patrón, planes, veces)
CON_HORAS = ("que-es-un-erp", "como-elegir-un-erp", "excel-o-erp")
HORAS_ESCRITAS = (
	*(("que-es-un-erp", rf"\({n}\)</td><td>[^<]*</td><td>(\d+) horas</td>", (n.lower(),), 1)
		for n in ("Start", "Smart", "Next", "One")),
	("que-es-un-erp", r"una activación de (\d+) horas", ("start",), 1),
	# La FAQ, en el HTML y en el JSON-LD
	("que-es-un-erp", r"activación toma (\d+) horas(?: de trabajo)? en Univia Start y (\d+) horas en Univia One", ("start", "one"), 2),
	("como-elegir-un-erp", r"desde (\d+) horas \(Start\) hasta (\d+) horas \(One\)", ("start", "one"), 1),
	("excel-o-erp", r"Con el plan Start la activación toma (\d+) horas", ("start",), 1),
)
BOLSAS_DE_HORAS = re.compile(r"paquetes de \d+ y \d+ horas")


def articulo(nombre: str) -> str:
	return sitio.leer(sitio.RAIZ / "blog" / nombre / "index.html")


def horas_ajenas(planes: dict) -> list[str]:
	"""Horas escritas en los tres artículos que no son la `horasActivacion` de su plan (o frases que ya no están)."""
	malas = []
	for nombre, patron, ids, veces in HORAS_ESCRITAS:
		hallazgos = list(re.finditer(patron, articulo(nombre)))
		if len(hallazgos) != veces:
			malas.append(f"{nombre}: «{patron}» aparece {len(hallazgos)} veces, se esperaban {veces}")
		for m in hallazgos:
			for escrita, plan in zip(m.groups(), ids):
				if int(escrita) != int(planes[plan]["horasActivacion"]):
					malas.append(f"{nombre}: {escrita} horas para {plan} en «{m.group(0)[:80]}»")
	return malas


class HorasDelBlogContraPlanes(unittest.TestCase):
	# RN-1 · RN-12 · H-PUL criterio 8 (sin issue) · ADR 0003
	def test_hpul_8_cada_hora_del_articulo_es_la_de_su_plan(self):
		self.assertEqual(horas_ajenas(sitio.planes()), [])

	# RN-1 · H-PUL criterio 8 (sin issue): si aparece otra cifra de horas que la tabla no cubre, hay que agregarla
	def test_hpul_8_no_queda_ninguna_hora_sin_comparar(self):
		for nombre in CON_HORAS:
			texto_completo = BOLSAS_DE_HORAS.sub("", articulo(nombre))
			escritas = len(re.findall(r"\b\d+ horas\b", texto_completo))
			comparadas = sum(len(ids) * veces for n, _, ids, veces in HORAS_ESCRITAS if n == nombre)
			with self.subTest(articulo=nombre):
				self.assertEqual(escritas, comparadas)

	# RN-1 · H-PUL criterio 8 (sin issue): si cambia PLANES y no el artículo, queda en rojo
	def test_hpul_8_si_cambia_planes_y_no_el_articulo_se_detecta(self):
		cambiados = {i: {**p, "horasActivacion": p["horasActivacion"] + 1} for i, p in sitio.planes().items()}
		# 4 celdas + «activación de» + FAQ (2 cifras × 2) + como-elegir (2) + excel (1)
		self.assertEqual(len(horas_ajenas(cambiados)), 12)


def nodos(dato):
	"""Todos los objetos de un JSON-LD, estén donde estén (p. ej. dentro de `@graph`)."""
	if isinstance(dato, dict):
		yield dato
		dato = list(dato.values())
	if isinstance(dato, list):
		for d in dato:
			yield from nodos(d)


class PreguntaDelPlazo(unittest.TestCase):
	# RN-12 · H-PUL criterio 9 (sin issue) · contenido.feature «las preguntas frecuentes del HTML y del JSON-LD coinciden»
	def test_hpul_9_cuanto_tarda_dice_horas_de_trabajo_y_plazo(self):
		pregunta = "¿Cuánto tarda en implementarse un ERP?"
		planes = sitio.planes()
		esperada = (f"Depende del alcance. En Univia Tech la activación toma {int(planes['start']['horasActivacion'])} horas "
			f"de trabajo en Univia Start y {int(planes['one']['horasActivacion'])} horas en Univia One; el plazo se confirma "
			"al terminar el análisis.")
		pagina = sitio.RAIZ / "blog" / "que-es-un-erp" / "index.html"
		en_html = re.search(rf"<summary>{re.escape(pregunta)}</summary><p>(.*?)</p>", sitio.leer(pagina), re.S)
		en_json = [n["acceptedAnswer"]["text"] for n in nodos(sitio.json_ld(pagina)) if n.get("name") == pregunta]
		self.assertIsNotNone(en_html, "No está la pregunta en el HTML")
		self.assertEqual(len(en_json), 1, "No está la pregunta en el JSON-LD")
		self.assertEqual({"html": html.unescape(en_html.group(1)), "json-ld": en_json[0]},
			{"html": esperada, "json-ld": esperada})


class BlogSinNomina(unittest.TestCase):
	# H-TER criterio 5 · RN-2
	def test_consejo_de_modulos(self):
		t = plano("blog/como-elegir-un-erp/index.html")
		self.assertIn("(CRM, punto de venta, manufactura)", t)
		self.assertNotRegex(t, r"(?i)sumar módulos \([^)]*n[oó]mina")


if __name__ == "__main__":
	unittest.main()
