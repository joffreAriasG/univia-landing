"""Las carpetas internas no cuentan como páginas del sitio (H-109, univia-landing#109 · RN-7 · ADR 0002 y 0003).

Escenario: publicacion.feature «las carpetas internas no cuentan como páginas del sitio» (repo privado
univia-landing-specs). Un worktree en `.claude/worktrees/<rama>/` o la salida local `_site/` no son el sitio: las
pruebas, `scripts/sincronizar_contacto.py` y `scripts/verificar_sitio.py` deben ignorarlos, con UNA sola lista:
`sitio.EXCLUIDAS` (opción (a) de la parada 1).

Todo corre sobre COPIAS temporales del repo (sin `.git`, `media/`, `dist/`, `_site/`, `.claude/`) donde SE SIEMBRAN
las carpetas internas con páginas de otro número y un enlace roto: nunca se siembra en el repo real. Los números
falsos se arman en tiempo de ejecución (no se escribe el número oficial; regla de `test_whatsapp.py`).
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.estaticas import sitio

REPO = sitio.RAIZ
NO_COPIAR = shutil.ignore_patterns(".git", "media", "dist", "_site", ".venv", "node_modules", "__pycache__", ".claude")
OBLIGATORIAS = {"dist", ".git", "tests", "node_modules", ".venv", ".claude", "_site", ".github", "scripts", "__pycache__"}
ENLACE_ROTO = '<a href="/no-existe-h109/">roto</a>'
RESUMEN = re.compile(r"(\d+) errores, (\d+) avisos")
ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}

# [H-NOS] Las 13 páginas de hoy (12 + /nosotros/) y lo que no se publica hoy: si cambian, que cambien a propósito (criterio 6).
PAGINAS_HOY = 13
FUERA_HOY = {".git", ".github", "scripts", "dist", "_site", "README.md", "CNAME", ".nojekyll", ".gitattributes",
	".gitignore", ".claude", "CLAUDE.md", "tests", ".venv"}
# Carpetas de FUERA aunque no existan en el repo (salidas y entornos locales); el resto se decide por lo que hay en disco.
CARPETAS_LOCALES = {"dist", "_site", ".venv"}
CACHES = {"node_modules", "__pycache__"}


def correr(raiz: Path, *args: str) -> subprocess.CompletedProcess:
	return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=raiz, env=ENV, capture_output=True, text=True, encoding="utf-8")


def paginas_de(raiz: Path) -> list[str]:
	"""Lo que devuelve `sitio.paginas()` en esa copia (su RAÍZ es la de la copia), como rutas públicas."""
	r = correr(raiz, "-c", "from tests.estaticas import sitio\nfor p in sitio.paginas(): print(sitio.ruta(p))")
	assert r.returncode == 0, r.stderr
	return r.stdout.split()


def resumen(r: subprocess.CompletedProcess) -> tuple[int, int, int]:
	"""(errores, avisos, código de salida) de `verificar_sitio.py`."""
	m = RESUMEN.search(r.stdout)
	assert m, f"verificar_sitio.py no imprimió su resumen: {r.stdout!r} {r.stderr!r}"
	return int(m.group(1)), int(m.group(2)), r.returncode


def foto(carpeta: Path) -> dict[str, tuple[str, int]]:
	"""Hash y mtime de cada archivo de la carpeta (para probar que no cambió ni un byte)."""
	return {
		p.relative_to(carpeta).as_posix(): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
		for p in sorted(carpeta.rglob("*"))
		if p.is_file()
	}


def sembrar(raiz: Path) -> None:
	"""Siembra `.claude/worktrees/x/` (copia de las páginas con OTRO número) y `_site/` (otro número y un enlace roto)."""
	numero = sitio.contacto()["whatsapp"]
	falso = next("593" + d * 9 for d in "7654" if "593" + d * 9 != numero)
	paginas = [p for p in sorted(raiz.rglob("index.html")) if not {"scripts", "tests"} & set(p.relative_to(raiz).parts)]
	assert len(paginas) == PAGINAS_HOY
	for destino, roto in ((raiz / ".claude" / "worktrees" / "x", False), (raiz / "_site", True)):
		for p in paginas:
			copia = destino / p.relative_to(raiz)
			copia.parent.mkdir(parents=True, exist_ok=True)
			texto = p.read_text(encoding="utf-8").replace(numero, falso)
			if roto:
				texto = texto.replace("</body>", ENLACE_ROTO + "</body>", 1)
			copia.write_text(texto, encoding="utf-8", newline="\n")


class CopiaSembrada(unittest.TestCase):
	"""Una plantilla del repo (sin carpetas internas) y, por prueba, copias limpias o sembradas."""

	@classmethod
	def setUpClass(cls):
		cls._plantilla = tempfile.TemporaryDirectory()
		cls.plantilla = Path(cls._plantilla.name) / "sitio"
		shutil.copytree(REPO, cls.plantilla, ignore=NO_COPIAR)
		# `media/` pesa ~33 MB: verificar_sitio.py solo comprueba que los archivos existan, bastan marcadores vacíos.
		for f in (REPO / "media").rglob("*"):
			if f.is_file():
				destino = cls.plantilla / f.relative_to(REPO)
				destino.parent.mkdir(parents=True, exist_ok=True)
				destino.touch()

	@classmethod
	def tearDownClass(cls):
		cls._plantilla.cleanup()

	def copia(self, sembrada: bool, donde: str = "sitio") -> Path:
		tmp = tempfile.TemporaryDirectory()
		self.addCleanup(tmp.cleanup)
		destino = Path(tmp.name) / donde / "sitio" if "/" in donde else Path(tmp.name) / donde
		destino.parent.mkdir(parents=True, exist_ok=True)
		shutil.copytree(self.plantilla, destino)
		if sembrada:
			sembrar(destino)
		return destino


class TestListaUnica(unittest.TestCase):
	# Criterio 1 · una sola lista de carpetas que no son del sitio
	def test_excluidas_incluye_las_carpetas_internas(self):
		self.assertEqual(sorted(OBLIGATORIAS - set(sitio.EXCLUIDAS)), [], "faltan en sitio.EXCLUIDAS")

	def test_los_cuatro_consumidores_usan_sitio_excluidas_y_ninguno_declara_otra_lista(self):
		fuentes = {
			"tests/estaticas/sitio.py": REPO / "tests" / "estaticas" / "sitio.py",
			"tests/estaticas/test_fuentes.py": REPO / "tests" / "estaticas" / "test_fuentes.py",
			"scripts/sincronizar_contacto.py": REPO / "scripts" / "sincronizar_contacto.py",
			"scripts/verificar_sitio.py": REPO / "scripts" / "verificar_sitio.py",
		}
		for nombre, ruta in fuentes.items():
			with self.subTest(archivo=nombre):
				codigo = ruta.read_text(encoding="utf-8")
				if nombre != "tests/estaticas/sitio.py":
					self.assertRegex(codigo, r"sitio\.EXCLUIDAS", f"{nombre} no usa sitio.EXCLUIDAS")
				# Ninguna lista propia de carpetas (conjunto con «.git» o «dist» escrito a mano), salvo la definición única.
				listas = re.findall(r"\{[^{}\n]*['\"](?:\.git|dist|\.venv|node_modules)['\"][^{}\n]*\}", codigo)
				if nombre == "tests/estaticas/sitio.py":
					self.assertEqual(len(listas), 1, f"{nombre} debe definir EXCLUIDAS una sola vez")
				else:
					self.assertEqual(listas, [], f"{nombre} declara su propia lista de carpetas")

	def test_el_script_de_contacto_solo_agrega_assets(self):
		codigo = (REPO / "scripts" / "sincronizar_contacto.py").read_text(encoding="utf-8")
		extra = re.search(r"^EXCLUIDAS\s*=\s*(.+)$", codigo, re.M)
		self.assertIsNotNone(extra)
		self.assertEqual(extra.group(1).replace(" ", ""), 'sitio.EXCLUIDAS|{"assets"}')


class TestPaginasSinCarpetasInternas(CopiaSembrada):
	# Criterio 2 · sitio.paginas() devuelve las mismas 13 con y sin carpetas sembradas
	def test_paginas_son_las_mismas_13_con_carpetas_sembradas(self):
		limpia = paginas_de(self.copia(False))
		sembrada = paginas_de(self.copia(True))
		self.assertEqual(len(limpia), PAGINAS_HOY)
		self.assertEqual(sembrada, limpia, "sitio.paginas() leyó páginas de .claude/ o _site/")

	def test_test_fuentes_no_lee_archivos_de_las_carpetas_internas(self):
		codigo = "from tests.estaticas import test_fuentes, sitio\nfor f in test_fuentes.archivos_del_sitio(): print(f.relative_to(sitio.RAIZ).as_posix())"
		raiz = self.copia(True)
		r = correr(raiz, "-c", codigo)
		self.assertEqual(r.returncode, 0, r.stderr)
		internos = [f for f in r.stdout.split() if f.split("/")[0] in {".claude", "_site"}]
		self.assertEqual(internos, [])


class TestScriptDeContacto(CopiaSembrada):
	# Criterio 3 · el script no cambia ni un byte de .claude/ ni de _site/, con y sin --comprobar
	def comprobar_sin_tocar(self, *opciones: str) -> subprocess.CompletedProcess:
		raiz = self.copia(True)
		antes = {c: foto(raiz / c) for c in (".claude", "_site")}
		r = correr(raiz, "scripts/sincronizar_contacto.py", *opciones)
		for carpeta, previa in antes.items():
			self.assertEqual(foto(raiz / carpeta), previa, f"el script cambió archivos de {carpeta}/")
		return r

	def test_sin_comprobar_sale_0_y_no_toca_las_carpetas_internas(self):
		r = self.comprobar_sin_tocar()
		self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
		self.assertIn("0 página(s) actualizada(s)", r.stdout)

	def test_con_comprobar_sale_0_sin_desfase_y_no_toca_las_carpetas_internas(self):
		r = self.comprobar_sin_tocar("--comprobar")
		self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
		self.assertIn("Sin desfase", r.stdout)
		self.assertNotIn(".claude", r.stdout)
		self.assertNotIn("_site", r.stdout)


class TestVerificarSitio(CopiaSembrada):
	# Criterio 4 · mismos errores y avisos que sin sembrar, y partes relativas a la raíz
	def test_mismos_conteos_con_carpetas_sembradas(self):
		limpio = resumen(correr(self.copia(False), "scripts/verificar_sitio.py"))
		self.assertEqual(limpio[0], 0, "la copia limpia debería verificar sin errores")
		sembrado = resumen(correr(self.copia(True), "scripts/verificar_sitio.py"))
		self.assertEqual(sembrado, limpio, "verificar_sitio.py revisó páginas de .claude/ o _site/")
		self.assertEqual(sembrado[2], 0)

	def revisa_la_raiz(self, raiz: Path):
		"""Con un enlace roto en la página de inicio de esa raíz, verificar_sitio.py debe contarlo (revisa las 13)."""
		limpio = resumen(correr(raiz, "scripts/verificar_sitio.py"))
		inicio = raiz / "index.html"
		inicio.write_text(inicio.read_text(encoding="utf-8").replace("</body>", ENLACE_ROTO + "</body>", 1), encoding="utf-8", newline="\n")
		con_roto = resumen(correr(raiz, "scripts/verificar_sitio.py"))
		self.assertEqual(con_roto[0], limpio[0] + 1, "no revisó la página de inicio de la raíz")
		self.assertEqual(con_roto[2], 1)

	def test_corrido_desde_un_worktree_dentro_de_claude_sigue_revisando_las_13_paginas(self):
		raiz = self.copia(False, ".claude/worktrees/x")
		self.assertIn(".claude", raiz.parts)
		self.revisa_la_raiz(raiz)

	def test_corrido_bajo_una_carpeta_llamada_dist_sigue_revisando(self):
		raiz = self.copia(False, "dist/x")
		self.assertIn("dist", raiz.parts)
		self.revisa_la_raiz(raiz)

	def test_las_partes_se_comparan_relativas_a_la_raiz(self):
		codigo = (REPO / "scripts" / "verificar_sitio.py").read_text(encoding="utf-8")
		self.assertNotRegex(codigo, r"set\(f\.parts\)", "compara partes absolutas")
		self.assertRegex(codigo, r"relative_to\(RAIZ\)\.parts")


class TestAlineacionConElBuild(unittest.TestCase):
	# Criterio 5 · sitio.EXCLUIDAS y FUERA de build_produccion.py no se separan
	@classmethod
	def setUpClass(cls):
		import importlib.util

		spec = importlib.util.spec_from_file_location("build_produccion_h109", REPO / "scripts" / "build_produccion.py")
		cls.build = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(cls.build)

	def es_carpeta(self, nombre: str) -> bool:
		existente = REPO / nombre
		return existente.is_dir() if existente.exists() else nombre in CARPETAS_LOCALES

	def test_toda_carpeta_de_fuera_esta_en_excluidas(self):
		carpetas = {n for n in self.build.FUERA if self.es_carpeta(n)}
		self.assertEqual(sorted(carpetas - set(sitio.EXCLUIDAS)), [], "carpetas de FUERA que sitio.EXCLUIDAS no excluye")

	def test_toda_excluida_que_existe_esta_en_fuera_o_es_cache(self):
		existentes = {n for n in sitio.EXCLUIDAS if (REPO / n).exists() or n in CARPETAS_LOCALES} - CACHES
		self.assertEqual(sorted(existentes - set(self.build.FUERA)), [], "excluidas que build_produccion.FUERA publicaría")


class TestNadaCambiaEnLoPublicado(CopiaSembrada):
	# Criterio 6 · el repo sin carpetas internas queda igual: 13 páginas, FUERA y salida del build idénticos
	def test_fuera_no_cambia(self):
		import importlib.util

		spec = importlib.util.spec_from_file_location("build_produccion_h109b", REPO / "scripts" / "build_produccion.py")
		build = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(build)
		self.assertEqual(set(build.FUERA), FUERA_HOY)

	def test_el_repo_real_tiene_13_paginas(self):
		self.assertEqual(len(sitio.paginas()), PAGINAS_HOY)
		self.assertEqual(sorted(paginas_de(self.plantilla)), sorted(sitio.ruta(p) for p in sitio.paginas()))

	def test_el_build_publica_lo_mismo_con_y_sin_carpetas_sembradas(self):
		salidas = []
		for sembrada in (False, True):
			raiz = self.copia(sembrada)
			salida = raiz.parent / "salida"
			r = correr(raiz, "scripts/build_produccion.py", "--landing", "--salida", str(salida))
			self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
			self.assertFalse((salida / ".claude").exists())
			self.assertFalse((salida / "_site").exists())
			salidas.append({k: v[0] for k, v in foto(salida).items()})
		self.assertEqual(salidas[0], salidas[1])


class TestGitignore(unittest.TestCase):
	# Criterio 8 · .gitignore ignora .claude/worktrees/ pero no el resto de .claude/ (agentes y hooks sí están en el repo)
	def lineas(self) -> list[str]:
		return [l.strip() for l in (REPO / ".gitignore").read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]

	def test_gitignore_ignora_los_worktrees(self):
		self.assertIn(".claude/worktrees/", self.lineas())

	def test_gitignore_no_ignora_el_resto_de_claude(self):
		for linea in self.lineas():
			self.assertNotIn(linea, {".claude", ".claude/", ".claude/*", "/.claude", "/.claude/"}, f"ignora todo .claude/: {linea}")

	def test_git_ignora_un_worktree_y_no_lo_demas_de_claude(self):
		with tempfile.TemporaryDirectory() as tmp:
			shutil.copy2(REPO / ".gitignore", Path(tmp) / ".gitignore")
			subprocess.run(["git", "init", "-q"], cwd=tmp, check=True, capture_output=True)
			ignorado = lambda ruta: subprocess.run(["git", "check-ignore", "-q", ruta], cwd=tmp).returncode == 0
			self.assertTrue(ignorado(".claude/worktrees/x/index.html"))
			self.assertFalse(ignorado(".claude/settings.json"))
			self.assertFalse(ignorado(".claude/agents/algo.md"))


if __name__ == "__main__":
	unittest.main()
