"""Exporta las portadas de los artículos del blog a WebP de 1680 × 720 desde sus SVG (H-167).

Los SVG y la letra no van en este repositorio: se pasan por argumento. Usa el Chromium de Playwright (venv del sitio):

	.venv/bin/python scripts/exportar_portadas.py <carpeta de los SVG> <SpaceGrotesk-Bold.ttf> assets/img/articulos

Cada `<slug>.svg` sale como `<slug>.webp`. El SVG se pone en línea para que la sigla use la letra indicada; si la letra
no carga, el guion falla en vez de exportar con otra.
"""

from __future__ import annotations

import argparse
import base64
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ANCHO, ALTO, CALIDAD = 1680, 720, 0.9
FAMILIA = "Space Grotesk"

A_WEBP = """async ([png, calidad]) => {
	const img = new Image();
	img.src = 'data:image/png;base64,' + png;
	await img.decode();
	const lienzo = document.createElement('canvas');
	lienzo.width = img.naturalWidth;
	lienzo.height = img.naturalHeight;
	lienzo.getContext('2d').drawImage(img, 0, 0);
	return lienzo.toDataURL('image/webp', calidad);
}"""


def main(argv: list[str] | None = None) -> int:
	opciones = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	opciones.add_argument("svg", type=Path, help="carpeta con los <slug>.svg")
	opciones.add_argument("letra", type=Path, help="archivo TTF de Space Grotesk 700")
	opciones.add_argument("destino", type=Path, help="carpeta de salida de los WebP")
	args = opciones.parse_args(argv)
	piezas = sorted(args.svg.glob("*.svg"))
	if not piezas:
		print(f"ERROR: no hay SVG en {args.svg}")
		return 1
	letra = base64.b64encode(args.letra.read_bytes()).decode()
	estilo = (f"@font-face{{font-family:'{FAMILIA}';font-weight:700;src:url(data:font/ttf;base64,{letra})}}"
		"html,body{margin:0}svg{display:block}")
	args.destino.mkdir(parents=True, exist_ok=True)
	with sync_playwright() as p:
		navegador = p.chromium.launch()
		pagina = navegador.new_page(viewport={"width": ANCHO, "height": ALTO}, device_scale_factor=1)
		for pieza in piezas:
			pagina.set_content(f"<!doctype html><style>{estilo}</style>{pieza.read_text(encoding='utf-8')}")
			cargadas = pagina.evaluate("""async familia => { await document.fonts.load(`700 288px "${familia}"`);
				await document.fonts.ready;
				return [...document.fonts].filter(f => f.status === 'loaded').length; }""", FAMILIA)
			if cargadas != 1:
				print(f"ERROR: no cargó la letra {FAMILIA}")
				return 1
			png = base64.b64encode(pagina.screenshot(type="png")).decode()
			url = pagina.evaluate(A_WEBP, [png, CALIDAD])
			if not url.startswith("data:image/webp;base64,"):
				print("ERROR: el navegador no genera WebP")
				return 1
			salida = args.destino / f"{pieza.stem}.webp"
			salida.write_bytes(base64.b64decode(url.split(",", 1)[1]))
			print(f"{salida.name}: {salida.stat().st_size} bytes")
		navegador.close()
	return 0


if __name__ == "__main__":
	sys.exit(main())
