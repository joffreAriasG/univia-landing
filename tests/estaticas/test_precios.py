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
	"""Montos que no son precio: $0 (sin costo), lo que se ahorra («ahorras $4 por hora») y el $0,00 de la
	implementación (H-78 criterio 5 · RN-12): solo cuando la frase nombra «implementación»."""
	if monto == "$0,00":
		return "implementaci" in texto[max(0, inicio - 60) : inicio].lower()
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


def sin_filas_con_iva_en_el_rotulo(pagina) -> str:
	"""[H-156] En la tabla escrita desde PLANES, el «+ IVA» de las celdas está en el rótulo de su fila."""
	crudo = sitio.leer(pagina)
	if sitio.ruta(pagina) != "/planes/":
		return crudo
	inicio, fin = sitio.interior(crudo, "plan-table")
	tabla = re.sub(r'<tr\b[^>]*><th\b[^>]*>(?:(?!</th>).)*\+\sIVA(?:(?!</th>).)*</th>.*?</tr>', "", crudo[inicio:fin], flags=re.S)
	return crudo[:inicio] + tabla + crudo[fin:]


def textos(pagina, crudo: str | None = None) -> dict[str, str]:
	"""Texto visible, metadatos y textos del JSON-LD de una página."""
	if crudo is None:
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
			for donde, texto in textos(pagina, sin_filas_con_iva_en_el_rotulo(pagina)).items():
				faltan += [f"{sitio.ruta(pagina)} ({donde}): {f}" for f in frases_con_monto_sin_iva(texto)]
		self.assertEqual(faltan, [], f"{len(faltan)} precios sin «+ IVA»:\n" + "\n".join(faltan))


def montos_permitidos() -> set[str]:
	"""Todo monto que se puede escribir, derivado de PLANES y BOLSAS: con y sin centavos ($40 y $40,00)."""
	valores = {0.0}
	for p in sitio.planes().values():
		anual = round(p["mensual"] * 12 * (100 - p["dto"])) / 100  # igual que anual() de landing.js
		valores |= {p["mensual"], p.get("activacion", 0.0), anual, anual / 12}
	hora = sitio.bolsas()
	valores |= set(hora.values())
	valores |= {h * v for h, v in sitio.paquetes().values()}  # total del paquete: 10 × $31,50 = $315
	if "individual" in hora:  # «ahorras $4 por hora» = hora individual − precio de la bolsa
		valores |= {hora["individual"] - v for v in hora.values()}
	formatos = set()
	for v in valores:
		formatos.add(sitio.usd(v))
		if float(v).is_integer():
			formatos.add(sitio.usd(v).removesuffix(",00"))
	return formatos


class TestPreciosDeLaFuenteUnica(unittest.TestCase):
	# RN-1 · RN-10 · ADR 0003 · H-35 criterio 2 · precios.feature «los precios escritos coinciden con PLANES»
	def test_cada_monto_escrito_sale_de_planes_o_bolsas(self):
		permitidos = montos_permitidos()
		ajenos = []
		for pagina in sitio.paginas():
			for donde, texto in textos(pagina).items():
				for m in MONTO.finditer(texto):
					if m.group() not in permitidos:
						contexto = " ".join(texto[max(0, m.start() - 40) : m.end() + 20].split())
						ajenos.append(f"{sitio.ruta(pagina)} ({donde}): {m.group()} en «{contexto}»")
		self.assertEqual(ajenos, [], f"{len(ajenos)} montos que no salen de PLANES ni BOLSAS:\n" + "\n".join(ajenos))


class TestMontosDelBlogPorPlan(unittest.TestCase):
	# RN-1 · RN-8 · H-PUL criterio 7 (sin issue) · precios.feature «los precios escritos coinciden con PLANES»
	def test_hpul_7_cada_monto_del_articulo_es_el_de_su_plan_y_lleva_iva(self):
		start = sitio.planes()["start"]

		def formas(n):
			return {sitio.usd(n), sitio.usd(n).removesuffix(",00")}

		# artículo: los montos de Start que debe escribir (ningún otro); como-elegir-un-erp no lleva montos
		esperados = {
			"que-es-un-erp": [start["activacion"]],
			"como-elegir-un-erp": [],
			"excel-o-erp": [start["mensual"], start["activacion"]],
		}
		for nombre, valores in esperados.items():
			for donde, contenido in textos(sitio.RAIZ / "blog" / nombre / "index.html").items():
				if donde == "meta" or (donde == "json-ld" and nombre == "que-es-un-erp"):
					continue  # ahí no hay montos; los cubren las pruebas de todo el sitio
				montos = MONTO.findall(contenido)
				with self.subTest(articulo=nombre, donde=donde):
					for v in valores:
						self.assertTrue(formas(v) & set(montos), f"Falta {sitio.usd(v)} de Start")
					permitidos = set().union(*(formas(v) for v in valores)) if valores else set()
					self.assertEqual([m for m in montos if m not in permitidos], [], "Montos que no son de Start")
					self.assertEqual(frases_con_monto_sin_iva(contenido), [])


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

	# H-78 criterio 5: el $0,00 solo se admite como valor de la implementación; la activación vecina sigue con «+ IVA»
	def test_cero_de_implementacion_no_pide_iva(self):
		self.assertEqual(frases_con_monto_sin_iva("El costo de implementación es $0,00 en los cuatro planes."), [])
		self.assertEqual(frases_con_monto_sin_iva("Costo de implementación $0,00"), [])

	def test_cero_sin_implementacion_si_pide_iva(self):
		self.assertEqual(len(frases_con_monto_sin_iva("Start cuesta $0,00 al mes.")), 1)

	def test_activacion_vecina_sigue_con_iva(self):
		self.assertEqual(len(frases_con_monto_sin_iva("Costo de implementación $0,00. Activación: $280,00, pago único.")), 1)


if __name__ == "__main__":
	unittest.main()
