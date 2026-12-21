"""Mejoras visuales · entrega H-VIS-3 · marca fuera del sitio (RN-1, RN-4, RN-6, RN-8 · CU-4).

Historia: specs/spec/historias/H-VIS-mejoras-visuales.md (criterios 3.1 a 3.9). Piezas: specs/grafico/h-vis/README.md
(repo privado univia-landing-specs). Los textos (titulares y `alt`) no se comparan letra por letra.
A mano: 3.1 (se lee a 16 px, logo sin deformar), 3.6 (texto dentro de las imágenes), 3.8 (contraste y zona segura).
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

from tests.estaticas import marca, sitio

ICONOS = sitio.RAIZ / "assets" / "img" / "icono"
SITIO_PRUEBA = "https://landing.univiatech.com/"


def metas(pagina: Path) -> dict[str, str]:
	return {
		n.a.get("property") or n.a.get("name"): n.a.get("content", "")
		for n in marca.arbol(sitio.leer(pagina)).todos()
		if n.tag == "meta" and (n.a.get("property") or n.a.get("name"))
	}


def enlaces(pagina: Path) -> list[dict[str, str]]:
	return [n.a for n in marca.arbol(sitio.leer(pagina)).todos() if n.tag == "link"]


def destino(pagina: Path, href: str) -> Path:
	ruta = unquote(urlsplit(href).path)
	return (sitio.RAIZ / ruta.lstrip("/") if ruta.startswith("/") else pagina.parent / ruta).resolve()


def archivo_og(url: str) -> Path:
	return sitio.RAIZ / unquote(urlsplit(url).path).lstrip("/")


class ArchivosDeIcono(unittest.TestCase):
	# RN-6 · H-VIS-3 criterio 3.1
	def test_favicon_svg_pequeno_con_modo_oscuro(self):
		f = ICONOS / "favicon.svg"
		self.assertTrue(f.is_file(), "No existe assets/img/icono/favicon.svg")
		self.assertLessEqual(f.stat().st_size, 2048, "favicon.svg pesa más de 2 KB")
		self.assertIn("prefers-color-scheme", f.read_text(encoding="utf-8"))

	# RN-6 · H-VIS-3 criterio 3.1
	def test_png_con_su_medida(self):
		for nombre, lado in (("favicon-32.png", 32), ("apple-touch-icon.png", 180), ("icon-512.png", 512)):
			with self.subTest(nombre):
				f = ICONOS / nombre
				self.assertTrue(f.is_file(), f"No existe assets/img/icono/{nombre}")
				self.assertEqual(marca.medida_png(f), (lado, lado))

	# RN-6 · H-VIS-3 criterio 3.1 (iOS pinta de negro lo transparente)
	def test_apple_touch_sin_transparencia(self):
		f = ICONOS / "apple-touch-icon.png"
		self.assertTrue(f.is_file(), "No existe assets/img/icono/apple-touch-icon.png")
		self.assertTrue(marca.png_sin_transparencia(f), "apple-touch-icon.png tiene transparencia")


class IconosEnElHead(unittest.TestCase):
	# RN-6 · H-VIS-3 criterio 3.2
	def test_las_13_paginas_declaran_sus_iconos(self):
		self.assertEqual(len(sitio.paginas()), 13)
		for p in sitio.paginas():
			with self.subTest(sitio.ruta(p)):
				links = enlaces(p)
				iconos = [a for a in links if "icon" in a.get("rel", "").split()]
				svg = [a for a in iconos if a.get("type") == "image/svg+xml"]
				png = [a for a in iconos if a.get("type") == "image/png" and a.get("sizes") == "32x32"]
				apple = [a for a in links if a.get("rel") == "apple-touch-icon"]
				for nombre, hallados in (("icon SVG", svg), ("icon PNG 32", png), ("apple-touch-icon", apple)):
					self.assertEqual(len(hallados), 1, f"Falta (o se repite) el {nombre}")
					href = hallados[0]["href"]
					self.assertFalse(href.startswith(("/", "http")), f"Ruta no relativa: {href}")
					self.assertTrue(destino(p, href).is_file(), f"No existe {href}")
				self.assertEqual(marca.medida_png(destino(p, png[0]["href"])), (32, 32))
				self.assertEqual(marca.medida_png(destino(p, apple[0]["href"])), (180, 180))

	# RN-6 · H-VIS-3 criterios 3.1 y 3.2: el logo de los datos estructurados existe (hoy /favicon-512.png no existe)
	def test_logo_de_json_ld_existe(self):
		for p in sitio.paginas():
			for bloque in sitio.json_ld(p):
				pendientes = [bloque]
				while pendientes:
					v = pendientes.pop()
					if isinstance(v, list):
						pendientes += v
					elif isinstance(v, dict):
						pendientes += v.values()
						logo = v.get("logo")
						if logo:
							url = logo["url"] if isinstance(logo, dict) else logo
							with self.subTest(pagina=sitio.ruta(p), logo=url):
								self.assertTrue(archivo_og(url).is_file(), f"El logo no existe en el sitio: {url}")


class ImagenesParaCompartir(unittest.TestCase):
	# RN-8 · H-VIS-3 criterios 3.4, 3.5, 3.7 y 3.8 (CU-4)
	def test_cada_pagina_declara_og_image_1200x630(self):
		for p in sitio.paginas():
			with self.subTest(sitio.ruta(p)):
				m = metas(p)
				url = m.get("og:image", "")
				self.assertTrue(url, "La página no declara og:image")
				self.assertTrue(url.startswith(SITIO_PRUEBA), f"og:image debe ser una URL absoluta del sitio: {url}")
				self.assertNotIn("portada-lanzamiento", url, "Sigue la og:image genérica")
				f = archivo_og(url)
				self.assertTrue(f.is_file(), f"No existe {url}")
				self.assertEqual(f.suffix.lower(), ".jpg")
				self.assertEqual(marca.medida_jpg(f), (1200, 630))
				self.assertLess(f.stat().st_size, 150_000, f"{f.name} pesa demasiado")
				self.assertEqual((m.get("og:image:width"), m.get("og:image:height")), ("1200", "630"))

	# RN-8 · H-VIS-3 criterios 3.4, 3.5 y 3.6: `alt` en cada página, sin precios
	def test_og_image_tiene_alt_sin_precios(self):
		for p in sitio.paginas():
			with self.subTest(sitio.ruta(p)):
				alt = metas(p).get("og:image:alt", "").strip()
				self.assertTrue(alt, "Falta og:image:alt")
				self.assertNotIn("$", alt)

	# RN-8 · H-VIS-3 criterios 3.5 y 3.7: una imagen propia por página y por artículo
	def test_ninguna_imagen_se_repite(self):
		urls = {sitio.ruta(p): metas(p).get("og:image", "") for p in sitio.paginas()}
		self.assertNotIn("", urls.values(), f"Páginas sin og:image: {[r for r, u in urls.items() if not u]}")
		self.assertEqual(len(set(urls.values())), len(urls), "Varias páginas comparten la misma og:image")


class BuildDeProduccion(unittest.TestCase):
	# RN-6 · H-VIS-3 criterios 3.3 y 3.9 · publicacion.feature «las herramientas no llegan a producción»
	def test_iconos_e_imagenes_llegan_a_dist(self):
		with tempfile.TemporaryDirectory() as tmp:
			salida = Path(tmp) / "dist"
			env = {k: v for k, v in os.environ.items() if k != "LANZAMIENTO"}
			r = subprocess.run(
				[sys.executable, "scripts/build_produccion.py", "--salida", str(salida)],
				cwd=sitio.RAIZ, env=env, capture_output=True, text=True,
			)
			self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
			for nombre in ("favicon.svg", "favicon-32.png", "apple-touch-icon.png", "icon-512.png"):
				self.assertTrue((salida / "assets" / "img" / "icono" / nombre).is_file(), f"dist/ no tiene {nombre}")
			self.assertEqual(len(list((salida / "assets" / "img" / "og").glob("*.jpg"))), 13, "dist/ no tiene las 13 og")
			for interna in ("tests", "scripts", ".claude"):
				self.assertFalse((salida / interna).exists())


if __name__ == "__main__":
	unittest.main()
