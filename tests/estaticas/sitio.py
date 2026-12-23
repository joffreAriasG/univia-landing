"""Ayudantes de las pruebas estáticas del sitio: leen las páginas y la fuente única sin navegador ni dependencias.

Las pruebas estáticas corren con `python -m unittest discover -s tests -t .` desde la raíz del repo.
"""

import json
import re
from functools import cache
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
# [H-109] Lista ÚNICA de carpetas que no son páginas del sitio (la usan las pruebas, `sincronizar_contacto.py` y
# `verificar_sitio.py`). Alineada con las carpetas de `FUERA` de `scripts/build_produccion.py`, más las cachés.
EXCLUIDAS = {"dist", "_site", ".git", ".github", ".claude", "scripts", "tests", "node_modules", ".venv", "__pycache__"}
JSON_LD = re.compile(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', re.S)

# [H-100] Número oficial de WhatsApp de Univia Tech, escrito UNA sola vez en las pruebas (criterio 7).
# Cambiar aquí y en `CONTACTO` de assets/js/landing.js a la vez. Las demás pruebas leen el número con `contacto()`.
NUMERO_OFICIAL = "593967364449"


@cache
def paginas() -> tuple[Path, ...]:
	"""Las páginas del sitio (cada `index.html`), sin `dist/` ni herramientas."""
	return tuple(
		p for p in sorted(RAIZ.rglob("index.html")) if not EXCLUIDAS.intersection(p.relative_to(RAIZ).parts)
	)


def ruta(pagina: Path) -> str:
	"""Ruta pública de la página: `/`, `/planes/`, `/blog/que-es-el-ats/`."""
	carpeta = pagina.parent.relative_to(RAIZ).as_posix()
	return "/" if carpeta == "." else f"/{carpeta}/"


@cache
def leer(pagina: Path) -> str:
	return pagina.read_text(encoding="utf-8")


def json_ld(pagina: Path) -> list[dict]:
	"""Los bloques JSON-LD de la página, ya interpretados (falla si alguno no es JSON válido)."""
	return [json.loads(bloque) for bloque in JSON_LD.findall(leer(pagina))]


@cache
def landing_js() -> str:
	return (RAIZ / "assets" / "js" / "landing.js").read_text(encoding="utf-8")


@cache
def bloque_planes() -> str:
	"""El texto crudo de `var PLANES=[...]` en `landing.js` (para comprobar qué campos declara y cuáles no)."""
	bloque = re.search(r"var PLANES=\[(.*?)\n\s*\];", landing_js(), re.S)
	if not bloque:
		raise AssertionError("No se encontró `var PLANES=[...]` en assets/js/landing.js")
	return bloque.group(1)


@cache
def planes() -> dict[str, dict[str, float]]:
	"""`PLANES` de `landing.js` (fuente única, ADR 0003): {id: {mensual, activacion, dto, …}}.

	[H-79] Ya no lee `capacitacion`. [H-84] Lee `horasCapacitacion`: las horas de la activación que son de capacitación.
	"""
	resultado = {}
	for m in re.finditer(r"\{id:'(\w+)'(.*?)\n", bloque_planes()):
		campos = dict(re.findall(r"\b(mensual|activacion|horasActivacion|horasCapacitacion|impl|dias|horas|dto):([\d.]+)", m.group(2)))
		resultado[m.group(1)] = {k: float(v) for k, v in campos.items()}
	return resultado


@cache
def paquetes() -> dict[str, tuple[int, float]]:
	"""`BOLSAS` de `landing.js`: {id: (horas, precio por hora)}."""
	bloque = re.search(r"var BOLSAS=\[(.*?)\];", landing_js(), re.S)
	if not bloque:
		raise AssertionError("No se encontró `var BOLSAS=[...]` en assets/js/landing.js (fuente única de las horas)")
	patron = r"\{id:'([\w-]+)'.*?horas:(\d+).*?hora:([\d.]+)"
	return {i: (int(h), float(p)) for i, h, p in re.findall(patron, bloque.group(1), re.S)}


@cache
def bolsas() -> dict[str, float]:
	"""`BOLSAS` de `landing.js` (fuente única, ADR 0003): {id: precio por hora}."""
	bloque = re.search(r"var BOLSAS=\[(.*?)\];", landing_js(), re.S)
	if not bloque:
		raise AssertionError("No se encontró `var BOLSAS=[...]` en assets/js/landing.js (fuente única de las bolsas de horas)")
	return {i: float(p) for i, p in re.findall(r"\{id:'([\w-]+)'.*?hora:([\d.]+)", bloque.group(1), re.S)}


def usd(n: float) -> str:
	"""Mismo formato que `usd()` de landing.js: $1.619,89."""
	entero, decimales = f"{round(n, 2):.2f}".split(".")
	return "$" + f"{int(entero):,}".replace(",", ".") + "," + decimales


def interior(html: str, identificador: str) -> tuple[int, int]:
	"""[H-156] (inicio, fin) del contenido del único elemento con ese `id`."""
	aperturas = list(re.finditer(rf'<([a-z][\w-]*)\b[^>]*\sid="{re.escape(identificador)}"[^>]*>', html))
	if len(aperturas) != 1:
		raise ValueError(f"Debe haber un solo #{identificador}; hay {len(aperturas)}")
	abre, nivel = aperturas[0], 1
	for m in re.compile(rf"<(/?){abre.group(1)}\b[^>]*>").finditer(html, abre.end()):
		nivel += -1 if m.group(1) else 1
		if nivel == 0:
			return abre.end(), m.start()
	raise ValueError(f"#{identificador} no se cierra")


# [H-156] Bloques que escribe `scripts/sincronizar_planes.py` desde PLANES (los vigila su `--comprobar`).
PLANES_ESCRITOS = {"/": ("plans",), "/planes/": ("plans", "plan-table")}


def sin_planes_escritos(pagina: Path, html: str) -> str:
	"""El HTML sin el bloque generado, para las reglas sobre lo que alguien escribe a mano."""
	for identificador in PLANES_ESCRITOS.get(ruta(pagina), ()):
		inicio, fin = interior(html, identificador)
		html = html[:inicio] + html[fin:]
	return html


def analizar_contacto(texto_landing_js: str) -> dict[str, str]:
	"""[H-106] El analizador ÚNICO de `var CONTACTO={...}`: lo usan las pruebas (`contacto()`) y
	`scripts/sincronizar_contacto.py` (criterio 7), así ambos leen el mismo número del texto de `landing.js` que se les dé.
	"""
	m = re.search(r"var CONTACTO=\{(.*?)\};", texto_landing_js)
	if not m:
		raise AssertionError("No se encontró `var CONTACTO={...}` en assets/js/landing.js")
	return dict(re.findall(r"(\w+):'([^']*)'", m.group(1)))


@cache
def contacto() -> dict[str, str]:
	"""`CONTACTO` de `landing.js`: whatsapp, whatsappVisible y correo."""
	return analizar_contacto(landing_js())
