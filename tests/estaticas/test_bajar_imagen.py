"""H-112 (criterios 2, 6 y 7): la bajada de la imagen de Playwright, simulada sin Docker ni red.

Interfaz de `scripts/bajar_imagen.py`:
  --imagen X --intentos N --tope SEGUNDOS [--comando-pull CMD ARG...]
  `--comando-pull` va al final y reemplaza a `docker pull`; el script le agrega la imagen como último argumento.
  Salida 0 = imagen bajada; salida 3 = fallaron todos los intentos (corre el respaldo).
  Una línea por intento: `intento 1/3: 1.0 s -> bien|tope|error`.
  Si existe GITHUB_STEP_SUMMARY, agrega al final de ese archivo la vía usada: `imagen (intento n)` o `respaldo`.
  H-114: si existe GITHUB_OUTPUT, agrega `via=imagen` o `via=respaldo`.
"""

import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from tests.estaticas import sitio

SCRIPT = sitio.RAIZ / "scripts" / "bajar_imagen.py"
IMAGEN = "registro.invalid/playwright:v0.0.0-prueba"
RESPALDO = 3
INTENTO = re.compile(r"^intento (\d+)/(\d+): (\d+(?:\.\d+)?) s -> (bien|tope|error)\s*$", re.M)
DORMIDO = 4  # segundos que duerme el pull «lento»; el tope de las pruebas es 1 s

# Pull de mentira: en la llamada n hace lo que dice el n-ésimo elemento del plan (`ok`, `fallo` o `lento`).
PULL_FALSO = f"""
import sys, time
from pathlib import Path

carpeta, plan, imagen = Path(sys.argv[1]), sys.argv[2].split(","), sys.argv[3]
n = len(list(carpeta.glob("llamada-*"))) + 1
(carpeta / f"llamada-{{n}}").write_text(imagen, encoding="utf-8")
paso = plan[n - 1]
if paso == "lento":
	time.sleep({DORMIDO})
	(carpeta / f"sobrevivio-{{n}}").write_text("", encoding="utf-8")
sys.exit(1 if paso == "fallo" else 0)
"""


class PruebaDeBajada(unittest.TestCase):
	def setUp(self):
		temporal = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
		self.addCleanup(temporal.cleanup)
		self.carpeta = Path(temporal.name)
		self.falso = self.carpeta / "pull_falso.py"
		self.falso.write_text(PULL_FALSO, encoding="utf-8")
		self.resumen = self.carpeta / "resumen.md"

	def bajar(self, plan: str, *, tope: int = 10, con_resumen: bool = True, comando: list[str] | None = None,
	          con_salida: Path | None = None):
		entorno = {k: v for k, v in os.environ.items() if not k.startswith("GITHUB_")}
		entorno["PYTHONIOENCODING"] = "utf-8"
		if con_resumen:
			entorno["GITHUB_STEP_SUMMARY"] = str(self.resumen)
		if con_salida:
			entorno["GITHUB_OUTPUT"] = str(con_salida)
		comando = comando or [sys.executable, str(self.falso), str(self.carpeta), plan]
		inicio = time.monotonic()
		proc = subprocess.run(
			[sys.executable, str(SCRIPT), "--imagen", IMAGEN, "--intentos", "3", "--tope", str(tope),
			 "--comando-pull", *comando],
			capture_output=True, text=True, encoding="utf-8", errors="replace", env=entorno, timeout=60,
		)
		self.duro = time.monotonic() - inicio
		self.salida = proc.stdout + proc.stderr
		return proc.returncode

	def intentos(self) -> list[tuple[int, int, float, str]]:
		return [(int(n), int(de), float(s), como) for n, de, s, como in INTENTO.findall(self.salida)]

	def llamadas(self) -> list[str]:
		return [p.read_text(encoding="utf-8") for p in sorted(self.carpeta.glob("llamada-*"))]

	def via(self) -> str:
		self.assertTrue(self.resumen.exists(), "no escribió en GITHUB_STEP_SUMMARY\n" + self.salida)
		return self.resumen.read_text(encoding="utf-8").strip().splitlines()[-1]


