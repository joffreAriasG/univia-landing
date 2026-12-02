"""Corre las pruebas en navegador (`tests/navegador/test_*.py`) en varios procesos a la vez (#97).

Uso (desde la raíz del repo, con el Python que tenga Playwright):
	python scripts/pruebas_navegador.py                  # todos los grupos, uno por proceso, en paralelo
	python scripts/pruebas_navegador.py --procesos 2     # menos procesos (PC con poca CPU)
	python scripts/pruebas_navegador.py --grupo 2/4      # solo el grupo 2 de 4 (lo usa la CI, un job por grupo)
	python scripts/pruebas_navegador.py --listar         # muestra cómo quedan los grupos, sin correr nada

Reparte los módulos en N grupos equilibrados por tiempo (tabla `TIEMPOS`, medida en local; un módulo nuevo vale
`POR_DEFECTO`). Los módulos muy largos se parten por prueba (`PARTIR`). Las pruebas que miden saltos de diseño
(`AISLADOS`: `test_planes_sin_saltos`, con CPU ×4 y 4G simuladas, y el CLS de `test_agenda_aviso`) van solas en el
grupo 1 para que las demás pruebas no compartan su proceso. Cada grupo es un proceso
de Python con un solo Chromium y un solo servidor (servidor.py). Las pruebas son las mismas que corre
`python -m unittest discover -s tests/navegador -t .`; solo cambia cómo se reparten.

Imprime un resumen por módulo (OK, FAILED o ERROR y segundos) y sale con código 1 si algo falla.
"""

import argparse
import concurrent.futures
import importlib
import os
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = RAIZ / "tests" / "navegador"
PAQUETE = "tests.navegador"

# Segundos aproximados por módulo (o por clase, si el módulo se parte), medidos en local con un solo proceso.
# Solo sirven para repartir: si se desactualizan, los grupos quedan algo desparejos, nada más.
TIEMPOS = {
	"test_agenda_aviso": 12,
	"test_agenda_aviso_accesible": 3,
	"test_agenda_tu_demo": 1,
	"test_caminos_alternos": 13,
	"test_contenido_lead": 8,
	"test_correcciones_top10": 6,
	"test_cu3_cu5": 15,
	"test_demo_movil": 4,
	"test_diseno_top10": 8,
	"test_errores_accesibles": 47,
	"test_flotante_y_asterisco.TestMovil.test_flotante_no_tapa_controles_y_se_sigue_viendo": 62,
	"test_flotante_y_asterisco.TestMovil.test_flotante_visible_sobre_portadas_y_videos": 27,
	"test_flotante_y_asterisco.TestMovil.test_flotante_al_abrir_menu_o_pregunta": 4,
	"test_flotante_y_asterisco.TestMovil.test_flotante_al_cerrar_menu_con_escape": 3,
	"test_flotante_y_asterisco.TestMovil.test_asterisco_de_la_tabla_sigue_a_la_vista_al_deslizar": 1,
	"test_flotante_y_asterisco.TestEscritorio.test_flotante_en_escritorio": 42,
	"test_fuentes": 2,
	"test_medicion": 6,
	"test_pendientes_diseno": 38,
	"test_pestana_nueva": 3,
	"test_planes": 1,
	"test_planes_activacion": 6,
	"test_planes_anual_ahorro": 1,
	"test_planes_encabezado": 1,
	"test_planes_modulos": 1,
	"test_planes_precio_visible": 1,
	"test_planes_selector_anual": 2,
	"test_planes_selector_una_linea": 1,
	"test_planes_sin_saltos": 52,
	"test_planes_tarjeta_v4": 3,
	"test_planes_usuarios": 1,
	"test_validacion_y_bots": 18,
	"test_whatsapp": 8,  # H-100: + número de CONTACTO en 3 páginas con landing.js y las 8 del blog
	"test_whatsapp_blog": 5,
}
POR_DEFECTO = 5  # s; pruebas cortas (las unidades sin tiempo en la tabla, p. ej. un módulo nuevo)
# Miden saltos de diseño (layout-shift; sin_saltos con CPU ×4 y 4G): van juntos y solos en el grupo 1, sin otras pruebas
# en su proceso. En la CI cada grupo es una máquina aparte; en local, si fallan por carga, usa menos --procesos.
AISLADOS = ("test_planes_sin_saltos", "test_agenda_aviso")
PARTIR = ("test_flotante_y_asterisco",)  # se reparten por prueba (módulo.Clase.prueba), no por módulo

