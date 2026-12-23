"""Escribe en el HTML los planes y precios de `assets/js/landing.js` (H-156 · RN-1 · ADR 0003), para que se vean sin
JavaScript: las 4 tarjetas mensuales en `#plans` (inicio y /planes/) y las filas de `#plan-table` (/planes/).

Tras cambiar `PLANES` o la implementación (nada se edita a mano en el HTML):
1. Cambia `assets/js/landing.js` y sube su `?v=` en las páginas que lo cargan.
2. Corre `python scripts/sincronizar_planes.py`.
3. Actualiza la fecha de las páginas que cambiaron y corre `python scripts/fechas_paginas.py --actualizar`.

El marcado es el mismo que pintan `renderPlanes()` y `renderTabla()` (lo vigila
`tests/navegador/test_h156_planes_sin_javascript.py`): si cambias uno, cambia el otro. La única diferencia es el `href` de
los botones «Quiero <plan>»: aquí `#contacto` (sin JavaScript la agenda no funciona) y con JavaScript `#agenda`.

Opciones: `--raiz <carpeta>` (por omisión, la raíz de este repo) y `--comprobar` (no escribe; sale con 1 y nombra las
páginas con desfase, con 0 si no). Sale con 2, sin escribir, si no puede leer `landing.js` o las páginas.
No se publica: `scripts` está en `FUERA` de `build_produccion.py`.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from html import escape
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from tests.estaticas import sitio  # noqa: E402  (usd() y localizador del bloque generado)

PAGINAS = {"/": ("index.html", ("plans",)), "/planes/": ("planes/index.html", ("plans", "plan-table"))}
# Cadenas y comentarios del literal de JS; lo demás (claves, números, signos) pasa a JSON casi tal cual.
PIEZAS_JS = re.compile(r"'(?:\\.|[^'\\])*'|/\*.*?\*/|//[^\n]*|[A-Za-z_]\w*(?=\s*:)", re.S)


def leer_planes(js: str) -> list[dict]:
	"""`var PLANES=[...]` de landing.js como lista de diccionarios."""
	m = re.search(r"var PLANES=(\[.*?\n\s*\]);", js, re.S)
	if not m:
		raise ValueError("no se encontró `var PLANES=[...]`")

	def a_json(pieza: re.Match) -> str:
		t = pieza.group(0)
		if t.startswith("/"):
			return ""
		if t.startswith("'"):
			return json.dumps(re.sub(r"\\(.)", r"\1", t[1:-1]))
		return f'"{t}"'

	return json.loads(re.sub(r",(\s*[\]}])", r"\1", PIEZAS_JS.sub(a_json, m.group(1))))


def leer_implementacion(js: str) -> float:
	m = re.search(r"var implementacion=([\d.]+);", js)
	if not m:
		raise ValueError("no se encontró `var implementacion=`")
	return float(m.group(1))


def numero(n: float) -> str:
	"""Como `''+n` en JavaScript para estas cifras: 8.0 → «8»."""
	return str(int(n)) if float(n).is_integer() else str(n)


def anual(p: dict) -> float:
	return math.floor(p["mensual"] * 12 * (100 - p["dto"]) + 0.5) / 100  # igual que anual() de landing.js


def t(texto: str) -> str:
	return escape(texto, quote=False)


def lista(items: list[str], atributos: str = "") -> str:
	return f"<ul{atributos}>" + "".join(f"<li>{t(i)}</li>" for i in items) + "</ul>"


def asterisco() -> str:
	return '<a class="ast" href="#nota-activacion" aria-label="Ver la nota sobre la activación">*</a>'


def tarjeta(p: dict, implementacion: float) -> list[str]:
	"""Las líneas de una tarjeta mensual (mismo marcado que `renderPlanes()`)."""
	usd = sitio.usd
	destacado = p.get("destacado")
	etiqueta = f"Costo de implementación: {usd(implementacion)}. Activación: {usd(p['activacion'])} + IVA, pago único."
	modulos = "<ul>" + (f'<li class="inherit">{t(p["hereda"])}</li>' if p.get("hereda") else "")
	modulos += "".join(f"<li>{t(m)}</li>" for m in p["modulos"]) + "</ul>"
	lineas = [
		f'<article class="plan{" featured" if destacado else ""}">',
		f"\t<h3>{t(p['nombre'])}</h3>",
		f'\t<p class="for">{t(p["para"])}</p>',
		f'\t<div class="price"><b>{usd(p["mensual"])}</b><small>al mes + IVA</small></div>',
		f'\t<div class="arranque" role="group" aria-label="{escape(etiqueta)}">',
		'\t\t<p class="et">Costo de implementación</p>',
		f'\t\t<p class="cero"><span class="rayo" aria-hidden="true">\u26a1\ufe0e</span>{usd(implementacion)}</p>',
		f'\t\t<p class="costo">Activación: <span class="nw">{usd(p["activacion"])} + IVA{asterisco()}</span>, <span class="nw">pago único</span></p>',
		"\t</div>",
		'\t<div class="cola">',
		"\t\t" + lista([f"{numero(p['usuarios'])} usuarios · 1 empresa (RUC)", f"{numero(p['horasActivacion'])} h de activación"], ' class="datos"'),
		"\t\t" + modulos,
	]
	if p.get("industrias"):
		lineas += [
			'\t\t<p class="grupo-titulo">Módulos por industria incluidos</p>',
			"\t\t" + lista(p["industrias"], ' class="industrias"'),
			'\t\t<p class="industrias-cierre">¿Tu sector es otro? Lo revisamos en la demo.</p>',
		]
	nombre = p["nombre"].replace("Univia ", "", 1)
	lineas += [
		f'\t\t<a class="btn {"btn-primary" if destacado else "btn-ghost"}" href="#contacto">Quiero {t(nombre)}</a>',
		"\t</div>",
		"</article>",
	]
	return lineas


def filas(planes: list[dict], implementacion: float) -> list[str]:
	"""Las filas de la tabla comparativa (mismo marcado que `renderTabla()`)."""
	usd = sitio.usd

	def fila(rotulo: str, celda, ast: bool = False, clase: str = "") -> str:
		celdas = "".join(celda(p) for p in planes)
		atributo = f' class="{clase}"' if clase else ""
		return f'<tr{atributo}><th scope="row">{t(rotulo)}{asterisco() if ast else ""}</th>{celdas}</tr>'

	def td(valor) -> object:
		return lambda p: f"<td>{t(valor(p))}</td>"

	def industrias(p: dict) -> str:
		if not p.get("industrias"):
			return '<td class="no"><span aria-hidden="true">—</span><span class="sr-only">No incluye</span></td>'
		return '<td><span class="ind-rotulo">Incluidos</span>' + lista(p["industrias"], ' class="ind-lista"') + "</td>"

	return [
		fila("Usuarios incluidos", td(lambda p: numero(p["usuarios"]))),
		fila("Empresas (RUC) incluidas", td(lambda p: "1")),
		fila("Mensualidad (+\u00a0IVA)", td(lambda p: usd(p["mensual"]))),
		fila("Costo de implementación", td(lambda p: usd(implementacion))),
		fila("Activación (pago único, +\u00a0IVA)", td(lambda p: usd(p["activacion"])), ast=True),
		fila("Horas de activación", td(lambda p: f"{numero(p['horasActivacion'])} horas")),
		fila("De esas horas, capacitación", td(lambda p: f"{numero(p['horasCapacitacion'])} de {numero(p['horasActivacion'])} horas"), clase="sub"),
		fila("Descuento por pago anual", td(lambda p: f"{numero(p['dto'])} %")),
		fila("Total anual con descuento (+\u00a0IVA)", td(lambda p: usd(anual(p)))),
		fila("Módulos por industria", industrias),
	]


def escribir_bloque(html: str, identificador: str, lineas: list[str]) -> str:
	"""Reemplaza el contenido de `#identificador`, con la sangría de su etiqueta."""
	inicio, fin = sitio.interior(html, identificador)
	apertura = html.rfind("<", 0, inicio)
	sangria = html[html.rfind("\n", 0, apertura) + 1 : apertura]
	cuerpo = "".join(f"\n{sangria}\t{linea}" for linea in lineas)
	return html[:inicio] + cuerpo + f"\n{sangria}" + html[fin:]


def main(argv: list[str] | None = None) -> int:
	opciones = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	opciones.add_argument("--raiz", type=Path, default=REPO, help="raíz del sitio (por omisión, este repo)")
	opciones.add_argument("--comprobar", action="store_true", help="no escribe: sale con 1 si hay desfase")
	args = opciones.parse_args(argv)
	raiz = args.raiz.resolve()

	# Primero se arman TODAS las páginas; si una falla, no se escribe ninguna.
	try:
		js = (raiz / "assets" / "js" / "landing.js").read_text(encoding="utf-8")
		planes, implementacion = leer_planes(js), leer_implementacion(js)
		bloques = {
			"plans": [linea for p in planes for linea in tarjeta(p, implementacion)],
			"plan-table": filas(planes, implementacion),
		}
		cambios = {}
		for camino, (archivo, identificadores) in PAGINAS.items():
			original = (raiz / archivo).read_bytes().decode("utf-8")
			nuevo = original
			for identificador in identificadores:
				nuevo = escribir_bloque(nuevo, identificador, bloques[identificador])
			if nuevo != original:
				cambios[camino] = (raiz / archivo, nuevo)
	except (OSError, ValueError, KeyError) as error:
		print(f"No se pudieron escribir los planes: {error!r}", file=sys.stderr)
		return 2

	if args.comprobar:
		if cambios:
			print("Planes distintos de PLANES (corre python scripts/sincronizar_planes.py):")
			print("\n".join(cambios))
			return 1
		print("Sin desfase: las tarjetas y la tabla escritas coinciden con PLANES.")
		return 0
	for camino, (pagina, nuevo) in cambios.items():
		pagina.write_bytes(nuevo.encode("utf-8"))
		print(f"actualizada {camino}")
	print(f"{len(cambios)} página(s) actualizada(s).")
	return 0


if __name__ == "__main__":
	sys.exit(main())
