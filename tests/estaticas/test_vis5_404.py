"""Mejoras visuales · entrega H-VIS-5 · 404 y pósters (RN-4, RN-5, RN-6 · CU-1, CU-2).

Historia: specs/spec/historias/H-VIS-mejoras-visuales.md (criterios 5.1 a 5.4). Joy decidió (2026-12-21) que la 404 se
hace y que se cambia el póster de lanzamiento, que muestra menús de verticales no decididas.
A mano: 5.1 (el hosting responde 404 con `404.html`), 5.3 (qué se ve en el cuadro nuevo; Joffre y disenador).
"""

import hashlib
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.estaticas import marca, sitio

PAGINA = sitio.RAIZ / "404.html"
POSTER = sitio.RAIZ / "media" / "portada-lanzamiento.jpg"
# sha256 del póster de hoy (muestra «Manufactura» y «Educación» en la barra del ERP)
POSTER_ANTERIOR = "0efb398f2d5746e36e2842f51b07cf7ecd2a306beda341b0995444b25a2741c4"


class PaginaNoEncontrada(unittest.TestCase):
	def leer(self) -> str:
		self.assertTrue(PAGINA.is_file(), "No existe 404.html en la raíz")
		return PAGINA.read_text(encoding="utf-8")

	def nodos(self) -> list:
		return list(marca.arbol(self.leer()).todos())

	# RN-5 · H-VIS-5 criterio 5.1 (CU-1): salida al inicio y a la agenda
	def test_ofrece_inicio_y_agenda(self):
		enlaces = [n for n in self.nodos() if n.tag == "a"]
		self.assertIn("/", [a.a.get("href") for a in enlaces], "No hay enlace al inicio")
		demo = [a for a in enlaces if "Agenda tu demo" in a.texto()]
		self.assertTrue(demo, "No hay «Agenda tu demo»")
		for a in demo:
			camino, _, ancla = a.a.get("href", "").partition("#")
			destino = sitio.RAIZ / camino.lstrip("/") / "index.html"
			self.assertIn(ancla, ("agenda", "contacto"), a.a.get("href"))
			self.assertIn(f'id="{ancla}"', destino.read_text(encoding="utf-8"))

	# RN-5 · H-VIS-5 criterio 5.1 (CU-2): WhatsApp oficial con etiqueta de origen
	def test_ofrece_whatsapp_con_origen(self):
		numero = sitio.contacto()["whatsapp"]
		wa = [n for n in self.nodos() if n.tag == "a" and f"wa.me/{numero}" in n.a.get("href", "")]
		self.assertTrue(wa, "No hay enlace de WhatsApp al número oficial")
		scripts = [n.a.get("src", "") for n in self.nodos() if n.tag == "script"]
		self.assertTrue(any("assets/js/origen.js" in s for s in scripts), "No carga origen.js")

	# RN-6 · H-VIS-5 criterio 5.1: se sirve en cualquier profundidad (/blog/no-existe/), así que las rutas son absolutas
	def test_rutas_locales_desde_la_raiz_y_existentes(self):
		refs = [v for n in self.nodos() for k, v in n.a.items() if k in ("href", "src")]
		locales = [r for r in refs if not re.match(r"(https?:|mailto:|tel:|data:|#)", r)]
		self.assertTrue(locales)
		for r in locales:
			with self.subTest(r):
				self.assertTrue(r.startswith("/"), "Ruta relativa: se rompe en rutas anidadas")
				camino = sitio.RAIZ / re.split(r"[?#]", r)[0].lstrip("/")
				self.assertTrue(camino.is_file() or (camino / "index.html").is_file(), "No existe")

	# RN-4 · H-VIS-5 criterio 5.2: noindex, favicon y medición solo con consentimiento
	def test_noindex_y_favicon(self):
		nodos = self.nodos()
		robots = [n.a.get("content", "") for n in nodos if n.tag == "meta" and n.a.get("name") == "robots"]
		self.assertTrue(robots and "noindex" in robots[0], "Sin noindex")
		self.assertTrue(any(n.tag == "link" and "icon" in n.a.get("rel", "").split() for n in nodos), "Sin favicon")
		self.assertNotRegex(self.leer(), r"googletagmanager|connect\.facebook|snap\.licdn|fbq\(|gtag\(")

	# RN-6 · H-VIS-5 criterio 5.2: no nombra nada interno
	def test_no_expone_nada_interno(self):
		texto = self.leer()
		self.assertNotRegex(texto, r"(scripts|tests|specs|dist|_site)/|\.claude|\.github|CLAUDE\.md|univia-landing-specs|README\.md")

	# RN-6 · H-VIS-5 criterio 5.2 · publicacion.feature «las herramientas no llegan a producción»
	def test_llega_a_produccion_y_sigue_con_noindex_al_lanzar(self):
		self.leer()
		with tempfile.TemporaryDirectory() as tmp:
			salida = Path(tmp) / "dist"
			r = subprocess.run(
				[sys.executable, "scripts/build_produccion.py", "--salida", str(salida)],
				cwd=sitio.RAIZ, env={**os.environ, "LANZAMIENTO": "1"}, capture_output=True, text=True,
			)
			self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
			copia = salida / "404.html"
			self.assertTrue(copia.is_file(), "dist/ no tiene 404.html")
			self.assertRegex(copia.read_text(encoding="utf-8"), r'<meta name="robots"[^>]*noindex')
			self.assertNotIn("404", (salida / "sitemap.xml").read_text(encoding="utf-8"))
			for interna in ("tests", "scripts", ".claude", "CLAUDE.md"):
				self.assertFalse((salida / interna).exists())


class PosterDeLanzamiento(unittest.TestCase):
	# RN-2 · H-VIS-5 criterios 5.3 y 5.4 (P10): otro cuadro del video, mismo nombre
	def test_el_poster_es_otro_cuadro(self):
		self.assertNotEqual(hashlib.sha256(POSTER.read_bytes()).hexdigest(), POSTER_ANTERIOR,
			"El póster sigue siendo el que muestra menús de verticales no decididas")

	# RN-2 · H-VIS-5 criterio 5.3: el cuadro nuevo no cambia la medida ni engorda la página
	def test_medida_y_peso_del_poster(self):
		self.assertEqual(marca.medida_jpg(POSTER), (1280, 720))
		self.assertLess(POSTER.stat().st_size, 150_000)


if __name__ == "__main__":
	unittest.main()
