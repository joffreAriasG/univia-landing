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
		"Tickets de soporte"],
	"one": ["Proyectos", "Integraciones por API REST", "Webhooks y datos en tiempo real"],
}
PRONTO = {"start": [], "smart": [],
	"next": ["RR. HH.: reclutamiento, asistencia, turnos y evaluaciones", "Nómina"], "one": []}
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

	# H-MOD criterio 1 · RN-2
	def test_proximamente_solo_en_next(self):
		self.assertEqual(lista_en_planes("pronto"), PRONTO)

	# H-116 criterio 1 · RN-1 · RN-2 (excepción para One) · ADR 0003
	def test_industrias_solo_en_one(self):
		self.assertEqual(lista_en_planes("industrias"), INDUSTRIAS)


class PersonasSoloProximamente(unittest.TestCase):
	# H-MOD criterio 3 · inicio y planes: cada frase (también del JSON-LD) que las nombra dice «Próximamente»
	def test_inicio_y_planes(self):
		sin = []
		for camino in ("index.html", "planes/index.html"):
			for frase in re.split(r"(?<!RR\.)(?<!HH\.)(?<=\.)\s+|[\n\"]", texto(sitio.RAIZ / camino)):
				if PERSONAS.search(frase) and not PRONTO_TEXTO.search(frase):
					sin.append(f"{camino}: «{' '.join(frase.split())}»")
		self.assertEqual(sin, [])

	# H-MOD criterio 3 · plataforma: cada módulo de personas lleva la etiqueta
	def test_plataforma(self):
		lineas = [l for l in bloques(sitio.RAIZ / "plataforma" / "index.html", "li") if PERSONAS.search(l)]
		self.assertTrue(lineas, "La plataforma ya no nombra los módulos de personas")
		self.assertEqual([l for l in lineas if not PRONTO_TEXTO.search(l)], [])

	# H-MOD criterio 3 · «qué es un ERP»: donde se describe el alcance de Next (junto al punto de venta)
	def test_alcance_de_next_en_el_blog(self):
		pagina = sitio.RAIZ / "blog" / "que-es-un-erp" / "index.html"
		alcance = [b for b in bloques(pagina, "p|tr") if "punto de venta" in b.lower() and PERSONAS.search(b)]
		self.assertTrue(alcance, "El artículo ya no describe el alcance de Next")
		self.assertEqual([b for b in alcance if not PRONTO_TEXTO.search(b)], [])


class SinLoQueNoSeOfrece(unittest.TestCase):
	# H-MOD criterios 4 y 5 · RN-2
	def test_modulos_retirados_o_no_publicados(self):
		self.assertEqual(hallazgos(RETIRADO), [])


if __name__ == "__main__":
	unittest.main()
