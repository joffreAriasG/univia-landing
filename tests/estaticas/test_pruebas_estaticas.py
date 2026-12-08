"""Runner de las pruebas estáticas en paralelo (univia-landing#126, H-126).

Sin correr la suite entera: compara la lista de ids del runner con la de `unittest discover`, revisa el reparto con
`--listar` y corre una copia del runner en un árbol temporal con módulos de mentira (como `TestSaltadasEnLaCI` de
`test_pruebas_navegador.py`). El criterio 1 (mediana de 3 corridas <= 130 s) y el 4 (3 corridas seguidas con 6
procesos) se miden a mano: no son pruebas unitarias (los verifica el `qa`, con los tiempos pegados en el PR).

Contrato del runner que fijan estas pruebas (igual que `scripts/pruebas_navegador.py`):
  python scripts/pruebas_estaticas.py [--procesos N] [--listar]
  --listar imprime una línea `Grupo N (~S s): unidad, unidad, ...` por grupo (unidad = `módulo`, `módulo.Clase` o
  `módulo.Clase.prueba`) y, además, una línea por cada id completo de prueba (`tests.estaticas.módulo.Clase.prueba`),
  sin correr nada y con código 0.
  Al correr: una línea por módulo con OK/FAILED/ERROR y segundos, y una línea `Total ... s`. Código 1 si algo falla,
  da error o se salta (nombrando la prueba y el módulo).
"""

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.estaticas import sitio

RAIZ = sitio.RAIZ
RUNNER = RAIZ / "scripts" / "pruebas_estaticas.py"
FLUJO = RAIZ / ".github" / "workflows" / "verificar.yml"
PREFIJO = "tests.estaticas."


def ids_de_discover() -> list[str]:
	"""Los ids que corre `python -m unittest discover -s tests/estaticas -t .` (la fuente de verdad)."""
	suite = unittest.defaultTestLoader.discover(str(RAIZ / "tests" / "estaticas"), top_level_dir=str(RAIZ))
	ids = []

	def recorrer(s):
		for t in s:
			recorrer(t) if isinstance(t, unittest.TestSuite) else ids.append(t.id())

	recorrer(suite)
	return ids


def existe_el_runner(caso: unittest.TestCase):
	caso.assertTrue(RUNNER.exists(), "falta scripts/pruebas_estaticas.py (el runner en paralelo de H-126)")


def listar(caso: unittest.TestCase, *args: str) -> tuple[list[str], list[str], str]:
	"""Corre el runner real con `--listar` y devuelve (líneas de grupo, ids completos, salida)."""
	existe_el_runner(caso)
	proc = subprocess.run(
		[sys.executable, str(RUNNER), "--listar", *args], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8",
		errors="replace", env=dict(os.environ, PYTHONUTF8="1"), timeout=120,
	)
	salida = proc.stdout + proc.stderr
	caso.assertEqual(proc.returncode, 0, salida)
	lineas = [l.strip() for l in proc.stdout.splitlines()]
	return [l for l in lineas if l.startswith("Grupo ")], [l for l in lineas if l.startswith(PREFIJO)], salida


class TestElRunnerExisteYNoSePublica(unittest.TestCase):
	# Criterio 1 (parte comprobable) · el runner vive en scripts/ y el build no lo publica (ADR 0002)
	def test_el_runner_existe(self):
		existe_el_runner(self)

	def test_el_build_no_publica_scripts(self):
		spec = importlib.util.spec_from_file_location("build_produccion_h126", RAIZ / "scripts" / "build_produccion.py")
		build = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(build)
		existe_el_runner(self)
		self.assertIn("scripts", build.FUERA, "scripts/pruebas_estaticas.py se publicaría con el sitio")
		self.assertIn("scripts", sitio.EXCLUIDAS)


