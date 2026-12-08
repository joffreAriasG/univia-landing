"""Ayudas de las pruebas de H-128 (univia-landing#128) para `test_pruebas_estaticas.py` y `test_pruebas_navegador.py`.

No es un módulo de pruebas (no empieza con `test_`): corre una copia de un runner en un árbol temporal con módulos de
mentira, con un tiempo máximo que mata todo el árbol de procesos (Windows: `taskkill /T`; Linux: grupo de procesos),
y comprueba por PID si un proceso nieto sigue vivo. Solo biblioteca estándar; vale en Windows y en Linux (la CI).
"""

import os
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

WINDOWS = os.name == "nt"

# Módulos de mentira (sin Playwright: valen en estaticas y en navegador)
BIEN = """import unittest


class Bien(unittest.TestCase):
	def test_pasa(self):
		pass
"""
FLECHA = """import unittest


class Flecha(unittest.TestCase):
	def test_flecha(self):
		self.assertEqual("a → b", "a ≤ b")
"""
# La prueba lanza un nieto que escribe su PID (en el archivo de `H128_PID`) y duerme 30 s; después duerme ella misma.
CON_NIETO = """import os
import subprocess
import sys
import time
import unittest

NIETO = "import os, time; open(os.environ['H128_PID'], 'w').write(str(os.getpid())); time.sleep(30)"


class ConNieto(unittest.TestCase):
	def test_con_nieto(self):
		subprocess.Popen([sys.executable, "-c", NIETO])
		for _ in range(40):  # espera (hasta 2 s) a que el nieto deje su PID; con el tope de 1 s no llega al final
			if os.path.exists(os.environ["H128_PID"]) and os.path.getsize(os.environ["H128_PID"]):
				break
			time.sleep(0.05)
		print("LINEA_ANTES_DEL_TOPE", flush=True)
		time.sleep(30)
"""


