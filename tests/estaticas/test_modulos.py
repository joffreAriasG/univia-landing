"""Módulos por plan: lo que se ofrece es lo que hoy se entrega (H-MOD · RN-1 · RN-2 · ADR 0003).

Escenarios: precios.feature (repo privado univia-landing-specs). La lista es la aprobada en la historia H-MOD.
"""

import re
import unittest

from tests.estaticas import sitio
from tests.estaticas.test_promesas import hallazgos, texto

MODULOS = {
	"start": ["Contabilidad", "Facturación electrónica", "Anexo Transaccional ATS", "Formularios 103 y 104",
		"Plan de cuentas NIIF/SRI", "Conciliación bancaria", "Comisiones de vendedores y liquidación de tarjetas",
		"Compras", "Ventas", "Inventario (stock)"],
	"smart": ["Gestión de activos fijos", "Gestión de clientes (CRM)", "WhatsApp integrado al CRM", "Tableros de BI"],
	"next": ["Punto de venta en línea y sin conexión", "Integración con plataformas de pago",
		"Portal de clientes y proveedores", "Manufactura y calidad del producto", "Subcontratación",
		"Tickets de soporte", "RR. HH.: reclutamiento, asistencia, turnos y evaluaciones", "Nómina"],
	"one": ["Proyectos", "Integraciones por API REST", "Webhooks y datos en tiempo real"],
}
# [H-V5] `PRONTO` se va: RR. HH. y Nómina pasan al final de `MODULOS.next` y ningún plan declara `pronto` (superada H-MOD, decisión de Joy 2026-12-09)
SIN_PRONTO = {"start": [], "smart": [], "next": [], "one": []}
# [H-V5] Lo que ya no puede decirse en ningún lado: todo está incluido o no se nombra (criterio 5 · RN-2)
EN_CAMINO = [r"pr[oó]ximamente", r"sin costo extra", r"llega a (next|one)", r"en camino"]
# H-116 criterio 1 · decisión 1 de Joffre (2026-12-05): estas 4, en este orden, y solo One las declara
INDUSTRIAS = {"start": [], "smart": [], "next": [], "one": ["Educación: colegios e institutos",
	"Cursos en línea y academias", "Salud: clínicas y consultorios", "Restaurantes"]}

PERSONAS = re.compile(r"n[oó]mina|reclutamiento|RR\.\s?HH\.|recursos humanos", re.I)
PRONTO_TEXTO = re.compile(r"pr[oó]ximamente", re.I)
# [H-116] «módulos por industria» sale de RETIRADO: One los menciona como «Próximamente» (superada H-MOD, decisión de Joffre 2026-12-05)
RETIRADO = [r"power\s?bi", r"bot[oó]n de pagos?", r"tienda virtual",
	r"agente de (whatsapp|ia)", r"agenda de citas", r"alojamiento (compartido|dedicado)",
	r"servidor (compartido|dedicado)"]


def lista_en_planes(campo: str) -> dict[str, list[str]]:
	"""El arreglo `campo` de cada plan en `PLANES` ([] si el plan no lo declara)."""
	bloque = re.search(r"var PLANES=\[(.*?)\n\s*\];", sitio.landing_js(), re.S)
	if not bloque:
		raise AssertionError("No se encontró `var PLANES=[...]` en assets/js/landing.js")
	resultado = {}
	for plan in re.split(r"(?=\{id:')", bloque.group(1)):
		identificador = re.match(r"\{id:'(\w+)'", plan)
		if identificador:
			arreglo = re.search(rf"\b{campo}:\[(.*?)\]", plan, re.S)
			resultado[identificador.group(1)] = re.findall(r"'([^']*)'", arreglo.group(1)) if arreglo else []
	return resultado


def bloques(pagina, etiquetas: str) -> list[str]:
	"""Texto de cada elemento indicado (para exigir «Próximamente» en la misma línea que el módulo)."""
	html = re.sub(r"<(style|script)\b.*?</\1>", " ", sitio.leer(pagina), flags=re.S | re.I)
	return [" ".join(re.sub(r"<[^>]+>", " ", m.group(2)).split())
		for m in re.finditer(rf"<({etiquetas})\b[^>]*>(.*?)</\1>", html, re.S)]


class ModulosEnPlanes(unittest.TestCase):
	# H-MOD criterio 1 · RN-1
	def test_modulos_incluidos(self):
		self.assertEqual(lista_en_planes("modulos"), MODULOS)

	# [H-V5] Cambia (superada H-MOD criterio 1, decisión de Joy 2026-12-09) · criterio 1 · RN-2: ningún plan declara `pronto`
	def test_ningun_plan_declara_pronto(self):
		self.assertEqual(lista_en_planes("pronto"), SIN_PRONTO)
		self.assertNotRegex(sitio.bloque_planes(), r"\bpronto\b", "PLANES todavía declara `pronto`")

	# H-116 criterio 1 · RN-1 · RN-2 (excepción para One) · ADR 0003
	def test_industrias_solo_en_one(self):
		self.assertEqual(lista_en_planes("industrias"), INDUSTRIAS)


class PersonasIncluidas(unittest.TestCase):
	# [H-V5] Sustituye a PersonasSoloProximamente (superada H-MOD criterio 3, decisión de Joy 2026-12-09)
	# criterio 5 · RN-2: ninguna de las 12 páginas, sus JSON-LD ni landing.js dicen «próximamente», «sin costo extra», «llega a Next/One» ni «en camino»
	def test_sin_proximamente_en_ningun_lado(self):
		self.assertEqual(hallazgos(EN_CAMINO), [])

	# criterio 7 · plataforma: cada módulo de personas lleva la etiqueta del plan que lo incluye
	def test_plataforma(self):
		lineas = [l for l in bloques(sitio.RAIZ / "plataforma" / "index.html", "li") if PERSONAS.search(l)]
		self.assertTrue(lineas, "La plataforma ya no nombra los módulos de personas")
		self.assertEqual([l for l in lineas if PRONTO_TEXTO.search(l) or not l.endswith(" Next")], [])

	# criterio 8 · «qué es un ERP»: el alcance de Next (párrafo y tabla de etapas) nombra RR. HH. y nómina como parte de Next
	def test_alcance_de_next_en_el_blog(self):
		pagina = sitio.RAIZ / "blog" / "que-es-un-erp" / "index.html"
		alcance = [b for b in bloques(pagina, "p|tr") if "punto de venta" in b.lower() and PERSONAS.search(b)]
		self.assertEqual([b for b in alcance if PRONTO_TEXTO.search(b)], [])
		self.assertTrue([b for b in alcance if "Es el alcance de Univia Next, que además incluye recursos humanos y nómina." in b],
			"El párrafo de Next no dice «que además incluye recursos humanos y nómina»")
		etapa = [b for b in alcance if b.startswith("Expansión (Next)")]
		self.assertEqual(len(etapa), 1, "Falta la fila «Expansión (Next)»")
		self.assertIn("+ Punto de venta, plataformas de pago, manufactura, RR. HH. y nómina", etapa[0])
		self.assertTrue(etapa[0].endswith("62 horas"), "La fila «Expansión (Next)» ya no es de 62 horas")


class SinLoQueNoSeOfrece(unittest.TestCase):
	# H-MOD criterios 4 y 5 · RN-2
	def test_modulos_retirados_o_no_publicados(self):
		self.assertEqual(hallazgos(RETIRADO), [])


if __name__ == "__main__":
	unittest.main()
