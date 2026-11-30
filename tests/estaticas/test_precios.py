"""Precios del sitio: «+ IVA» y fuente única (H-35, univia-landing#35).

Escenarios: specs/spec/escenarios/precios.feature (repo privado univia-landing-specs).
"""

import html
import re
import unittest

from tests.estaticas import sitio

# Montos en USD como los escribe el sitio: $79,99 · $1.500 · $40
MONTO = re.compile(r"\$\d{1,3}(?:\.\d{3})*(?:,\d{2})?")
# El IVA se considera dicho si la frase del monto lo menciona («+ IVA», «más IVA», «sin IVA»…)
IVA = re.compile(r"\bIVA\b")
FIN_DE_FRASE = re.compile(r"[.!?](?=\s|$)|\n")
# Etiquetas en línea: no cortan la frase (<b>$40,00</b><small>por hora</small> es una sola frase)
EN_LINEA = re.compile(r"</?(?:a|b|strong|em|i|small|span|abbr|sup|sub)\b[^>]*>", re.I)
ETIQUETA = re.compile(r"<[^>]+>")
NO_VISIBLE = re.compile(r"<(script|style)\b.*?</\1>", re.S | re.I)
META = re.compile(r'<meta\s+(?:name|property)="(?:description|og:description|twitter:description)"\s+content="([^"]*)"')


def sin_iva_obligatorio(texto: str, inicio: int, monto: str) -> bool:
	"""Montos que no son precio: $0 (sin costo) y lo que se ahorra («ahorras $4 por hora»)."""
	return monto == "$0" or texto[max(0, inicio - 12) : inicio].lower().rstrip().endswith("ahorras")


def frases_con_monto_sin_iva(texto: str) -> list[str]:
	"""Fragmentos donde aparece un monto y la frase no dice IVA."""
	malos = []
	for m in MONTO.finditer(texto):
		if sin_iva_obligatorio(texto, m.start(), m.group()):
			continue
		fin = FIN_DE_FRASE.search(texto, m.end())
		frase = texto[m.start() : fin.start() if fin else len(texto)]
		inicio_frase = max(texto.rfind("\n", 0, m.start()), texto.rfind(". ", 0, m.start()))
		frase_completa = texto[inicio_frase + 1 : m.start()] + frase
		if not IVA.search(frase_completa):
			malos.append(" ".join(frase_completa.split())[:90])
	return list(dict.fromkeys(malos))  # una vez por frase, aunque tenga varios montos


def textos(pagina) -> dict[str, str]:
	"""Texto visible, metadatos y textos del JSON-LD de una página."""
	crudo = sitio.leer(pagina)
	visible = EN_LINEA.sub(" ", NO_VISIBLE.sub("\n", crudo))
	visible = html.unescape(ETIQUETA.sub("\n", visible))
	partes = {"visible": visible, "meta": "\n".join(html.unescape(c) for c in META.findall(crudo))}

	def cadenas(nodo):
		if isinstance(nodo, str):
			yield nodo
		elif isinstance(nodo, dict):
			for v in nodo.values():
				yield from cadenas(v)
		elif isinstance(nodo, list):
			for v in nodo:
				yield from cadenas(v)

	partes["json-ld"] = "\n".join(c for bloque in sitio.json_ld(pagina) for c in cadenas(bloque))
	return partes


class TestPreciosConIva(unittest.TestCase):
	# RN-8 · H-35 criterio 1 · precios.feature «todo precio lleva «+ IVA»»
	def test_todo_precio_dice_iva(self):
		faltan = []
		for pagina in sitio.paginas():
			for donde, texto in textos(pagina).items():
				faltan += [f"{sitio.ruta(pagina)} ({donde}): {f}" for f in frases_con_monto_sin_iva(texto)]
		self.assertEqual(faltan, [], f"{len(faltan)} precios sin «+ IVA»:\n" + "\n".join(faltan))


class TestReglaDeIva(unittest.TestCase):
	"""La regla de la prueba, con ejemplos: si estas fallan, la prueba de arriba no es de fiar."""

	def test_detecta_precio_sin_iva(self):
		self.assertEqual(len(frases_con_monto_sin_iva("Start cuesta $79,99 al mes.")), 1)

	def test_acepta_precio_con_iva_en_la_frase(self):
		self.assertEqual(frases_con_monto_sin_iva("Start cuesta $79,99 al mes, Smart $149,99 + IVA."), [])
		self.assertEqual(frases_con_monto_sin_iva("Precios sin IVA: Start $79,99 al mes."), [])

	def test_el_iva_de_otra_frase_no_cuenta(self):
		self.assertEqual(len(frases_con_monto_sin_iva("Start cuesta $79,99.\nTodo + IVA.")), 1)

	def test_cero_y_ahorro_no_son_precio(self):
		self.assertEqual(frases_con_monto_sin_iva("$0 de implementación. Ahorras $4 por hora."), [])


if __name__ == "__main__":
	unittest.main()
