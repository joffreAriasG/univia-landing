"""Publicación segura: build de producción, copia de prueba y nada interno (H-39, univia-landing#39 · RN-6, RN-7).

Escenarios: publicacion.feature (repo privado univia-landing-specs). El criterio 1 (noindex en el repo) ya lo cubre
`test_base.py`. El build corre como en Cloudflare y en el workflow, en una carpeta temporal: nunca toca `dist/`.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.estaticas import sitio

SCRIPT = sitio.RAIZ / "scripts" / "build_produccion.py"
HERRAMIENTAS = [".claude", "CLAUDE.md", "README.md", "scripts", "tests", ".github", ".venv", "dist"]
NOINDEX = '<meta name="robots" content="noindex,nofollow">'


def construir(salida: Path, *args: str, lanzamiento: bool = False) -> subprocess.CompletedProcess:
	env = {**os.environ, "PYTHONUTF8": "1"}
	env.pop("LANZAMIENTO", None)
	if lanzamiento:
		env["LANZAMIENTO"] = "1"
	return subprocess.run(
		[sys.executable, str(SCRIPT), "--salida", str(salida), *args],
		cwd=sitio.RAIZ, env=env, capture_output=True, text=True, encoding="utf-8",
	)


class PruebaDeBuild(unittest.TestCase):
	args: tuple[str, ...] = ()
	lanzamiento = False

	@classmethod
	def setUpClass(cls):
		cls._tmp = tempfile.TemporaryDirectory()
		cls.salida = Path(cls._tmp.name) / "sitio"
		cls.proceso = construir(cls.salida, *cls.args, lanzamiento=cls.lanzamiento)

	@classmethod
	def tearDownClass(cls):
		cls._tmp.cleanup()

	def paginas(self) -> list[Path]:
		return sorted(self.salida.rglob("index.html")) if self.salida.exists() else []

	def construyo_12_paginas(self):
		self.assertEqual(self.proceso.returncode, 0, self.proceso.stdout + self.proceso.stderr)
		self.assertEqual(len(self.paginas()), 12, f"El build no dejó las 12 páginas en {self.salida}")

	def sin_herramientas(self):
		self.construyo_12_paginas()
		presentes = [h for h in HERRAMIENTAS if (self.salida / h).exists()]
		self.assertEqual(presentes, [], "Herramientas del repo en la salida publicada")


class TestProduccionSinLanzar(PruebaDeBuild):
	# H-39 criterio 2
	def test_erp_y_dominio_de_produccion_con_noindex(self):
		self.construyo_12_paginas()
		for p in self.paginas():
			texto = p.read_text(encoding="utf-8")
			with self.subTest(pagina=p.parent.name):
				self.assertIn(NOINDEX, texto)
				self.assertNotIn("qa.univiatech.com", texto)
				self.assertNotIn("landing.univiatech.com", texto)
		self.assertFalse((self.salida / "robots.txt").exists())
		self.assertFalse((self.salida / "sitemap.xml").exists())

	# H-39 criterio 4
	def test_sin_herramientas(self):
		self.sin_herramientas()


class TestProduccionLanzada(PruebaDeBuild):
	lanzamiento = True

	# H-39 criterio 3
	def test_sin_noindex_con_robots_y_sitemap(self):
		self.construyo_12_paginas()
		con_noindex = [p.parent.name for p in self.paginas() if NOINDEX in p.read_text(encoding="utf-8")]
		self.assertEqual(con_noindex, [])
		self.assertIn("Sitemap: https://univiatech.com/sitemap.xml", (self.salida / "robots.txt").read_text(encoding="utf-8"))
		self.assertEqual((self.salida / "sitemap.xml").read_text(encoding="utf-8").count("<loc>"), 12)


class TestCopiaDePrueba(PruebaDeBuild):
	args = ("--landing",)

	# H-39 criterio 6 · la copia de prueba conserva QA, su dominio y el noindex
	def test_conserva_qa_dominio_y_noindex(self):
		self.construyo_12_paginas()
		for p in self.paginas():
			texto = p.read_text(encoding="utf-8")
			with self.subTest(pagina=p.parent.name):
				self.assertIn(NOINDEX, texto)
				self.assertNotIn("erp.univiatech.com", texto)
		self.assertIn("qa.univiatech.com", (self.salida / "index.html").read_text(encoding="utf-8"))
		self.assertIn("landing.univiatech.com", (self.salida / "index.html").read_text(encoding="utf-8"))

	# H-39 criterio 6 · sin herramientas
	def test_sin_herramientas(self):
		self.sin_herramientas()


class TestNadaInternoEnElRepo(unittest.TestCase):
	# H-39 criterio 5 · RN-6 · ADR 0001
	def test_sin_secretos_ni_documentos_de_producto(self):
		archivos = subprocess.run(["git", "ls-files"], cwd=sitio.RAIZ, capture_output=True, text=True).stdout.split()
		prohibidos = [
			a for a in archivos
			if Path(a).name.startswith(".env") or Path(a).suffix in (".pem", ".key", ".p12", ".pfx")
			or Path(a).name in ("id_rsa", "id_ed25519", "site_config.json")
			or any(parte in ("adr", "historias") for parte in Path(a).parts) or Path(a).name.lower().startswith("prd")
		]
		self.assertTrue(archivos, "git ls-files no devolvió archivos")
		self.assertEqual(prohibidos, [])


if __name__ == "__main__":
	unittest.main()
