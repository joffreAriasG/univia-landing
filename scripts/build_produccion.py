"""Arma la versión publicable del sitio: producción en `dist/` (WEB-01, Cloudflare Pages) o la copia de prueba (H-39).

El repositorio publica dos sitios desde el mismo `main`, siempre sin las herramientas del repo (`FUERA`):
- GitHub Pages: el workflow `publicar-landing.yml` corre `--landing --salida _site` y publica esa carpeta en
  https://landing.univiatech.com: copia de prueba tal cual, leads a QA, con noindex (ADR 0002, H-39).
- Cloudflare Pages corre este script y sirve `dist/` en https://univiatech.com y www: leads a producción (erp).
  Mientras no se lance, Cloudflare Access lo protege y solo entran los correos autorizados.

Cambios respecto del repo:
- El ERP de QA pasa a ser el de producción (`lead.js` y `data-erp`, en las 13 páginas).
- El dominio de la copia de prueba (landing.univiatech.com) pasa a https://univiatech.com en canonical, og:url,
  og:image y datos estructurados (#15).
- Los IDs del Pixel de Meta y del Insight Tag de LinkedIn se escriben en `seguimiento.js` (H-PIX); además
  `seguimiento.js` solo mide en univiatech.com y www.
- Solo con la variable de entorno LANZAMIENTO=1 (Cloudflare Pages → Settings → Variables): se quita el `noindex` y se
  generan robots.txt y sitemap.xml. Sin ella el sitio sigue sin indexarse (además de Cloudflare Access).
- El `lastmod` de cada URL del sitemap es la fecha que declara la página (H-152), nunca la del build: en los artículos,
  `dateModified` del nodo `BlogPosting` del JSON-LD; en las demás, `<meta property="og:updated_time">`. Con
  LANZAMIENTO=1, una página sin fecha AAAA-MM-DD válida detiene el build. Ver `scripts/fechas_paginas.py`.

Cloudflare Pages: comando de build `python3 scripts/build_produccion.py`, carpeta de salida `dist`.
En local: `python scripts/build_produccion.py` y luego `python -m http.server 8000 -d dist`.
Opciones: `--salida <carpeta>` (por omisión `dist/`) y `--landing` (solo copia, sin cambiar ERP, dominio ni noindex).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIST = RAIZ / "dist"
ERP_PRUEBA = "https://qa.univiatech.com"
ERP_PRODUCCION = "https://erp.univiatech.com"
SITIO_PRUEBA = "https://landing.univiatech.com"
SITIO = "https://univiatech.com"
NOINDEX = '<meta name="robots" content="noindex,nofollow">'
# H-152: de dónde sale la fecha de cada página para el sitemap.
META_FECHA = re.compile(r'<meta property="og:updated_time" content="([^"]*)">')
JSON_LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
# Lo que no se publica: herramientas del repo y el dominio de GitHub Pages.
LEAD_JS = re.compile(r'<script[^>]*src="[^"]*lead\.js[^"]*"[^>]*>')
CANAL = "landing-univia"
# H-PIX (Joy, 2026-12-22): IDs de medición, solo en el build de producción (univiatech.com). El seguimiento.js del repo
# y la copia de prueba quedan vacíos. Son identificadores públicos (se ven en el HTML), no credenciales.
IDS_MEDICION = {"META_PIXEL": "2254797408582361", "LINKEDIN": "10331594"}
FUERA = {".git", ".github", "scripts", "dist", "_site", "README.md", "CNAME", ".nojekyll", ".gitattributes", ".gitignore",
         ".claude", "CLAUDE.md", "tests", ".venv"}


def copiar(salida: Path) -> None:
	"""Copia el sitio sin las herramientas del repo (`FUERA`, ni la carpeta de salida)."""
	if salida.exists():
		shutil.rmtree(salida)
	salida.mkdir(parents=True)
	for item in RAIZ.iterdir():
		if item.name in FUERA or item.resolve() == salida.resolve() or "__pycache__" == item.name:
			continue
		destino = salida / item.name
		if item.is_dir():
			shutil.copytree(item, destino, ignore=shutil.ignore_patterns("__pycache__"))
		else:
			shutil.copy2(item, destino)


def atributo(etiqueta: str, nombre: str) -> str:
	hallado = re.search(rf'(?<![A-Za-z-]){nombre}="([^"]*)"', etiqueta)
	return hallado.group(1) if hallado else ""


def fecha_de_pagina(texto: str, ruta: str) -> str | None:
	"""H-152: la fecha AAAA-MM-DD que declara la página de `ruta`, o None si falta, se repite o no es válida."""
	if ruta.startswith("/blog/") and ruta != "/blog/":
		try:
			bloques = [json.loads(b) for b in JSON_LD.findall(texto)]
		except ValueError:
			return None
		nodos = [n for b in bloques if isinstance(b, dict) for n in (b.get("@graph") if isinstance(b.get("@graph"), list) else [b])]
		halladas = [n.get("dateModified") for n in nodos if isinstance(n, dict) and n.get("@type") == "BlogPosting"]
	else:
		halladas = META_FECHA.findall(texto)
	valor = halladas[0] if len(halladas) == 1 else None
	if not isinstance(valor, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", valor):
		return None
	try:
		date.fromisoformat(valor)
	except ValueError:
		return None
	return valor


def problemas_de_lead_js(salida: Path, erp: str) -> list[str]:
	"""H-66 / H-82a: cada una de las páginas (con o sin agenda) debe cargar `lead.js` una sola vez, desde `erp`, con ese `data-erp` y su canal."""
	problemas = []
	for pagina in sorted(salida.rglob("*.html")):
		texto = pagina.read_text(encoding="utf-8")
		nombre = pagina.relative_to(salida).as_posix()
		etiquetas = LEAD_JS.findall(texto)
		if len(etiquetas) != 1:
			problemas.append(f"{nombre}: carga {len(etiquetas)} veces lead.js (debe ser 1)")
			continue
		if not atributo(etiquetas[0], "src").startswith(erp + "/"):
			problemas.append(f"{nombre}: lead.js no se carga desde {erp}")
		if atributo(etiquetas[0], "data-erp") != erp:
			problemas.append(f"{nombre}: data-erp no es {erp}")
		if atributo(etiquetas[0], "data-canal") != CANAL:
			problemas.append(f"{nombre}: data-canal no es {CANAL}")
	return problemas


def main(argv: list[str] | None = None) -> int:
	opciones = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	opciones.add_argument("--salida", type=Path, default=RAIZ / "dist", help="carpeta de salida (por omisión dist/)")
	opciones.add_argument("--landing", action="store_true", help="copia de prueba para GitHub Pages: sin cambios")
	args = opciones.parse_args(argv)
	salida = args.salida.resolve()
	copiar(salida)
	if args.landing:
		paginas = len(list(salida.rglob("index.html")))
		print(f"{salida.name}/: copia de prueba con {paginas} páginas, sin herramientas del repo")
		malas = problemas_de_lead_js(salida, ERP_PRUEBA)
		if malas:
			print("ERROR: lead.js incorrecto en la copia de prueba: " + "; ".join(malas))
			return 1
		return 0 if paginas else 1

	lanzamiento = os.environ.get("LANZAMIENTO", "").strip().lower() in ("1", "si", "sí", "true")
	cambiadas, restos, fechas = 0, [], {}
	for pagina in sorted(salida.rglob("*.html")):
		texto = pagina.read_text(encoding="utf-8")
		nuevo = texto.replace(ERP_PRUEBA, ERP_PRODUCCION).replace(SITIO_PRUEBA, SITIO)
		if lanzamiento:
			nuevo = nuevo.replace(NOINDEX, "")
		if ERP_PRUEBA in texto:
			cambiadas += 1
		if nuevo != texto:
			pagina.write_text(nuevo, encoding="utf-8", newline="\n")
		if pagina.name == "index.html":
			ruta = pagina.parent.relative_to(salida).as_posix()
			ruta = "/" if ruta == "." else f"/{ruta}/"
			fechas[ruta] = fecha_de_pagina(nuevo, ruta) if lanzamiento else None  # sin lanzar no se lee ni se exige
	for archivo in salida.rglob("*"):
		if archivo.is_file() and archivo.suffix in (".html", ".js", ".css", ".json", ".xml", ".txt"):
			contenido = archivo.read_text(encoding="utf-8", errors="ignore")
			if ERP_PRUEBA in contenido or SITIO_PRUEBA in contenido:
				restos.append(str(archivo.relative_to(salida)))
			if lanzamiento and NOINDEX in contenido:
				restos.append(f"{archivo.relative_to(salida)} (noindex)")

	if lanzamiento:
		sin_fecha = [f"{r.strip('/')}/index.html".lstrip("/") for r, fecha in sorted(fechas.items()) if not fecha]
		if sin_fecha:
			for nombre in sin_fecha:
				print(f"ERROR {nombre}: falta la fecha de modificación o no es AAAA-MM-DD (ver scripts/fechas_paginas.py)")
			return 1
		(salida / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITIO}/sitemap.xml\n", encoding="utf-8")
		urls = "".join(f"  <url><loc>{SITIO}{r}</loc><lastmod>{f}</lastmod></url>\n" for r, f in sorted(fechas.items()))
		(salida / "sitemap.xml").write_text(
			'<?xml version="1.0" encoding="UTF-8"?>\n'
			'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n",
			encoding="utf-8",
		)

	seguimiento = salida / "seguimiento.js"
	if seguimiento.exists():  # es opcional (verificar_sitio.py): sin él la página funciona igual, sin medir
		js = seguimiento.read_text(encoding="utf-8")
		for clave, valor in IDS_MEDICION.items():
			js, n = re.subn(rf"(\b{clave}:\s*)''", rf"\g<1>'{valor}'", js)
			if n != 1:
				print(f"ERROR: no se encontró {clave}: '' en seguimiento.js")
				return 1
		seguimiento.write_text(js, encoding="utf-8", newline="\n")

	paginas = len(list(salida.rglob("index.html")))
	print(f"{salida.name}/: {paginas} páginas, {cambiadas} apuntan ahora a {ERP_PRODUCCION}; dominio {SITIO}")
	print("LANZAMIENTO: sin noindex, con robots.txt y sitemap.xml" if lanzamiento else "Sin lanzar: noindex en todas")
	if restos:
		print(f"ERROR: quedan referencias de prueba: {', '.join(restos)}")
		return 1
	malas = problemas_de_lead_js(salida, ERP_PRODUCCION)
	if malas:
		print("ERROR: lead.js incorrecto en producción: " + "; ".join(malas))
		return 1
	if cambiadas == 0:
		print("ERROR: ninguna página cargaba lead.js de QA; revisar antes de publicar.")
		return 1
	return 0


if __name__ == "__main__":
	sys.exit(main())
