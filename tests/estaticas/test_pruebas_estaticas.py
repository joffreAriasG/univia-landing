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

from tests.estaticas import runners_h128 as h128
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
		# H-128, criterio 5 (sin corrida nueva) · el encabezado habla de unidades, no solo de módulos
		self.assertIn("Resumen por unidad (m", salida, "el encabezado del resumen sigue diciendo «por módulo»")
		self.assertNotIn("Resumen por módulo", salida)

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


# RN: ninguna (herramienta de desarrollo) · H-128
CP1252 = {"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}  # así se reproduce la consola de Windows, también en Linux


class TestRunnerH128(unittest.TestCase):
	"""H-128, criterios 1 a 4 · sin caerse con «→», con tope que mata el árbol y sin quedarse leyendo el pipe.

	Corre una copia del runner en un árbol temporal con módulos de mentira (como `TestCodigoDeSalida`). Son 4 corridas
	(criterio 7 de la historia), una sola vez cada una, a la vez y con `--tope` de 1 s (si el equipo está muy cargado y el nieto no alcanza a arrancar, se repite con 3 y 6 s).
	"""

	CORRIDAS = h128.Corridas(RUNNER, "estaticas", {
		"flecha_1": dict(args=["--procesos", "1"], modulos={"test_flecha": h128.FLECHA}, entorno=CP1252),
		"flecha_2": dict(args=["--procesos", "2"], modulos={"test_flecha": h128.FLECHA, "test_bien": h128.BIEN}, entorno=CP1252),
		"tope": dict(args=["--procesos", "2"], modulos={"test_nieto": h128.CON_NIETO, "test_bien": h128.BIEN}, topes=(1, 3, 6)),
		"ayuda": dict(args=["--help"], modulos={"test_bien": h128.BIEN}, entorno=CP1252),
	})

	@classmethod
	def corrida(cls, nombre: str) -> h128.Corrida:
		existe_el_runner(unittest.TestCase())
		return cls.CORRIDAS[nombre]

	def assert_resumen_completo(self, c: h128.Corrida):
		self.assertFalse("UnicodeEncodeError" in c.salida, "el runner se cayó con «→»: " + c.texto)
		self.assertEqual(c.codigo, 1, c.texto)
		self.assertIn("Resumen por", c.salida, "no hay resumen: " + c.texto)
		self.assertRegex(c.salida, r"test_flecha\S*\s+FAILED\s+\S+ s\s+\(g\d; 1 pruebas\)", "la unidad no quedó en FAILED con 1 pruebas: " + c.texto)

	# Criterio 1 · una prueba que falla con «→» no tumba el runner (consola cp1252 y pipe): una sola unidad (salida en vivo)
	def test_una_prueba_con_flecha_deja_el_resumen_con_un_proceso(self):
		self.assert_resumen_completo(self.corrida("flecha_1"))

	# Criterio 1 · lo mismo con 2 procesos (pasa por «Salida del grupo»)
	def test_una_prueba_con_flecha_deja_el_resumen_con_dos_procesos(self):
		self.assert_resumen_completo(self.corrida("flecha_2"))

	# Criterio 2 (parte estaticas) · --help sale con 0 aunque la consola sea cp1252
	def test_la_ayuda_sale_con_0_en_cp1252(self):
		c = self.corrida("ayuda")
		self.assertFalse("UnicodeEncodeError" in c.salida, c.texto)
		self.assertEqual(c.codigo, 0, c.texto)
		self.assertIn("--procesos", c.salida)

	# Criterio 3 · con el tope vencido el runner termina en <= tope + 3 s, la unidad queda en ERROR y el código es 1
	def test_el_tope_termina_el_runner_en_tope_mas_3_s_con_la_unidad_en_error(self):
		c = self.corrida("tope")
		self.assertIsNotNone(c.codigo, f"el runner seguía vivo a los {c.segundos:.0f} s con --tope {c.tope:g}: el tope no mató al nieto, que tenía abierto el pipe")
		self.assertLessEqual(c.segundos, c.tope + 3, f"el runner tardó {c.segundos:.1f} s con --tope {c.tope:g} (máximo tope + 3 s)")
		self.assertEqual(c.codigo, 1, c.texto)
		self.assertRegex(c.salida, r"test_nieto\S*\s+ERROR", c.texto)
		self.assertIn("venció el plazo", c.salida)

	# Criterio 3 · al terminar el runner, el nieto de la prueba ya no vive (se comprueba por su PID)
	def test_el_tope_mata_tambien_al_nieto(self):
		c = self.corrida("tope")
		self.assertIsNotNone(c.pid_nieto, "el nieto no llegó a escribir su PID antes del tope: " + c.texto)
		self.assertFalse(c.nieto_vivo, f"el nieto (PID {c.pid_nieto}) seguía vivo después del tope")

	# Criterio 4 · lo que ya llegó del grupo entra en su salida, y no se espera al pipe más allá del margen
	def test_con_el_tope_vencido_la_salida_del_grupo_trae_lo_que_ya_llego(self):
		c = self.corrida("tope")
		self.assertIsNotNone(c.codigo, f"el runner se quedó leyendo el pipe más de {c.segundos:.0f} s")
		self.assertRegex(c.salida, r"===== Salida del grupo \d+ =====[\s\S]*LINEA_ANTES_DEL_TOPE", c.texto)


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
