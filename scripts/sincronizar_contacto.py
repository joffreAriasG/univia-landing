"""Sincroniza el número de WhatsApp y el correo de las páginas con `CONTACTO` de assets/js/landing.js
(H-106, H-108, H-122 · RN-1 · ADR 0003).

Para cambiar el número de WhatsApp del sitio, en 3 pasos (nada se edita a mano en el HTML):
1. Cambia `CONTACTO` (`whatsapp` y `whatsappVisible`) al inicio de `assets/js/landing.js`.
2. Sube el `?v=` de `landing.js` en las páginas que lo cargan (inicio, planes, plataforma y nosotros).
3. Corre `python scripts/sincronizar_contacto.py`: reescribe las 47 copias del número en 13 páginas (inicio, planes,
   plataforma, nosotros, blog y política de datos): 27 enlaces `wa.me`, 18 teléfonos a la vista (tarjeta de contacto, pies y
   política de datos) y 2 `telephone` del JSON-LD. No reescribe el saludo de los enlaces. Si lo olvidas, las pruebas
   de H-100 (`test_whatsapp.py`) y la CI quedan en rojo nombrando cada página.
(Si el número cambia, cambia también `NUMERO_OFICIAL` en `tests/estaticas/sitio.py`.)

Para cambiar el correo (H-122) es igual: cambia `CONTACTO.correo` en `landing.js`, sube el `?v=` y corre el script. Reescribe
las 29 copias del correo en las 13 páginas: el texto y el `mailto:` de los pies y de la política de datos, el `email` del
JSON-LD, el texto del `FAQPage` y la tarjeta Correo de inicio, planes, plataforma y nosotros (`#mail-val`, y el `mailto:` con el
asunto de `landing.js` en `#mail-link`). Toda dirección que cumpla la regla `CORREO` (la misma de
`tests/estaticas/test_correo.py`) pasa a ser `CONTACTO.correo`.
Los nombres de archivo con «@» (`logo@2x.png`, `hero@3x.webp`, `x@1.woff2`) no son correos: la regla no los toma y el script
no los toca. Las direcciones de `EXCEPCIONES` (la lista por página de `test_correo.py`, hoy vacía) se dejan intactas, al
reescribir y en `--comprobar`; solo `#mail-val` y `#mail-link` son siempre `CONTACTO.correo`.

Opciones: `--raiz <carpeta>` (por omisión, la raíz de este repo) y `--comprobar` (no escribe; sale con 1 y lista
página y número o correo si hay desfase, con 0 si no). Sale con 2, sin escribir, si no puede leer `CONTACTO`, si
`whatsappVisible` no es el mismo número que `whatsapp` o si `correo` falta o no tiene forma de correo.

Solo toca lo que ven las reglas de H-100 (`NUMERO_WA`, `TELEFONO` y `telephone` del JSON-LD) y de H-122 (`CORREO`) en las páginas
(`index.html`), nunca `assets/` ni las carpetas de `sitio.EXCLUIDAS` (`.claude/`, `_site/`, `dist/`…). Lee `CONTACTO` con `sitio.analizar_contacto()`, el
mismo analizador de las pruebas. No se publica: `scripts` está en `FUERA` de `build_produccion.py`.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import quote

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from tests.estaticas import sitio  # noqa: E402  (analizador único de CONTACTO, criterio 7)
from tests.estaticas.test_correo import ASUNTO, CORREO, EXCEPCIONES  # noqa: E402  (la regla de H-122: la misma que vigila las pruebas)
from tests.estaticas.test_whatsapp import NUMERO_WA, TELEFONO  # noqa: E402  (las reglas de H-100)

EXCLUIDAS = sitio.EXCLUIDAS | {"assets"}
TELEPHONE = re.compile(r'("telephone"\s*:\s*")([^"]*)(")')
SEGURAS = "-_.!~*'()"  # lo que encodeURIComponent no codifica
MAIL_VAL = re.compile(r'(<(\w+)\b[^>]*\bid="mail-val"[^>]*>)(.*?)(</\2>)', re.S)
MAIL_LINK = re.compile(r'(<\w+\b[^>]*\bid="mail-link"[^>]*\bhref=")([^"]*)(")')


def paginas(raiz: Path) -> list[Path]:
	return [p for p in sorted(raiz.rglob("index.html")) if not EXCLUIDAS.intersection(p.relative_to(raiz).parts)]


def ruta(pagina: Path, raiz: Path) -> str:
	carpeta = pagina.parent.relative_to(raiz).as_posix()
	return "/" if carpeta == "." else f"/{carpeta}/"


def sincronizar_correo(html: str, correo: str, asunto: str, permitidas: frozenset[str] | set[str] = frozenset()) -> tuple[str, list[str]]:
	"""[H-122] Devuelve el HTML con el correo de CONTACTO y los correos distintos que encontró.

	[H-124] Las direcciones de `permitidas` (EXCEPCIONES de esa página) se dejan intactas."""
	hallados: list[str] = []
	mailto = f"mailto:{correo}?subject={quote(asunto, safe=SEGURAS)}"

	def direccion(m: re.Match) -> str:
		if m.group(0) in permitidas:
			return m.group(0)
		if m.group(0) != correo:
			hallados.append(m.group(0))
		return correo

	def val(m: re.Match) -> str:
		if m.group(3) != correo:
			hallados.append(m.group(3) or "(vacío)")
		return m.group(1) + correo + m.group(4)

	def enlace(m: re.Match) -> str:
		if m.group(2) != mailto:
			hallados.append(m.group(2))
		return m.group(1) + mailto + m.group(3)

	# #mail-val y #mail-link primero (su texto y su href); después cualquier otra dirección.
	html = MAIL_VAL.sub(val, html)
	html = MAIL_LINK.sub(enlace, html)
	return CORREO.sub(direccion, html), hallados


def sincronizar_texto(html: str, numero: str, visible: str) -> tuple[str, list[str]]:
	"""Devuelve el HTML con el número de CONTACTO y los números distintos que encontró."""
	hallados: list[str] = []

	def wa(m: re.Match) -> str:
		if m.group(1) == numero:
			return m.group(0)
		hallados.append(m.group(1))
		inicio, fin = m.span(1)
		return m.group(0)[: inicio - m.start()] + numero + m.group(0)[fin - m.start():]

	def telefono(m: re.Match) -> str:
		if m.group(0) == visible:
			return m.group(0)
		hallados.append(m.group(0))
		return visible

	def telephone(m: re.Match) -> str:
		if m.group(2) == "+" + numero:
			return m.group(0)
		hallados.append(m.group(2))
		return m.group(1) + "+" + numero + m.group(3)

	html = NUMERO_WA.sub(wa, html)
	# Fuera del JSON-LD: teléfonos a la vista. Dentro: solo el valor de `telephone`.
	salida, previo = [], 0
	for bloque in sitio.JSON_LD.finditer(html):
		inicio, fin = bloque.span(1)
		salida += [
			TELEFONO.sub(telefono, html[previo:bloque.start()]),
			html[bloque.start():inicio],
			TELEPHONE.sub(telephone, bloque.group(1)),
			html[fin:bloque.end()],
		]
		previo = bloque.end()
	salida.append(TELEFONO.sub(telefono, html[previo:]))
	return "".join(salida), hallados


def main(argv: list[str] | None = None) -> int:
	opciones = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	opciones.add_argument("--raiz", type=Path, default=REPO, help="raíz del sitio (por omisión, este repo)")
	opciones.add_argument("--comprobar", action="store_true", help="no escribe: sale con 1 si hay desfase")
	args = opciones.parse_args(argv)
	raiz = args.raiz.resolve()
	if not raiz.is_dir():
		print(f"La carpeta no existe: {raiz}", file=sys.stderr)
		return 2

	try:
		contacto = sitio.analizar_contacto((raiz / "assets" / "js" / "landing.js").read_text(encoding="utf-8"))
		numero, visible = contacto["whatsapp"], contacto["whatsappVisible"]
		correo = contacto["correo"]
		asunto = ASUNTO.search((raiz / "assets" / "js" / "landing.js").read_text(encoding="utf-8"))
	except (OSError, AssertionError, KeyError) as error:
		print(f"No se pudo leer CONTACTO de assets/js/landing.js: {error}", file=sys.stderr)
		return 2
	if not numero.isdigit() or re.sub(r"\D", "", visible) != numero:
		print(f"CONTACTO.whatsappVisible ({visible!r}) no es el mismo número que whatsapp ({numero!r})", file=sys.stderr)
		return 2
	if not CORREO.fullmatch(correo):
		print(f"CONTACTO.correo ({correo!r}) no tiene forma de correo (falta la @ o el dominio)", file=sys.stderr)
		return 2
	if not asunto:
		print("No se encontró el asunto del mailto de #mail-link (correo) en assets/js/landing.js", file=sys.stderr)
		return 2
	asunto = asunto.group(1)

	# Primero se leen y validan TODAS las páginas; si una falla, no se escribe ninguna.
	textos = {}
	for pagina in paginas(raiz):
		try:
			textos[pagina] = pagina.read_bytes().decode("utf-8")
		except UnicodeDecodeError as error:
			print(f"{ruta(pagina, raiz)}: la página no es UTF-8 ({error}); no se escribió nada", file=sys.stderr)
			return 2
	desfases, cambios = [], {}
	for pagina, original in textos.items():
		nuevo, hallados = sincronizar_texto(original, numero, visible)
		nuevo, correos = sincronizar_correo(nuevo, correo, asunto, EXCEPCIONES.get(ruta(pagina, raiz), set()))
		hallados += correos
		if nuevo != original:
			desfases.append(f"{ruta(pagina, raiz)}: {', '.join(dict.fromkeys(hallados))}")
			cambios[pagina] = nuevo
	if not args.comprobar:
		for pagina, nuevo in cambios.items():
			pagina.write_bytes(nuevo.encode("utf-8"))

	if args.comprobar:
		if desfases:
			print(f"Números o correos distintos de CONTACTO ({numero} / {visible} / {correo}):")
			print("\n".join(desfases))
			return 1
		print("Sin desfase: todas las páginas usan el número y el correo de CONTACTO.")
		return 0
	for linea in desfases:
		print(f"actualizada {linea} -> {numero} / {correo}")
	print(f"{len(desfases)} página(s) actualizada(s).")
	return 0


if __name__ == "__main__":
	sys.exit(main())
