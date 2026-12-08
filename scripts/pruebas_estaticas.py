"""Corre las pruebas estáticas (`tests/estaticas/test_*.py`) en varios procesos a la vez (#126, H-126).

Uso (desde la raíz del repo, con el mismo Python de siempre; no necesita Playwright):
	python scripts/pruebas_estaticas.py                  # todos los grupos, uno por proceso, en paralelo
	python scripts/pruebas_estaticas.py --procesos 4     # menos (o más) procesos; por defecto, según los núcleos, hasta 6
	python scripts/pruebas_estaticas.py --listar         # muestra los grupos y los ids de las pruebas, sin correr nada

Reparte las unidades en N grupos equilibrados por tiempo (tabla `TIEMPOS`, medida en local; lo que no está vale
`POR_DEFECTO`). Una unidad es un módulo, o una clase (`PARTIR_CLASE`) o una prueba (`PARTIR_PRUEBA`) de los módulos
pesados. `test_bajar_imagen` mide segundos (topes y reintentos): va sola en su grupo (`AISLADOS`) para que la carga de
las demás no la desordene. Cada grupo es un proceso de Python. Las pruebas son las mismas que corre
`python -m unittest discover -s tests/estaticas -t .` (la CI sigue con ese comando): solo cambia cómo se reparten.

Imprime una línea por unidad (OK, FAILED o ERROR y segundos) y `Total ... s`. Sale con código 1 si algo falla, da
error, se salta (`saltada: <motivo>`), un módulo no importa o no hay pruebas: un verde sin probar nada no sirve.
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
CARPETA = RAIZ / "tests" / "estaticas"
PAQUETE = "tests.estaticas"

# Segundos por unidad medidos en local con 4 procesos (2026-12-08; con carga, algo más que en serie). Solo sirven para repartir: si se
# desactualizan, los grupos quedan algo desparejos, nada más. Las unidades que no están valen `POR_DEFECTO`.
TIEMPOS = {
	"test_bajar_imagen": 17.4,
	"test_carpetas_internas": 36.2,
	"test_correo": 2.6,
	"test_pruebas_estaticas": 14.6,
	"test_pruebas_navegador": 8.5,
	"test_publicacion.LeadJsEnProduccion.test_las_12_paginas_cargan_lead_js_del_erp_de_produccion": 2.9,
	"test_publicacion.LeadJsEnProduccion.test_ningun_archivo_menciona_qa": 2.5,
	"test_publicacion.TestCopiaDePrueba.test_conserva_qa_dominio_y_noindex": 0.9,
	"test_publicacion.TestCopiaDePrueba.test_sin_herramientas": 1.5,
	"test_publicacion.TestElBuildNoDejaPasarUnaPaginaSinLeadJs.test_blog_y_politica_intactos_construyen": 4.1,
	"test_publicacion.TestElBuildNoDejaPasarUnaPaginaSinLeadJs.test_falla_en_cada_una_de_las_12_paginas_si_el_canal_es_otro": 25.9,
	"test_publicacion.TestElBuildNoDejaPasarUnaPaginaSinLeadJs.test_falla_en_cada_una_de_las_12_paginas_si_falta_lead_js": 27.0,
	"test_publicacion.TestElBuildNoDejaPasarUnaPaginaSinLeadJs.test_falla_en_cada_una_de_las_12_paginas_si_lead_js_es_de_otro_erp": 23.7,
	"test_publicacion.TestElBuildNoDejaPasarUnaPaginaSinLeadJs.test_falla_si_el_indice_del_blog_no_carga_lead_js": 2.7,
	"test_publicacion.TestElBuildNoDejaPasarUnaPaginaSinLeadJs.test_falla_si_la_politica_carga_lead_js_de_otro_erp": 2.2,
	"test_publicacion.TestElBuildNoDejaPasarUnaPaginaSinLeadJs.test_falla_si_la_politica_no_carga_lead_js": 2.0,
	"test_publicacion.TestElBuildNoDejaPasarUnaPaginaSinLeadJs.test_falla_si_un_articulo_del_blog_carga_el_lead_js_de_qa_en_produccion": 3.0,
	"test_publicacion.TestElBuildNoDejaPasarUnaPaginaSinLeadJs.test_falla_si_una_pagina_carga_lead_js_de_otro_erp": 2.6,
	"test_publicacion.TestElBuildNoDejaPasarUnaPaginaSinLeadJs.test_falla_si_una_pagina_no_carga_lead_js": 2.7,
	"test_publicacion.TestElBuildNoDejaPasarUnaPaginaSinLeadJs.test_la_copia_de_prueba_tambien_vigila_el_blog": 3.4,
	"test_publicacion.TestElBuildNoDejaPasarUnaPaginaSinLeadJs.test_la_copia_intacta_construye": 2.5,
	"test_publicacion.TestLeadJsEnCopiaDePrueba.test_las_12_paginas_cargan_lead_js_de_qa_y_ninguna_nombra_el_erp_de_produccion": 1.4,
	"test_publicacion.TestLeadJsEnProduccionLanzada.test_las_12_paginas_cargan_lead_js_del_erp_de_produccion": 1.7,
	"test_publicacion.TestLeadJsEnProduccionLanzada.test_ningun_archivo_menciona_qa": 4.1,
	"test_publicacion.TestLeadJsEnProduccionSinLanzar.test_las_12_paginas_cargan_lead_js_del_erp_de_produccion": 1.9,
	"test_publicacion.TestLeadJsEnProduccionSinLanzar.test_ningun_archivo_menciona_qa": 1.8,
	"test_publicacion.TestProduccionLanzada.test_sin_noindex_con_robots_y_sitemap": 1.6,
	"test_publicacion.TestProduccionSinLanzar.test_erp_y_dominio_de_produccion_con_noindex": 1.2,
	"test_publicacion.TestProduccionSinLanzar.test_sin_herramientas": 3.3,
	"test_sincronizar_contacto.TestAnalizadorCompartido": 13.9,
	"test_sincronizar_contacto.TestExcepcionesEnElScript": 14.9,
	"test_sincronizar_contacto.TestIdempotente": 20.7,
	"test_sincronizar_contacto.TestIdempotenteCorreo": 20.6,
	"test_sincronizar_contacto.TestInterfaz": 4.6,
	"test_sincronizar_contacto.TestLimites": 15.6,
	"test_sincronizar_contacto.TestMutacion": 11.2,
	"test_sincronizar_contacto.TestMutacionDelCorreo": 17.5,
	"test_sincronizar_contacto.TestNombresDeArchivoConArroba": 9.8,
	"test_sincronizar_contacto.TestPublicacion": 9.3,
	"test_sincronizar_contacto.TestReescribe": 20.4,
	"test_sincronizar_contacto.TestReescribeElCorreo": 17.3,
}
POR_DEFECTO = 0.3  # s; las pruebas cortas (y cualquier módulo nuevo)
AISLADOS = ("test_bajar_imagen",)  # solas en su grupo (si hay más de un grupo)
PARTIR_CLASE = ("test_sincronizar_contacto",)  # se reparten por clase (módulo.Clase)
PARTIR_PRUEBA = ("test_publicacion",)  # se reparten por prueba (módulo.Clase.prueba): una clase pesa 80 s

MARCA = "##PRUEBAS_ESTATICAS"  # línea que el proceso de cada grupo imprime por unidad, para el resumen


def clases(modulo: str):
	"""Las clases de prueba definidas en `modulo` (nombre, clase), en orden alfabético."""
	mod = importlib.import_module(f"{PAQUETE}.{modulo}")
	return [(n, c) for n, c in sorted(vars(mod).items())
	        if isinstance(c, type) and issubclass(c, unittest.TestCase) and c.__module__ == mod.__name__]


def unidades() -> list[str]:
	"""Módulos de `tests/estaticas/test_*.py`; los de `PARTIR_*`, por clase o por prueba."""
	salida = []
	for archivo in sorted(CARPETA.glob("test_*.py")):
		modulo = archivo.stem
		if modulo not in PARTIR_CLASE + PARTIR_PRUEBA:
			salida.append(modulo)
			continue
		try:
			for nombre, clase in clases(modulo):
				if not unittest.defaultTestLoader.getTestCaseNames(clase):
					continue  # una clase base sin pruebas
				if modulo in PARTIR_CLASE:
					salida.append(f"{modulo}.{nombre}")
				else:
					salida += [f"{modulo}.{nombre}.{p}" for p in unittest.defaultTestLoader.getTestCaseNames(clase)]
		except Exception:  # no importa: se deja entero y el grupo lo marca ERROR al correrlo
			salida.append(modulo)
	return salida


def tiempo(unidad: str) -> float:
	return TIEMPOS.get(unidad, POR_DEFECTO)


def repartir(lista: list[str], n: int) -> list[list[str]]:
	"""N grupos: uno con los `AISLADOS` y nada más (si hay más de un grupo); el resto, por tiempo, el más largo primero."""
	aislados = [u for u in lista if u.split(".")[0] in AISLADOS] if n > 1 else []
	grupos = ([aislados] if aislados else []) + [[] for _ in range(n - (1 if aislados else 0))]
	libres = grupos[1:] if aislados else grupos
	for u in sorted((u for u in lista if u not in aislados), key=lambda u: (-tiempo(u), u)):
		min(libres, key=lambda g: sum(tiempo(x) for x in g)).append(u)
	return grupos


def ids_de(unidad: str) -> list[str]:
	"""Los ids completos (`tests.estaticas.módulo.Clase.prueba`) de las pruebas de una unidad."""
	salida = []

	def recorrer(suite):
		for t in suite:
			recorrer(t) if isinstance(t, unittest.TestSuite) else salida.append(t.id())

	recorrer(unittest.defaultTestLoader.loadTestsFromName(f"{PAQUETE}.{unidad}"))
	return salida


def correr_interno(lista: list[str]) -> int:
	"""Corre las unidades en este proceso e imprime una línea `MARCA` por unidad. Toda saltada es una falla."""
	sys.path.insert(0, str(RAIZ))
	os.chdir(RAIZ)
	algo_falla = False
	for unidad in lista:
		inicio = time.monotonic()
		try:
			suite = unittest.defaultTestLoader.loadTestsFromName(f"{PAQUETE}.{unidad}")
			resultado = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
			for prueba, motivo in resultado.skipped:
				print(f"FALLA: {prueba} ({unidad}): saltada: {motivo}", flush=True)
			if resultado.errors:
				estado = "ERROR"
			elif resultado.failures or resultado.unexpectedSuccesses or resultado.skipped:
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
	"""Corre un grupo en su propio proceso. Si pasa de `tope` segundos, lo detiene y lo marca como ERROR."""
	inicio = time.monotonic()
	entorno = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
	proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--interno", *lista], cwd=RAIZ, env=entorno,
	                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", start_new_session=os.name != "nt")
	vencio = threading.Event()

	def detener():
		vencio.set()
		if os.name == "nt":
			try:
				ok = subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True).returncode == 0
			except OSError:
				ok = False
			if not ok:  # sin taskkill o si falla: al menos el hijo
				try:
					proc.kill()
				except OSError:
					pass
		else:
			try:
				os.killpg(proc.pid, 9)
			except OSError:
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
	if (vencio.is_set() or proc.returncode) and all(f[1] == "OK" for f in filas):
		filas.append(("(grupo)", "ERROR", "0.0", motivo))
	return numero, filas, texto, time.monotonic() - inicio


def main() -> int:
	for f in (sys.stdout, sys.stderr):
		f.reconfigure(errors="replace", encoding="utf-8")
	ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
	ap.add_argument("--procesos", type=int, default=min(6, os.cpu_count() or 1), help="grupos que corren a la vez (por defecto, según los núcleos, hasta 6)")
	ap.add_argument("--tope", type=float, default=540, help="segundos máximos por grupo antes de detenerlo (por defecto, 540)")
	ap.add_argument("--listar", action="store_true", help="muestra los grupos y los ids de las pruebas, sin correr nada")
	ap.add_argument("--interno", nargs="+", help=argparse.SUPPRESS)
	args = ap.parse_args()
	if args.interno:
		return correr_interno(args.interno)

	sys.path.insert(0, str(RAIZ))
	todas = unidades()
	if not todas:
		print(f"No hay pruebas en {CARPETA}: un verde sin pruebas no sirve.")
		return 1
	grupos = {i: g for i, g in enumerate(repartir(todas, max(1, min(args.procesos, len(todas)))), start=1)}
	for numero, lista in grupos.items():
		print(f"Grupo {numero} (~{sum(tiempo(u) for u in lista):.0f} s): {', '.join(lista) or '(vacío)'}")
	if args.listar:
		ids = [i for lista in grupos.values() for u in lista for i in ids_de(u)]
		print("\n".join(ids))
		print(f"{len(ids)} pruebas en {len(todas)} unidades")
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
	print("\nResumen por unidad (módulo, clase o prueba):")
	for numero, unidad, estado, segundos, detalle in sorted(filas, key=lambda f: f[1]):
		print(f"  {unidad}  {estado}  {float(segundos):.1f} s  (g{numero}; {detalle})")
	malos = [f for f in filas if f[2] != "OK"]
	pruebas = sum(int(f[4].split()[0]) for f in filas if f[4].split()[0].isdigit())
	print(f"\nTotal: {time.monotonic() - inicio:.0f} s · {pruebas} pruebas, {len(filas) - len(malos)} unidades OK, {len(malos)} con fallas")
	if not pruebas:
		print("No corrió ninguna prueba: un verde sin pruebas no sirve.")
		return 1
	return 1 if malos else 0


if __name__ == "__main__":
	sys.exit(main())