def vive(pid: int) -> bool:
	"""¿Sigue vivo el proceso `pid`? (un zombi en Linux cuenta como muerto)."""
	if WINDOWS:
		import ctypes
		k32 = ctypes.windll.kernel32
		k32.OpenProcess.restype = ctypes.c_void_p
		k32.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
		k32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
		k32.CloseHandle.argtypes = [ctypes.c_void_p]
		manejador = k32.OpenProcess(0x1000, 0, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
		if not manejador:
			return False
		codigo = ctypes.c_ulong()
		k32.GetExitCodeProcess(manejador, ctypes.byref(codigo))
		k32.CloseHandle(manejador)
		return codigo.value == 259  # STILL_ACTIVE
	try:
		os.kill(pid, 0)
	except ProcessLookupError:
		return False
	except PermissionError:
		return True
	try:
		return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
	except OSError:
		return True


def matar(pid: int, arbol: bool = False):
	"""Mata `pid` (y, con `arbol`, todo lo que colgaba de él; en Linux, su grupo: el proceso se lanzó con sesión propia)."""
	if WINDOWS:
		subprocess.run(["taskkill", *(["/T"] if arbol else []), "/F", "/PID", str(pid)], capture_output=True)
		return
	try:
		os.killpg(pid, signal.SIGKILL) if arbol else os.kill(pid, signal.SIGKILL)
	except OSError:
		pass


@dataclass
class Corrida:
	codigo: int | None  # None: se pasó del tiempo máximo de la prueba y hubo que matarla
	salida: str
	segundos: float
	pid_nieto: int | None = None
	nieto_vivo: bool = False
	tope: float = 0  # el `--tope` con que se corrió (solo en `correr_con_tope`)

	@property
	def texto(self) -> str:
		"""La salida sangrada, para los mensajes de falla: si no, sus líneas `##PRUEBAS_...` se confundirían con las del
		runner que corre esta prueba (cuenta unidades por líneas que empiezan con esa marca)."""
		return os.linesep.join("    | " + linea for linea in self.salida.splitlines())


def correr(runner: Path, carpeta: str, modulos: dict[str, str], args: list[str], entorno: dict[str, str] | None = None,
           git: bool = False, limite: float = 20) -> Corrida:
	"""Copia `runner` a un árbol temporal con `tests/<carpeta>/` y esos módulos, lo corre y devuelve el resultado.

	`entorno` se suma al del proceso (con `PYTHONUTF8=1` por defecto). `git`: el árbol es un repo con un commit y un
	archivo nuevo sin commit (`index.html`). `limite`: si el runner pasa de ahí, se mata todo el árbol de procesos
	y `codigo` queda en None. Si el módulo escribe un PID en `H128_PID`, se comprueba al final si ese proceso sigue vivo
	(y se mata, para no dejar huérfanos).
	"""
	with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporal:
		raiz = Path(temporal) / "sitio"
		(raiz / "scripts").mkdir(parents=True)
		(raiz / "tests" / carpeta).mkdir(parents=True)
		(raiz / "scripts" / runner.name).write_text(runner.read_text(encoding="utf-8"), encoding="utf-8")
		(raiz / "tests" / "__init__.py").write_text("", encoding="utf-8")
		(raiz / "tests" / carpeta / "__init__.py").write_text("", encoding="utf-8")
		for nombre, texto in modulos.items():
			(raiz / "tests" / carpeta / f"{nombre}.py").write_text(texto, encoding="utf-8")
		if git:
			for cmd in (["init", "-q"], ["add", "-A"],
			            ["-c", "user.name=prueba", "-c", "user.email=prueba@example.invalid", "-c", "commit.gpgsign=false",
			             "commit", "-q", "-m", "base"]):
				subprocess.run(["git", *cmd], cwd=raiz, capture_output=True, check=True)
			(raiz / "index.html").write_text("<!doctype html>\n", encoding="utf-8")
		archivo_pid = Path(temporal) / "nieto.pid"
		entorno_final = {**os.environ, "PYTHONUTF8": "1", "H128_PID": str(archivo_pid), **(entorno or {})}
		inicio = time.monotonic()
		proc = subprocess.Popen([sys.executable, str(raiz / "scripts" / runner.name), *args], cwd=raiz, env=entorno_final,
		                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
		                        start_new_session=not WINDOWS)
		corrida = Corrida(None, "", 0)

		def mirar_al_nieto():
			if archivo_pid.exists() and archivo_pid.read_text().strip().isdigit():
				corrida.pid_nieto = int(archivo_pid.read_text())
				for _ in range(10):  # un instante, por si el sistema aún está cerrando el proceso
					corrida.nieto_vivo = vive(corrida.pid_nieto)
					if not corrida.nieto_vivo:
						break
					time.sleep(0.1)

		try:
			corrida.salida, _ = proc.communicate(timeout=limite)
			corrida.codigo = proc.returncode
			corrida.segundos = time.monotonic() - inicio
			mirar_al_nieto()
		except subprocess.TimeoutExpired:
			corrida.segundos = time.monotonic() - inicio
			mirar_al_nieto()  # antes de matar el árbol del runner, que se llevaría al nieto
			matar(proc.pid, arbol=True)
			try:
				corrida.salida, _ = proc.communicate(timeout=5)
			except subprocess.TimeoutExpired:
				corrida.salida = "(sin salida: el pipe sigue abierto)"
		corrida.salida = corrida.salida or ""
		if corrida.nieto_vivo:
			matar(corrida.pid_nieto)  # no dejar huérfanos
			time.sleep(0.2)
		return corrida


def correr_con_tope(runner: Path, carpeta: str, modulos: dict[str, str], args: list[str], topes: tuple[float, ...]) -> Corrida:
	"""Corre con `--tope` de `topes[0]` s (1 s). Si la máquina está tan cargada que el nieto ni alcanzó a arrancar antes
	del tope (p. ej. dentro del runner con 6 procesos a la vez), repite con el siguiente tope: sin PID no hay nada que medir."""
	for tope in topes:
		corrida = correr(runner, carpeta, modulos, [*args, "--tope", str(tope)], limite=tope + 5)
		corrida.tope = tope
		if corrida.pid_nieto is not None:
			break
	return corrida


class Corridas:
	"""Las corridas de una clase de pruebas: la primera vez que alguna prueba pide una, salen todas a la vez (hilos), y
	cada una se hace una sola vez. Así las pruebas de H-128 cuestan lo que tarda la más lenta, no la suma."""

	def __init__(self, runner: Path, carpeta: str, recetas: dict[str, dict]):
		self.runner, self.carpeta, self.recetas, self.futuros = runner, carpeta, recetas, {}

	def hacer(self, receta: dict) -> Corrida:
		if "topes" in receta:
			return correr_con_tope(self.runner, self.carpeta, receta["modulos"], receta["args"], receta["topes"])
		return correr(self.runner, self.carpeta, **receta)

	def __getitem__(self, nombre: str) -> Corrida:
		if not self.futuros:
			ejecutor = ThreadPoolExecutor(max_workers=len(self.recetas))
			self.futuros = {n: ejecutor.submit(self.hacer, r) for n, r in self.recetas.items()}
			ejecutor.shutdown(wait=False)
		return self.futuros[nombre].result()