MARCA = "##PRUEBAS_NAVEGADOR"  # línea que el proceso de cada grupo imprime por unidad, para el resumen


def unidades() -> list[str]:
	"""Módulos de `tests/navegador/test_*.py`; los de `PARTIR`, como `módulo.Clase.prueba` (una unidad por prueba)."""
	salida = []
	for archivo in sorted(CARPETA.glob("test_*.py")):
		modulo = archivo.stem
		if modulo not in PARTIR:
			salida.append(modulo)
			continue
		cargador = unittest.defaultTestLoader
		for nombre, clase in sorted(vars(importlib.import_module(f"{PAQUETE}.{modulo}")).items()):
			if isinstance(clase, type) and issubclass(clase, unittest.TestCase) and clase.__module__ == f"{PAQUETE}.{modulo}":
				salida += [f"{modulo}.{nombre}.{prueba}" for prueba in cargador.getTestCaseNames(clase)]
	return salida


def repartir(lista: list[str], n: int) -> list[list[str]]:
	"""N grupos: el 1 con los `AISLADOS` y nada más (si hay más de un grupo); el resto, por tiempo, el más largo primero."""
	aislados = [u for u in lista if u in AISLADOS] if n > 1 else []
	grupos = ([aislados] if aislados else []) + [[] for _ in range(n - (1 if aislados else 0))]
	libres = grupos[1:] if aislados else grupos
	for u in sorted((u for u in lista if u not in aislados), key=lambda u: (-TIEMPOS.get(u, POR_DEFECTO), u)):
		min(libres, key=lambda g: sum(TIEMPOS.get(x, POR_DEFECTO) for x in g)).append(u)
	return grupos


def correr_interno(lista: list[str]) -> int:
	"""Corre las unidades en este proceso (un Chromium para todas) e imprime una línea `MARCA` por unidad."""
	sys.path.insert(0, str(RAIZ))
	os.chdir(RAIZ)
	algo_falla = False
	for unidad in lista:
		inicio = time.monotonic()
		try:
			suite = unittest.defaultTestLoader.loadTestsFromName(f"{PAQUETE}.{unidad}")
			resultado = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
			if resultado.errors:
				estado = "ERROR"
			elif resultado.failures or resultado.unexpectedSuccesses:
				estado = "FAILED"
			else:
				estado = "OK"
			detalle = f"{resultado.testsRun} pruebas" + (f", {len(resultado.skipped)} saltadas" if resultado.skipped else "")
		except Exception as e:  # pragma: no cover  (un módulo que no importa)
			estado, detalle = "ERROR", f"{type(e).__name__}: {e}"
		algo_falla |= estado != "OK"
		print(f"{MARCA}\t{unidad}\t{estado}\t{time.monotonic() - inicio:.1f}\t{detalle}", flush=True)
	return 1 if algo_falla else 0


def correr_grupo(numero: int, lista: list[str], tope: float, en_vivo: bool) -> tuple[int, list[tuple], str, float]:
	"""Corre un grupo en su propio proceso. Si pasa de `tope` segundos, lo detiene y lo marca como ERROR.

	`en_vivo`: imprime la salida a medida que llega (con un solo grupo); si no, se guarda y se muestra si algo falla.
	"""
	inicio = time.monotonic()
	entorno = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1")
	proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--interno", *lista], cwd=RAIZ, env=entorno,
	                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
	vencio = threading.Event()

	def detener():
		vencio.set()
		proc.kill()

	reloj = threading.Timer(tope, detener)
	reloj.start()
	lineas = []
	try:
		for linea in proc.stdout:
			lineas.append(linea)
			if en_vivo and not linea.startswith(MARCA + "\t"):
				print(linea, end="", flush=True)
		proc.wait()
	finally:
		reloj.cancel()
	texto = "".join(lineas)
	filas = [tuple(l.split("\t")[1:]) for l in texto.splitlines() if l.startswith(MARCA + "\t")]
	vistas = {f[0] for f in filas}
	motivo = f"venció el plazo de {tope:.0f} s" if vencio.is_set() else f"el proceso terminó con código {proc.returncode}"
	filas += [(u, "ERROR", "0.0", f"{motivo} sin correrla") for u in lista if u not in vistas]
	if (vencio.is_set() or proc.returncode) and all(f[1] == "OK" for f in filas):  # p. ej. se cayó al cerrar Chromium
		filas.append(("(grupo)", "ERROR", "0.0", motivo))
	return numero, filas, texto, time.monotonic() - inicio