class TestMismosIdsQueDiscover(unittest.TestCase):
	# Criterio 2 · exactamente los mismos ids que `discover -s tests/estaticas -t .`, ni una menos
	def test_listar_devuelve_los_mismos_ids_que_discover(self):
		esperados = ids_de_discover()
		self.assertGreaterEqual(len(esperados), 292)
		_, ids, salida = listar(self, "--procesos", "4")
		self.assertEqual(len(ids), len(set(ids)), "el runner lista ids repetidos")
		self.assertEqual(sorted(set(esperados) - set(ids)), [], "pruebas que discover corre y el runner no")
		self.assertEqual(sorted(set(ids) - set(esperados)), [], "pruebas que el runner corre y discover no")

	def test_con_otro_numero_de_procesos_siguen_los_mismos_ids(self):
		esperados = sorted(ids_de_discover())
		for n in ("1", "6"):
			with self.subTest(procesos=n):
				_, ids, _ = listar(self, "--procesos", n)
				self.assertEqual(sorted(ids), esperados)

	def test_cada_grupo_lista_unidades_y_ninguna_prueba_queda_sin_grupo(self):
		grupos, ids, salida = listar(self, "--procesos", "4")
		self.assertEqual(len(grupos), 4, salida)
		for g in grupos:
			self.assertRegex(g, r"^Grupo \d+ \(~\d+ s\): \S", g)
		# Cada id cae en alguna unidad listada (módulo, módulo.Clase o módulo.Clase.prueba)
		unidades = {u.strip() for g in grupos for u in g.split("): ", 1)[1].split(",")}
		for i in ids:
			corto = i[len(PREFIJO):]
			partes = corto.split(".")
			candidatas = {".".join(partes[:k]) for k in range(1, len(partes) + 1)}
			self.assertTrue(candidatas & unidades, f"{corto} no está en ningún grupo")


class TestBajarImagenVaSola(unittest.TestCase):
	# Criterio 4 (parte estática) · las pruebas que miden segundos van solas en su grupo, con 6 procesos y con otros
	def test_test_bajar_imagen_queda_en_un_grupo_propio(self):
		for n in ("6", "4"):
			with self.subTest(procesos=n):
				grupos, _, salida = listar(self, "--procesos", n)
				con_bajar = [g for g in grupos if "test_bajar_imagen" in g]
				self.assertEqual(len(con_bajar), 1, salida)
				unidades = [u.strip() for u in con_bajar[0].split("): ", 1)[1].split(",")]
				ajenas = [u for u in unidades if not u.startswith("test_bajar_imagen")]
				self.assertEqual(ajenas, [], "test_bajar_imagen comparte grupo con otras pruebas")


# Módulos de mentira (el runner no los conoce en `TIEMPOS`: deben correr igual, criterio 2)
OK = """import unittest


class Bien(unittest.TestCase):
	def test_pasa(self):
		pass
"""
FALLA = """import unittest


class Mal(unittest.TestCase):
	def test_falla(self):
		self.assertEqual(1, 2)
"""
ERROR = """import unittest


class Roto(unittest.TestCase):
	def test_error(self):
		raise RuntimeError("boom")
"""
SALTA_UNA = """import unittest


class Salta(unittest.TestCase):
	def test_pasa(self):
		pass

	def test_se_salta(self):
		raise unittest.SkipTest("falta algo")
"""
SALTA_LA_CLASE = """import unittest


class SaltaClase(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		raise unittest.SkipTest("falta algo")

	def test_algo(self):
		pass
"""
NO_IMPORTA = "import modulo_que_no_existe_h126\n"


