"""El sitio no promete lo que no está decidido (H-38, univia-landing#38 · RN-2, RN-3, RN-9).

Escenario: precios.feature «no se promete lo que no está decidido» (repo privado univia-landing-specs).
Lista de patrones prohibidos, no «cualquier %»: los descuentos anuales y de las bolsas de horas están permitidos (RN-10).
"""

import json
import re
import unittest

from tests.estaticas import sitio

BLOQUES = re.compile(r"<(style|script)\b[^>]*>.*?</\1>", re.S | re.I)
ETIQUETAS = re.compile(r"<[^>]+>")

LIMITES = [  # criterio 1 · RN-2 · RN-9
	r"hasta \d+ (usuarios|compañías|empresas)",
	r"usuarios ilimitados|compañías ilimitadas",
	r"consolidaci[oó]n",
	r"v[aá]lid[oa]s? hasta",
	r"usuarios? simult[aá]neos?",  # RN-11: solo se publican usuarios incluidos y 1 empresa
	r"(usuarios|empresas|compañías) adicionales",
]
CIFRAS = [  # criterio 2 · RN-3
	r"[+−-]\s?\d+\s?%",
	r"\d+\s?%\s+(de eficiencia|menos errores|más ágil|de tiempo)",
	r"beneficios medibles",
]
VERTICALES = [r"m[oó]dulos? verticales", r"tu industria"]  # criterio 3 · RN-2
SELLO = [r"m[aá]s elegido"]  # criterio 4 · RN-3


def texto(pagina) -> str:
	"""Lo que lee el visitante y los buscadores: el texto sin estilos ni scripts, más los JSON-LD."""
	html = sitio.leer(pagina)
	visible = ETIQUETAS.sub(" ", BLOQUES.sub(" ", html))
	return visible + " " + json.dumps(sitio.json_ld(pagina), ensure_ascii=False)


def hallazgos(patrones: list[str]) -> list[str]:
	encontrados = []
	fuentes = [(sitio.ruta(p), texto(p)) for p in sitio.paginas()] + [("landing.js", sitio.landing_js())]
	for donde, contenido in fuentes:
		for patron in patrones:
			for m in re.finditer(patron, contenido, re.I):
				encontrados.append(f"{donde}: «{m.group(0)}»")
	return encontrados


class TestSinPromesasSinDecidir(unittest.TestCase):
	# H-38 criterio 1 · RN-2 · RN-9
	def test_sin_topes_consolidacion_ni_vigencias(self):
		self.assertEqual(hallazgos(LIMITES), [])

	# H-38 criterio 2 · RN-3
	def test_sin_cifras_de_resultados(self):
		self.assertEqual(hallazgos(CIFRAS), [])

	# H-38 criterio 3 · RN-2 · decisión de Joffre 2026-11-30
	def test_sin_verticales(self):
		self.assertEqual(hallazgos(VERTICALES), [])

	# H-38 criterio 4 · RN-3
	def test_sin_sello_mas_elegido(self):
		self.assertEqual(hallazgos(SELLO), [])

	# H-38 criterio 4 · el plan destacado conserva su jerarquía
	def test_smart_sigue_destacado(self):
		self.assertRegex(sitio.landing_js(), r"\{id:'smart'[^\n]*destacado:true")


if __name__ == "__main__":
	unittest.main()