def main() -> int:
	ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
	ap.add_argument("--procesos", type=int, default=min(4, os.cpu_count() or 1), help="grupos que corren a la vez (por defecto, hasta 4)")
	ap.add_argument("--grupo", help="i/N: corre solo el grupo i de N (1 ≤ i ≤ N)")
	ap.add_argument("--tope", type=float, default=540, help="segundos máximos por grupo antes de detenerlo (por defecto, 540)")
	ap.add_argument("--listar", action="store_true", help="muestra los grupos y sale")
	ap.add_argument("--interno", nargs="+", help=argparse.SUPPRESS)
	args = ap.parse_args()
	if args.interno:
		return correr_interno(args.interno)

	sys.path.insert(0, str(RAIZ))
	todas = unidades()
	if args.grupo:
		i, n = (int(x) for x in args.grupo.split("/"))
		if not 1 <= i <= n:
			ap.error("--grupo debe ser i/N con 1 ≤ i ≤ N")
	else:
		i, n = None, max(1, args.procesos)
	if n > len(todas):
		ap.error(f"hay {len(todas)} unidades de prueba: no alcanzan para {n} grupos")
	repartidos = repartir(todas, n)
	grupos = {i: repartidos[i - 1]} if i else dict(enumerate(repartidos, start=1))
	vacios = [numero for numero, lista in grupos.items() if not lista]
	if vacios:  # un grupo vacío en la CI pasaría en verde sin probar nada
		print(f"Grupos sin pruebas: {vacios}. Usa menos grupos.")
		return 1

	for numero, lista in grupos.items():
		estimado = sum(TIEMPOS.get(u, POR_DEFECTO) for u in lista)
		print(f"Grupo {numero} (~{estimado} s): {', '.join(lista) or '(vacío)'}")
	if args.listar:
		return 0
	sys.stdout.flush()

	inicio = time.monotonic()
	filas, fallaron = [], []
	with concurrent.futures.ThreadPoolExecutor(max_workers=len(grupos)) as ejecutor:
		en_vivo = len(grupos) == 1
		trabajos = [ejecutor.submit(correr_grupo, numero, lista, args.tope, en_vivo) for numero, lista in grupos.items()]
		for trabajo in concurrent.futures.as_completed(trabajos):
			numero, suyas, texto, segundos = trabajo.result()
			print(f"Grupo {numero} terminó en {segundos:.0f} s", flush=True)
			filas += [(numero, *f) for f in suyas]
			if any(f[1] != "OK" for f in suyas):
				fallaron.append((numero, texto))

	for numero, texto in sorted(fallaron):
		if len(grupos) > 1:  # con un solo grupo, la salida ya salió en vivo
			print(f"\n===== Salida del grupo {numero} =====\n{texto.rstrip()}")
	print("\nResumen por módulo:")
	for numero, unidad, estado, segundos, detalle in sorted(filas, key=lambda f: f[1]):
		print(f"  {estado:<6} {float(segundos):6.1f} s  g{numero}  {unidad}  ({detalle})")
	malos = [f for f in filas if f[2] != "OK"]
	print(f"\n{len(filas) - len(malos)} OK, {len(malos)} con fallas · {time.monotonic() - inicio:.0f} s en total")
	return 1 if malos else 0


if __name__ == "__main__":
	sys.exit(main())
