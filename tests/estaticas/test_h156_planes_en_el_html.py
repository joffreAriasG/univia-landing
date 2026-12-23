"""Los planes y precios vienen escritos en el HTML (H-156, univia-landing#156 · RN-1, RN-8, RN-10, RN-11, RN-12 · ADR 0003).

Historia: specs/spec/historias/H-156-planes-en-el-html.md (repo privado univia-landing-specs), criterios 1 a 3 (parte
estática), 6 y 8. Escenarios: precios.feature «los precios escritos coinciden con PLANES» y «todo precio lleva «+ IVA»»;
propuestos A y C de la historia. Lo que se ve sin JavaScript está en tests/navegador/test_h156_planes_sin_javascript.py.

Interfaz del script (la fijan estas pruebas, igual que la de `sincronizar_contacto.py`):
	python scripts/sincronizar_planes.py [--raiz CARPETA] [--comprobar]
	- Sin `--comprobar`: escribe en `#plans` (inicio y /planes/) las 4 tarjetas mensuales y en `#plan-table` (/planes/)
	  la tabla, con `PLANES` e `implementacion` de `assets/js/landing.js` de esa raíz. Solo escribe lo que cambia. Sale con 0.
	- `--comprobar`: no escribe. Sale con 0 sin desfase; con 1 si lo hay, y nombra cada página desfasada por su ruta pública.
Las cifras no se escriben aquí: se leen de `PLANES`. Las pruebas del script corren sobre una COPIA temporal del sitio.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from tests.estaticas import sitio
from tests.estaticas.test_modulos import lista_en_planes
from tests.estaticas.test_sincronizar_contacto import NO_COPIAR, foto

NOMBRE = "sincronizar_planes.py"
SCRIPT = sitio.RAIZ / "scripts" / NOMBRE
PAGINAS = {"/": "index.html", "/planes/": "planes/index.html"}
CERO = "$0,00"
MONTO = re.compile(r"\$\d{1,3}(?:\.\d{3})*(?:,\d{2})?")
SIN_CIERRE = {"br", "img", "input", "meta", "link", "hr", "source", "use", "path", "wbr"}


class Nodo:
	def __init__(self, tag: str, atributos: dict, padre=None):
		self.tag, self.a, self.padre, self.hijos = tag, atributos, padre, []

	def texto(self) -> str:
		return " ".join(self._crudo().split())

	def _crudo(self) -> str:
		return "".join(h if isinstance(h, str) else h._crudo() for h in self.hijos)

	def todos(self, tag: str | None = None, clase: str | None = None) -> list["Nodo"]:
		salida = []
		for h in self.hijos:
			if isinstance(h, str):
				continue
			if (tag is None or h.tag == tag) and (clase is None or clase in (h.a.get("class") or "").split()):
				salida.append(h)
			salida += h.todos(tag, clase)
		return salida


class Arbol(HTMLParser):
	def __init__(self):
		super().__init__(convert_charrefs=True)
		self.raiz = self.actual = Nodo("#doc", {})

	def handle_starttag(self, tag, attrs):
		nodo = Nodo(tag, dict(attrs), self.actual)
		self.actual.hijos.append(nodo)
		if tag not in SIN_CIERRE:
			self.actual = nodo

	def handle_startendtag(self, tag, attrs):
		self.actual.hijos.append(Nodo(tag, dict(attrs), self.actual))

	def handle_endtag(self, tag):
		nodo = self.actual
		while nodo.padre is not None and nodo.tag != tag:
			nodo = nodo.padre
		if nodo.padre is not None:
			self.actual = nodo.padre

	def handle_data(self, data):
		self.actual.hijos.append(data)


def por_id(html: str, identificador: str) -> Nodo:
	arbol = Arbol()
	arbol.feed(html)
	encontrados = [n for n in arbol.raiz.todos() if n.a.get("id") == identificador]
	if len(encontrados) != 1:
		raise AssertionError(f"Debe haber un solo #{identificador}; hay {len(encontrados)}")
	return encontrados[0]


def implementacion(js: str) -> float:
	m = re.search(r"var implementacion=([\d.]+);", js)
	if not m:
		raise AssertionError("No se encontró `var implementacion=` en assets/js/landing.js")
	return float(m.group(1))


def nombres() -> dict[str, str]:
	return dict(re.findall(r"\{id:'(\w+)', nombre:'([^']*)'", sitio.bloque_planes()))


def anual(p: dict) -> float:
	return round(p["mensual"] * 12 * (100 - p["dto"])) / 100  # igual que anual() de landing.js


def tarjetas(caso: unittest.TestCase, camino: str) -> dict[str, Nodo]:
	"""Las tarjetas escritas en el HTML de la página, por id de plan (falla con un mensaje claro si no están las 4)."""
	cartas = por_id(sitio.leer(sitio.RAIZ / PAGINAS[camino]), "plans").todos("article", "plan")
	caso.assertEqual(len(cartas), 4, f"{camino}: el HTML debe traer 4 tarjetas escritas en #plans y trae {len(cartas)}")
	return dict(zip(sitio.planes(), cartas))


def filas_de_la_tabla(caso: unittest.TestCase) -> list[list[str]]:
	tabla = por_id(sitio.leer(sitio.RAIZ / "planes" / "index.html"), "plan-table")
	filas = [[c.texto() for c in tr.hijos if not isinstance(c, str) and c.tag in ("th", "td")] for tr in tabla.todos("tr")]
	caso.assertTrue(filas, "/planes/: #plan-table está vacía en el HTML; faltan las filas de la tabla comparativa")
	return filas


class TarjetasEscritas(unittest.TestCase):
	# RN-1 · RN-8 · RN-11 · RN-12 · H-156 criterios 1 y 3 (parte estática)
	def test_1_y_3_cada_tarjeta_trae_las_cifras_de_planes(self):
		cero = sitio.usd(implementacion(sitio.landing_js()))
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				for i, carta in tarjetas(self, camino).items():
					p = sitio.planes()[i]
					usuarios = re.search(rf"\{{id:'{i}'.*?usuarios:(\d+)", sitio.bloque_planes()).group(1)
					self.assertEqual([h.texto() for h in carta.todos("h3")], [nombres()[i]])
					precio = carta.todos("div", "price")
					self.assertEqual(len(precio), 1, f"{camino} {i}: falta el bloque del precio")
					self.assertEqual([b.texto() for b in precio[0].todos("b")], [sitio.usd(p["mensual"])])
					self.assertEqual([s.texto() for s in precio[0].todos("small")], ["al mes + IVA"])
					arranque = carta.todos("div", "arranque")
					self.assertEqual(len(arranque), 1, f"{camino} {i}: falta el bloque de implementación y activación")
					texto = arranque[0].texto()
					self.assertIn("Costo de implementación", texto)
					self.assertIn(cero, texto)
					self.assertIn(f"Activación: {sitio.usd(p['activacion'])} + IVA*, pago único", texto)
					self.assertEqual(
						[li.texto() for ul in carta.todos("ul", "datos") for li in ul.todos("li")],
						[f"{usuarios} usuarios · 1 empresa (RUC)", f"{int(p['horasActivacion'])} h de activación"],
					)

	# RN-11 · H-156 criterios 1 y 3 (parte estática): módulos de cada plan e industrias de One
	def test_1_y_3_cada_tarjeta_trae_modulos_e_industrias(self):
		modulos, industrias = lista_en_planes("modulos"), lista_en_planes("industrias")
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				for i, carta in tarjetas(self, camino).items():
					items = [li.texto() for li in carta.todos("li") if "inherit" not in (li.a.get("class") or "")]
					for esperado in modulos[i] + industrias[i]:
						self.assertIn(esperado, items, f"{camino} {i}: falta «{esperado}»")


class TablaEscrita(unittest.TestCase):
	# RN-1 · RN-8 · RN-11 · H-156 criterio 2 (parte estática): mismas filas, orden y valores que sale de PLANES
	def test_2_la_tabla_trae_las_filas_de_planes(self):
		filas = filas_de_la_tabla(self)
		planes = list(sitio.planes().items())
		usuarios = dict(re.findall(r"\{id:'(\w+)'.*?usuarios:(\d+)", sitio.bloque_planes()))
		cero = sitio.usd(implementacion(sitio.landing_js()))
		industrias = lista_en_planes("industrias")
		rotulos = [f[0].rstrip("*").strip() for f in filas]
		esperados = {
			"Usuarios incluidos": [usuarios[i] for i, _ in planes],
			"Empresas (RUC) incluidas": ["1"] * 4,
			"Mensualidad (+ IVA)": [sitio.usd(p["mensual"]) for _, p in planes],
			"Costo de implementación": [cero] * 4,
			"Activación (pago único, + IVA)": [sitio.usd(p["activacion"]) for _, p in planes],
			"Horas de activación": [f"{int(p['horasActivacion'])} horas" for _, p in planes],
			"De esas horas, capacitación": [f"{int(p['horasCapacitacion'])} de {int(p['horasActivacion'])} horas" for _, p in planes],
			"Descuento por pago anual": [f"{int(p['dto'])} %" for _, p in planes],
			"Total anual con descuento (+ IVA)": [sitio.usd(anual(p)) for _, p in planes],
		}
		self.assertEqual(rotulos, list(esperados) + ["Módulos por industria"], "Las filas u orden de la tabla no son las de landing.js")
		for rotulo, fila in zip(rotulos, filas):
			with self.subTest(fila=rotulo):
				if rotulo in esperados:
					self.assertEqual(fila[1:], esperados[rotulo])
				else:
					for (i, _), celda in zip(planes, fila[1:]):
						if industrias[i]:
							for industria in industrias[i]:
								self.assertIn(industria, celda)
						else:
							self.assertEqual(celda, "—No incluye")


class IvaEnLoEscrito(unittest.TestCase):
	# RN-8 · H-156 criterio 8 · precios.feature «todo precio lleva «+ IVA»»: el monto lo lleva en su bloque o en el rótulo
	def test_8_cada_monto_de_las_tarjetas_lleva_iva_en_su_bloque(self):
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				for i, carta in tarjetas(self, camino).items():
					bloques = carta.todos("div", "price") + carta.todos("p", "costo")
					en_bloques = []
					for bloque in bloques:
						montos = MONTO.findall(bloque.texto())
						en_bloques += montos
						if montos:
							self.assertIn("+ IVA", bloque.texto(), f"{camino} {i}: precio sin «+ IVA»")
					en_bloques += [m for p in carta.todos("p", "cero") for m in MONTO.findall(p.texto())]
					self.assertEqual(sorted(MONTO.findall(carta.texto())), sorted(en_bloques),
						f"{camino} {i}: hay montos fuera de los bloques de precio, activación e implementación")
					self.assertEqual([p.texto().lstrip("⚡︎") for p in carta.todos("p", "cero")], [CERO])

	# RN-8 · H-156 criterio 8: en la tabla, toda fila con montos dice «+ IVA» en su rótulo, salvo la implementación $0,00
	def test_8_cada_fila_con_montos_dice_iva_en_su_rotulo(self):
		con_montos = 0
		for fila in filas_de_la_tabla(self):
			montos = MONTO.findall(" ".join(fila[1:]))
			if not montos:
				continue
			con_montos += 1
			with self.subTest(fila=fila[0]):
				if fila[0] == "Costo de implementación":
					self.assertEqual(set(montos), {CERO})
				else:
					self.assertIn("+ IVA", fila[0])
		self.assertEqual(con_montos, 4, "Se esperaban 4 filas con montos: mensualidad, implementación, activación y total anual")


class ScriptDeSincronizacion(unittest.TestCase):
	"""Cada prueba corre el script sobre su propia copia del sitio; nunca toca el repo."""

	def setUp(self):
		# RN-1 · H-156 criterio 6: hasta que exista el script, todo este grupo falla aquí
		self.assertTrue(SCRIPT.exists(), f"falta scripts/{NOMBRE} (H-156, criterio 6)")
		temporal = tempfile.TemporaryDirectory()
		self.addCleanup(temporal.cleanup)
		self.tmp = Path(temporal.name)
		self.copia = self.tmp / "sitio"
		shutil.copytree(sitio.RAIZ, self.copia, ignore=NO_COPIAR)

	def correr(self, *args: str) -> subprocess.CompletedProcess:
		return subprocess.run(
			[sys.executable, str(self.copia / "scripts" / NOMBRE), "--raiz", str(self.copia), *args],
			cwd=self.tmp, env={**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"},
			capture_output=True, text=True, encoding="utf-8",
		)

	def cambiar(self, patron: str, nuevo: str) -> None:
		"""Cambia una sola vez algo de landing.js en la copia."""
		landing = self.copia / "assets" / "js" / "landing.js"
		texto, n = re.subn(patron, nuevo, landing.read_text(encoding="utf-8"), count=1)
		self.assertEqual(n, 1, f"No se pudo cambiar {patron!r} en la copia de landing.js")
		landing.write_text(texto, encoding="utf-8", newline="\n")

	def assert_nombra_ambas_paginas(self, proceso: subprocess.CompletedProcess):
		salida = proceso.stdout + proceso.stderr
		self.assertEqual(proceso.returncode, 1, f"--comprobar con desfase debe salir con 1:\n{salida}")
		# «/» sola (no como parte de otra ruta) y «/planes/»
		self.assertRegex(salida, r"(?m)(^|\s)/(?=[:\s,]|$)", "No nombra la página de inicio («/»)")
		self.assertRegex(salida, r"(?m)(^|\s)/planes/(?=[:\s,]|$)", "No nombra «/planes/»")

	# H-156 criterio 6 · el sitio del repo está al día, y comprobar no escribe
	def test_6_comprobar_sale_0_sin_desfase_y_no_escribe(self):
		antes = foto(self.copia)
		proceso = self.correr("--comprobar")
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
		self.assertEqual(foto(self.copia), antes, "--comprobar escribió")

	# H-156 criterio 6 · sobre un sitio al día, sincronizar no toca nada (contenido ni mtime)
	def test_6_sincronizar_un_sitio_al_dia_no_cambia_nada(self):
		antes = foto(self.copia)
		proceso = self.correr()
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
		self.assertEqual(foto(self.copia), antes)

	# RN-1 · RN-10 · H-156 criterio 6 · cambia un precio de PLANES: sale con 1, nombra ambas páginas y no escribe
	def test_6_precio_cambiado_sale_1_y_nombra_ambas_paginas(self):
		self.cambiar(r"(?<=mensual:)[\d.]+", "81.23")  # el primero: Univia Start
		antes = foto(self.copia)
		self.assert_nombra_ambas_paginas(self.correr("--comprobar"))
		self.assertEqual(foto(self.copia), antes, "--comprobar escribió")

	# RN-12 · H-156 criterio 6 · lo mismo con la implementación
	def test_6_implementacion_cambiada_sale_1_y_nombra_ambas_paginas(self):
		self.cambiar(r"(?<=var implementacion=)[\d.]+", "7")
		self.assert_nombra_ambas_paginas(self.correr("--comprobar"))

	# RN-1 · H-156 criterio 6 · sin --comprobar la copia queda al día sin editar nada a mano, y solo cambian las 2 páginas
	def test_6_sincronizar_deja_la_copia_al_dia(self):
		viejo = sitio.usd(sitio.planes()["start"]["mensual"])
		self.cambiar(r"(?<=mensual:)[\d.]+", "81.23")  # el primero: Univia Start
		antes = foto(self.copia)
		proceso = self.correr()
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
		despues = foto(self.copia)
		self.assertEqual(sorted(despues), sorted(antes), "El script creó o borró archivos")
		self.assertEqual([k for k in antes if despues[k][0] != antes[k][0]], sorted(PAGINAS.values()))
		for camino, archivo in PAGINAS.items():
			with self.subTest(pagina=camino):
				start = por_id((self.copia / archivo).read_text(encoding="utf-8"), "plans").todos("article", "plan")[0]
				self.assertEqual([b.texto() for d in start.todos("div", "price") for b in d.todos("b")], [sitio.usd(81.23)])
		tabla = por_id((self.copia / "planes" / "index.html").read_text(encoding="utf-8"), "plan-table").texto()
		self.assertIn(sitio.usd(81.23), tabla)
		self.assertNotIn(viejo, tabla)
		proceso = self.correr("--comprobar")
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)


if __name__ == "__main__":
	unittest.main()