class TestCodigoDeSalida(unittest.TestCase):
	"""Criterio 3 · falla, error o saltada = código 1 y nombra la prueba y el módulo; sin fallas, 0 y tabla de tiempos.

	Corre una copia del runner en un árbol temporal que solo tiene los módulos de mentira.
	"""

	def correr(self, modulos: dict[str, str], *args: str) -> tuple[int, str]:
		existe_el_runner(self)
		temporal = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
		self.addCleanup(temporal.cleanup)
		raiz = Path(temporal.name)
		(raiz / "scripts").mkdir()
		shutil.copy(RUNNER, raiz / "scripts" / RUNNER.name)
		estaticas = raiz / "tests" / "estaticas"
		estaticas.mkdir(parents=True)
		(raiz / "tests" / "__init__.py").write_text("", encoding="utf-8")
		(estaticas / "__init__.py").write_text("", encoding="utf-8")
		for nombre, texto in modulos.items():
			(estaticas / f"{nombre}.py").write_text(texto, encoding="utf-8")
		proc = subprocess.run(
			[sys.executable, str(raiz / "scripts" / RUNNER.name), *args], cwd=raiz, capture_output=True, text=True,
			encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONUTF8="1"), timeout=90,
		)
		return proc.returncode, proc.stdout + proc.stderr

	def test_todo_en_verde_sale_0_e_imprime_segundos_por_modulo_y_total(self):
		codigo, salida = self.correr({"test_uno": OK, "test_dos": OK}, "--procesos", "2")
		self.assertEqual(codigo, 0, salida)
		for modulo in ("test_uno", "test_dos"):  # un módulo que no está en TIEMPOS corre igual
			self.assertRegex(salida, rf"{modulo}\S*\s+OK\s+\d+(\.\d+)? ?s", salida)
		self.assertRegex(salida, r"(?i)total\D*\d+(\.\d+)? ?s", salida)

	def test_una_prueba_que_falla_sale_1_y_nombra_prueba_y_modulo(self):
		codigo, salida = self.correr({"test_bien": OK, "test_mal": FALLA}, "--procesos", "2")
		self.assertEqual(codigo, 1, salida)
		self.assertIn("test_mal", salida)
		self.assertIn("test_falla", salida)
		self.assertRegex(salida, r"test_mal\S*\s+FAILED", salida)

	def test_una_prueba_con_error_sale_1_y_nombra_prueba_y_modulo(self):
		codigo, salida = self.correr({"test_bien": OK, "test_roto": ERROR}, "--procesos", "2")
		self.assertEqual(codigo, 1, salida)
		self.assertIn("test_error", salida)
		self.assertRegex(salida, r"test_roto\S*\s+ERROR", salida)

	def test_un_modulo_que_no_importa_sale_1(self):
		codigo, salida = self.correr({"test_bien": OK, "test_no_importa": NO_IMPORTA}, "--procesos", "2")
		self.assertEqual(codigo, 1, salida)
		self.assertIn("test_no_importa", salida)

	def test_una_prueba_saltada_sale_1_y_dice_cual(self):
		codigo, salida = self.correr({"test_salta": SALTA_UNA}, "--procesos", "1")
		self.assertEqual(codigo, 1, salida)
		self.assertIn("test_se_salta", salida)
		self.assertIn("saltada: falta algo", salida)

	def test_una_clase_saltada_en_setupclass_sale_1(self):
		codigo, salida = self.correr({"test_salta_clase": SALTA_LA_CLASE}, "--procesos", "1")
		self.assertEqual(codigo, 1, salida)
		self.assertIn("test_salta_clase", salida)
		self.assertIn("saltada: falta algo", salida)

	def test_sin_pruebas_no_da_verde(self):
		codigo, salida = self.correr({}, "--procesos", "2")
		self.assertEqual(codigo, 1, salida)


class TestLaCISigueConDiscover(unittest.TestCase):
	# Criterio 6 (parte estática) · la CI sigue con `unittest discover` (fuente de verdad del total), no con el runner
	def test_el_paso_de_pruebas_estaticas_usa_discover(self):
		paso = re.search(r"- name: Pruebas estáticas\n\s+run: (.+)", FLUJO.read_text(encoding="utf-8"))
		self.assertIsNotNone(paso, "verificar.yml ya no tiene el paso «Pruebas estáticas»")
		self.assertIn("unittest discover", paso.group(1))
		self.assertNotIn("pruebas_estaticas", paso.group(1))


class TestClaudeMdLoDocumenta(unittest.TestCase):
	# Criterio 7 · CLAUDE.md muestra el runner (con --procesos) junto al comando de discover
	def test_claude_md_explica_el_runner_junto_a_discover(self):
		texto = (RAIZ / "CLAUDE.md").read_text(encoding="utf-8")
		lineas = texto.splitlines()
		discover = next(i for i, l in enumerate(lineas) if l.startswith("- Pruebas estáticas del sitio:") and "discover" in l)
		cerca = "\n".join(lineas[discover:discover + 4])
		self.assertIn("scripts/pruebas_estaticas.py", cerca, "CLAUDE.md no menciona el runner junto al comando de discover")
		self.assertIn("--procesos", cerca)


if __name__ == "__main__":
	unittest.main()