class TestSalidaDelPaso(PruebaDeBajada):
	"""H-114 (criterio 1): además del resumen, deja `via=imagen|respaldo` en GITHUB_OUTPUT para el flujo."""

	def setUp(self):
		super().setUp()
		self.salidas = self.carpeta / "github_output.txt"

	def lineas_de_salida(self) -> list[str]:
		self.assertTrue(self.salidas.exists(), "no escribió en GITHUB_OUTPUT\n" + self.salida)
		return self.salidas.read_text(encoding="utf-8").splitlines()

	def test_con_la_imagen_escribe_via_imagen(self):
		self.assertEqual(self.bajar("fallo,ok", con_salida=self.salidas), 0, self.salida)
		self.assertEqual(self.lineas_de_salida(), ["via=imagen"])
		self.assertIn("imagen (intento 2)", self.via())  # el resumen sigue como en H-112

	def test_sin_la_imagen_escribe_via_respaldo(self):
		self.assertEqual(self.bajar("fallo,fallo,fallo", con_salida=self.salidas), RESPALDO, self.salida)
		self.assertEqual(self.lineas_de_salida(), ["via=respaldo"])
		self.assertIn("respaldo", self.via())

	def test_la_salida_se_agrega_sin_borrar_lo_que_habia(self):
		self.salidas.write_text("previa=1\n", encoding="utf-8")
		self.assertEqual(self.bajar("ok", con_salida=self.salidas), 0, self.salida)
		self.assertEqual(self.lineas_de_salida(), ["previa=1", "via=imagen"])

	def test_sin_github_output_tambien_funciona(self):
		self.assertEqual(self.bajar("ok"), 0, self.salida)
		self.assertNotIn("Traceback", self.salida)
		self.assertFalse(self.salidas.exists())


class TestBajarImagen(PruebaDeBajada):
	def test_pull_rapido_baja_al_primer_intento(self):
		self.assertEqual(self.bajar("ok"), 0, self.salida)
		self.assertEqual(self.llamadas(), [IMAGEN])
		self.assertEqual([(n, de, como) for n, de, _, como in self.intentos()], [(1, 3, "bien")], self.salida)
		self.assertIn("imagen (intento 1)", self.via())
		self.assertNotIn("respaldo", self.resumen.read_text(encoding="utf-8"))

	def test_un_pull_que_pasa_del_tope_se_mata_y_se_reintenta(self):
		self.assertEqual(self.bajar("lento,ok", tope=1), 0, self.salida)
		self.assertEqual(self.llamadas(), [IMAGEN, IMAGEN])
		self.assertEqual([como for *_, como in self.intentos()], ["tope", "bien"], self.salida)
		segundos = self.intentos()[0][2]
		self.assertGreaterEqual(segundos, 0.9)
		self.assertLess(segundos, DORMIDO - 0.5, "el intento no se cortó en el tope")
		time.sleep(DORMIDO)  # si el pull lento siguiera vivo, ya habría dejado su marca
		self.assertEqual(list(self.carpeta.glob("sobrevivio-*")), [], "el pull vencido no se mató")
		self.assertIn("imagen (intento 2)", self.via())

	def test_un_error_se_reintenta_y_se_detiene_al_funcionar(self):
		self.assertEqual(self.bajar("fallo,ok,ok"), 0, self.salida)
		self.assertEqual(len(self.llamadas()), 2)
		self.assertEqual([(n, como) for n, _, _, como in self.intentos()], [(1, "error"), (2, "bien")], self.salida)
		self.assertIn("imagen (intento 2)", self.via())

	def test_tres_fallos_activan_el_respaldo(self):
		self.assertEqual(self.bajar("fallo,fallo,fallo,ok"), RESPALDO, self.salida)
		self.assertEqual(len(self.llamadas()), 3, "son 3 intentos, ni uno más")
		self.assertEqual([(n, como) for n, _, _, como in self.intentos()],
		                 [(1, "error"), (2, "error"), (3, "error")], self.salida)
		self.assertIn("respaldo", self.via())

	def test_tres_topes_activan_el_respaldo_sin_esperar_a_los_pulls(self):
		self.assertEqual(self.bajar("lento,lento,lento", tope=1), RESPALDO, self.salida)
		self.assertEqual([como for *_, como in self.intentos()], ["tope"] * 3, self.salida)
		self.assertLess(self.duro, 3 * DORMIDO - 2, "esperó a los pulls en vez de cortarlos en el tope")
		self.assertIn("respaldo", self.via())

	def test_un_comando_que_no_existe_cuenta_como_error(self):
		self.assertEqual(self.bajar("", comando=["comando-que-no-existe-h112"]), RESPALDO, self.salida)
		self.assertEqual([como for *_, como in self.intentos()], ["error"] * 3, self.salida)

	def test_el_resumen_se_agrega_sin_borrar_lo_que_habia(self):
		self.resumen.write_text("linea previa\n", encoding="utf-8")
		self.assertEqual(self.bajar("ok"), 0, self.salida)
		self.assertTrue(self.resumen.read_text(encoding="utf-8").startswith("linea previa\n"))
		self.assertIn("imagen (intento 1)", self.via())

	def test_sin_github_step_summary_tambien_funciona(self):
		self.assertEqual(self.bajar("fallo,fallo,fallo", con_resumen=False), RESPALDO, self.salida)
		self.assertEqual(len(self.intentos()), 3, self.salida)
		self.assertFalse(self.resumen.exists())


if __name__ == "__main__":
	unittest.main()
