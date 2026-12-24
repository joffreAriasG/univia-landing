"""Corre las pruebas en navegador (`tests/navegador/test_*.py`) en varios procesos a la vez (#97, #104).

Uso (desde la raíz del repo, con el Python que tenga Playwright):
	python scripts/pruebas_navegador.py                  # todos los grupos, uno por proceso, en paralelo
	python scripts/pruebas_navegador.py --procesos 2     # menos procesos (PC con poca CPU)
	python scripts/pruebas_navegador.py --grupo 2/5      # solo el grupo 2 de 5 (lo usa la CI, un job por grupo)
	python scripts/pruebas_navegador.py --listar         # muestra cómo quedan los grupos, sin correr nada
	python scripts/pruebas_navegador.py --cambios        # solo los módulos afectados por lo que cambió desde origin/main
	python scripts/pruebas_navegador.py --cambios HEAD~1 # ... o desde otra referencia

Reparte los módulos en N grupos equilibrados por tiempo (tabla `TIEMPOS`, medida en la CI; un módulo nuevo vale
`POR_DEFECTO`). Los módulos muy largos se parten por prueba (`PARTIR`). Las pruebas que miden saltos de diseño
(`AISLADOS`: `test_planes_sin_saltos`, con CPU ×4 y 4G simuladas, y el CLS de `test_agenda_aviso`) van solas en el
grupo 1 para que las demás pruebas no compartan su proceso. Cada grupo es un proceso
de Python con un solo Chromium y un solo servidor (servidor.py). Las pruebas son las mismas que corre
`python -m unittest discover -s tests/navegador -t .`; solo cambia cómo se reparten.

`--cambios [ref]` (#104, para trabajar en local; la CI siempre corre todo): junta `git diff --name-only ref...HEAD`
con lo que no tiene commit (incluso archivos nuevos) y elige los módulos con la tabla `AFECTA` (ver allí la regla).

Con `--grupo` (la CI) una prueba saltada cuenta como falla (`saltada en la CI: <motivo>`): si falta Playwright, las
pruebas se saltan con SkipTest y el runner daría verde sin probar nada (H-114). Sin `--grupo`, los saltos siguen como hoy.

Imprime un resumen por unidad (OK, FAILED o ERROR y segundos) y sale con código 1 si algo falla.
"""

import argparse
import concurrent.futures
import fnmatch
import importlib
import os
import re
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = RAIZ / "tests" / "navegador"
PAQUETE = "tests.navegador"

# Segundos por módulo (o por prueba, si el módulo se parte) medidos en la CI: mediana de 4 corridas de «Verificar sitio»
# del 2026-12-02 (runs 46966169547, 46967866219, 46968368702 y 46968922301). Solo sirven para repartir: si se
# desactualizan, los grupos quedan algo desparejos, nada más. Para rehacerla: `gh run view <run> --log` y el resumen
# por módulo que imprime cada grupo.
TIEMPOS = {
	"test_agenda_aviso": 10.1,
	"test_agenda_aviso_accesible": 1.2,
	"test_agenda_tu_demo": 0.1,
	"test_caminos_alternos": 7.4,
	"test_color_redes": 20.0,  # [H-RED-3] estimado en local; reemplazar por la mediana de la CI al rehacer la tabla
	"test_contenido_lead": 5.5,
	"test_correcciones_top10": 3.9,
	"test_cu3_cu5": 10.8,
	"test_demo_movil": 3.0,
	"test_diseno_top10": 4.0,
	"test_errores_accesibles": 31.6,
	"test_flotante_y_asterisco.TestEscritorio.test_fila_de_activacion_lleva_un_asterisco": 0.1,
	"test_flotante_y_asterisco.TestEscritorio.test_flotante_en_escritorio": 43.6,
	"test_flotante_y_asterisco.TestMovil.test_asterisco_de_la_tabla_sigue_a_la_vista_al_deslizar": 0.2,
	"test_flotante_y_asterisco.TestMovil.test_flotante_al_abrir_menu_o_pregunta": 4.0,
	"test_flotante_y_asterisco.TestMovil.test_flotante_al_cerrar_menu_con_escape": 3.1,
	"test_flotante_y_asterisco.TestMovil.test_flotante_no_tapa_controles_y_se_sigue_viendo": 63.9,
	"test_flotante_y_asterisco.TestMovil.test_flotante_visible_sobre_portadas_y_videos": 22.2,
	"test_flotante_y_asterisco.TestSaltoEscritorio.test_asterisco_de_la_tabla_muestra_nota_y_fila": 0.6,
	"test_flotante_y_asterisco.TestSaltoMovil.test_asterisco_de_la_tabla_muestra_nota_y_fila": 0.6,
	"test_fuentes": 1.9,
	"test_h161_contacto_sin_javascript": 22.0,  # [H-161] estimado en local; reemplazar por la mediana de la CI al rehacer la tabla
	"test_h163_contraste_smart_movil": 6.0,  # [H-163] estimado en local; reemplazar por la mediana de la CI al rehacer la tabla
	"test_h167_portada_en_articulos": 30.0,  # [H-167] estimado en local; reemplazar por la mediana de la CI al rehacer la tabla
	"test_h170_flotante_y_minutos": 12.0,  # [H-170] estimado en local; reemplazar por la mediana de la CI al rehacer la tabla
	"test_h173_foco_flotante": 8.0,  # [H-173] estimado en local; reemplazar por la mediana de la CI al rehacer la tabla
	"test_h175_foco_flotante_escondido": 10.0,  # [H-175] estimado en local; reemplazar por la mediana de la CI al rehacer la tabla
	"test_iconos_redes": 4.0,  # [H-RED-2] estimado en local; reemplazar por la mediana de la CI al rehacer la tabla
	"test_medicion": 6.8,
	"test_pix": 5.0,
	"test_pendientes_diseno": 36.0,
	"test_pestana_nueva": 1.8,
	"test_redes_en_el_pie": 3.0,
	"test_planes": 0.6,
	"test_planes_activacion": 2.5,
	"test_planes_anual_ahorro": 0.3,
	"test_planes_encabezado": 0.3,
	"test_planes_modulos": 0.5,
	"test_planes_precio_visible": 0.1,
	"test_planes_selector_anual": 0.6,
	"test_planes_selector_una_linea": 0.9,
	"test_planes_sin_saltos": 35.5,
	"test_planes_tarjeta_v4": 1.6,
	"test_planes_usuarios": 0.6,
	"test_validacion_y_bots": 12.2,
	"test_whatsapp": 2.5,
	"test_whatsapp_blog": 3.3,
	"test_whatsapp_sin_js": 3.0,  # [H-108] estimado en local; reemplazar por la mediana de la CI al rehacer la tabla
	"test_vis_navegador": 3.0,  # [H-VIS] estimado en local; reemplazar por la mediana de la CI al rehacer la tabla
}
POR_DEFECTO = 5  # s; pruebas cortas (las unidades sin tiempo en la tabla, p. ej. un módulo nuevo)
# Miden saltos de diseño (layout-shift; sin_saltos con CPU ×4 y 4G): van juntos y solos en el grupo 1, sin otras pruebas
# en su proceso. En la CI cada grupo es una máquina aparte; en local, si fallan por carga, usa menos --procesos.
AISLADOS = ("test_planes_sin_saltos", "test_agenda_aviso")
PARTIR = ("test_flotante_y_asterisco",)  # se reparten por prueba (módulo.Clase.prueba), no por módulo

MARCA = "##PRUEBAS_NAVEGADOR"  # línea que el proceso de cada grupo imprime por unidad, para el resumen

# ── --cambios (#104): qué módulos corren según los archivos cambiados ───────────────────────────────────────────────
# Regla: cada archivo cambiado se busca en `AFECTA`, de arriba abajo, y vale la PRIMERA entrada cuyo patrón coincide
# (fnmatch: `*` cruza carpetas). Esa entrada dice qué módulos corre:
#   · un archivo que carga una sola página (su index.html, su CSS o su JS) → los módulos que abren esa página;
#   · el JS de una función (agenda, flotante, origen, cookies) → los que prueban esa función más los que revisan la
#     página entera (`PAGINA_ENTERA`: saltos al cargar, flotante sobre controles, pendientes de diseño);
#   · `TODO` (servidor.py, erp_simulado.py, sitio.py, este runner) → todos, porque todas las pruebas dependen de ellos;
#   · `NINGUNO` → archivos que el navegador no carga (documentación, CI, pruebas estáticas, otros scripts).
# Un `tests/navegador/test_*.py` cambiado corre siempre, junto con los módulos que lo importan.
# Un archivo que no está en la tabla corre TODO (seguro por defecto). La CI no usa esto: corre todo siempre.
TODO = frozenset({"*"})
NINGUNO = frozenset()
# Qué módulos abren cada página (si cambia algo que solo carga esa página, se corren estos).
ABREN_INICIO = frozenset({
	"test_agenda_aviso", "test_agenda_aviso_accesible", "test_correcciones_top10", "test_demo_movil", "test_diseno_top10",
	"test_errores_accesibles", "test_flotante_y_asterisco", "test_fuentes", "test_med2_compartir_planes_faq", "test_medicion", "test_pix", "test_nosotros", "test_origen_desde_el_blog",
	"test_pendientes_diseno", "test_pestana_nueva", "test_color_redes", "test_iconos_redes", "test_redes_en_el_pie", "test_planes_activacion", "test_planes_modulos", "test_planes_selector_anual",
	"test_planes_selector_una_linea", "test_planes_sin_saltos", "test_planes_tarjeta_v4", "test_planes_usuarios",
	"test_vis_navegador", "test_whatsapp", "test_whatsapp_sin_js", "test_h156_planes_sin_javascript", "test_h161_contacto_sin_javascript",
	"test_h163_contraste_smart_movil", "test_h175_foco_flotante_escondido",
})
ABREN_PLANES = frozenset({
	"test_agenda_aviso", "test_caminos_alternos", "test_contenido_lead", "test_cu3_cu5", "test_demo_movil",
	"test_diseno_top10", "test_errores_accesibles", "test_flotante_y_asterisco", "test_fuentes", "test_med2_compartir_planes_faq",
	"test_medicion", "test_nosotros", "test_origen_desde_el_blog", "test_pendientes_diseno", "test_pestana_nueva", "test_color_redes", "test_iconos_redes", "test_redes_en_el_pie", "test_planes",
	"test_planes_activacion", "test_planes_anual_ahorro",
	"test_planes_encabezado", "test_planes_modulos", "test_planes_precio_visible", "test_planes_selector_anual",
	"test_planes_selector_una_linea", "test_planes_sin_saltos", "test_planes_tarjeta_v4", "test_planes_usuarios",
	"test_validacion_y_bots", "test_vis_navegador", "test_whatsapp", "test_whatsapp_sin_js", "test_h156_planes_sin_javascript", "test_h161_contacto_sin_javascript",
	"test_h163_contraste_smart_movil",
	"test_h170_flotante_y_minutos", "test_h173_foco_flotante", "test_h175_foco_flotante_escondido",
})
ABREN_PLATAFORMA = frozenset({
	"test_agenda_aviso", "test_agenda_tu_demo", "test_demo_movil", "test_diseno_top10", "test_errores_accesibles",
	"test_flotante_y_asterisco", "test_nosotros", "test_pendientes_diseno", "test_pestana_nueva", "test_color_redes", "test_iconos_redes", "test_redes_en_el_pie", "test_whatsapp",
	"test_whatsapp_sin_js", "test_h161_contacto_sin_javascript",
})
ABREN_BLOG = frozenset({  # /blog/ (índice)
	"test_correcciones_top10", "test_diseno_top10", "test_flotante_y_asterisco", "test_pestana_nueva", "test_color_redes", "test_iconos_redes", "test_redes_en_el_pie", "test_whatsapp",
	"test_whatsapp_blog", "test_origen_desde_el_blog", "test_h161_contacto_sin_javascript",
})
ABREN_ARTICULOS = frozenset({  # /blog/<artículo>/
	"test_correcciones_top10", "test_diseno_top10", "test_flotante_y_asterisco", "test_fuentes", "test_medicion",
	"test_nosotros", "test_origen_desde_el_blog", "test_pestana_nueva", "test_color_redes", "test_iconos_redes", "test_redes_en_el_pie", "test_whatsapp", "test_whatsapp_blog", "test_h161_contacto_sin_javascript",
	"test_h167_portada_en_articulos", "test_h170_flotante_y_minutos", "test_h173_foco_flotante", "test_h175_foco_flotante_escondido",
})
ABREN_NOSOTROS = frozenset({  # /nosotros/ (H-NOS)
	"test_agenda_aviso", "test_demo_movil", "test_diseno_top10", "test_nosotros", "test_origen_desde_el_blog", "test_pestana_nueva", "test_color_redes", "test_iconos_redes", "test_redes_en_el_pie", "test_whatsapp",
	"test_whatsapp_sin_js", "test_h161_contacto_sin_javascript",
})
ABREN_POLITICA = frozenset({"test_pestana_nueva"})  # recorre las 13 páginas del sitio
ABREN_LANDING = ABREN_INICIO | ABREN_PLANES | ABREN_PLATAFORMA | ABREN_NOSOTROS  # las cuatro páginas con landing.js, agenda.js y landing.css
# Revisan la página entera, así que cualquier JS que pinte algo en ella les puede afectar.
PAGINA_ENTERA = frozenset({"test_planes_sin_saltos", "test_flotante_y_asterisco", "test_pendientes_diseno", "test_nosotros"})
PRUEBAN_AGENDA = frozenset({
	"test_agenda_aviso", "test_agenda_aviso_accesible", "test_agenda_tu_demo", "test_caminos_alternos",
	"test_contenido_lead", "test_correcciones_top10", "test_cu3_cu5", "test_demo_movil", "test_diseno_top10",
	"test_errores_accesibles", "test_fuentes", "test_medicion", "test_pestana_nueva", "test_validacion_y_bots",
})
PRUEBAN_FLOTANTE = frozenset({
	"test_flotante_y_asterisco", "test_pendientes_diseno", "test_pestana_nueva", "test_whatsapp", "test_whatsapp_blog",
})
PRUEBAN_ORIGEN = frozenset({
	"test_agenda_aviso", "test_caminos_alternos", "test_contenido_lead", "test_cu3_cu5", "test_medicion", "test_whatsapp",
	"test_whatsapp_blog", "test_origen_desde_el_blog",
})
PRUEBAN_COOKIES = frozenset({
	"test_caminos_alternos", "test_contenido_lead", "test_cu3_cu5", "test_errores_accesibles", "test_fuentes",
	"test_medicion", "test_pix", "test_validacion_y_bots",
})
AFECTA = (  # (patrones, módulos, por qué); vale la primera entrada que coincide
	(("tests/navegador/servidor.py", "tests/navegador/erp_simulado.py", "tests/navegador/__init__.py",
	  "tests/__init__.py", "tests/estaticas/__init__.py", "tests/estaticas/sitio.py", "scripts/pruebas_navegador.py"),
	 TODO, "base de todas las pruebas en navegador"),
	((".github/workflows/verificar.yml",), TODO, "fija la versión de Playwright y el entorno de la CI"),
	(("index.html",), ABREN_INICIO, "página de inicio"),
	(("planes/*",), ABREN_PLANES, "página de planes"),
	(("plataforma/*",), ABREN_PLATAFORMA, "página de plataforma"),
	(("nosotros/*",), ABREN_NOSOTROS, "página Nosotros"),
	(("blog/index.html",), ABREN_BLOG, "índice del blog"),
	(("blog/*",), ABREN_ARTICULOS, "artículo del blog"),
	(("politica-de-datos/*",), ABREN_POLITICA | {"test_origen_desde_el_blog", "test_h161_contacto_sin_javascript"}, "política de datos (carga origen.js)"),
	(("assets/js/landing.js", "assets/css/landing.css"), ABREN_LANDING, "inicio, planes, plataforma y nosotros"),
	(("assets/js/agenda.js",), PRUEBAN_AGENDA | PAGINA_ENTERA, "agenda de la demo"),
	(("assets/js/wa-flotante.js",), PRUEBAN_FLOTANTE | PAGINA_ENTERA, "botón flotante de WhatsApp"),
	(("assets/js/origen.js",), PRUEBAN_ORIGEN | PAGINA_ENTERA | {"test_pestana_nueva"}, "origen del lead (UTM)"),
	(("seguimiento.js",), ABREN_LANDING | ABREN_BLOG | ABREN_ARTICULOS | ABREN_POLITICA,
	 "aviso de cookies fijo (.ck-aviso) en las 13 páginas"),
	(("assets/js/menu.js", "assets/css/politica.css"), ABREN_POLITICA, "solo la política de datos"),
	(("assets/js/blog.js", "assets/css/blog-indice.css"), ABREN_BLOG, "índice del blog"),
	(("assets/js/articulo.js", "assets/css/articulo.css"), ABREN_ARTICULOS, "artículos del blog"),
	(("assets/css/blog.css",), ABREN_BLOG | ABREN_ARTICULOS | ABREN_POLITICA, "blog y política de datos"),
	(("*.md", "CNAME", ".nojekyll", ".gitignore", ".gitattributes", ".github/*", ".claude/*", "scripts/*",
	  "tests/estaticas/*"), NINGUNO, "el navegador no lo carga"),
)
# Formas de importar otro módulo de prueba que se reconocen (una prueba estática falla si aparece otra):
#   from tests.navegador.test_x import ... · from tests.navegador import test_x, test_y as z · import tests.navegador.test_x
IMPORT_NAVEGADOR = re.compile(r"^\s*(?:from|import)\s+tests\.navegador\b.*$", re.M)


def modulos_importados(texto: str) -> set[str]:
	"""Módulos `test_*` de tests/navegador que importa `texto` (solo las formas de arriba)."""
	salida = set()
	for linea in IMPORT_NAVEGADOR.findall(texto):
		linea = linea.split("#")[0].strip()
		if m := re.fullmatch(r"from tests\.navegador\.(test_\w+) import .+", linea):
			salida.add(m.group(1))
		elif m := re.fullmatch(r"from tests\.navegador import \(?([\w ,]+?)\)?", linea):
			salida |= {n.split()[0] for n in m.group(1).split(",") if n.strip().startswith("test_")}
		elif m := re.fullmatch(r"import tests\.navegador\.(test_\w+)(?: as \w+)?", linea):
			salida.add(m.group(1))
	return salida


def importadores() -> dict[str, set[str]]:
	"""{módulo: módulos de tests/navegador que lo importan, directa o indirectamente}."""
	directos: dict[str, set[str]] = {}
	for archivo in CARPETA.glob("test_*.py"):
		for importado in modulos_importados(archivo.read_text(encoding="utf-8")):
			directos.setdefault(importado, set()).add(archivo.stem)
	cierre = {}
	for modulo in directos:
		vistos, pendientes = set(), [modulo]
		while pendientes:
			for otro in directos.get(pendientes.pop(), ()):
				if otro not in vistos:
					vistos.add(otro)
					pendientes.append(otro)
		cierre[modulo] = vistos - {modulo}
	return cierre


def afectados(archivo: str, modulos: set[str]) -> tuple[frozenset, str]:
	"""(módulos que corre `archivo`, por qué) según la regla de `AFECTA`. `TODO` significa todos."""
	ruta = archivo.replace("\\", "/")
	if fnmatch.fnmatchcase(ruta, "tests/navegador/test_*.py"):
		modulo = Path(ruta).stem
		quienes = importadores().get(modulo, set())
		if modulo not in modulos:  # borrado: corren los que lo importaban (y fallarán); si nadie, todo
			if not quienes:
				return TODO, "módulo de prueba borrado y nadie lo importa: se corre todo"
			return frozenset(quienes), f"módulo de prueba borrado (lo importan: {', '.join(sorted(quienes))})"
		return frozenset({modulo} | quienes), "módulo de prueba cambiado" + (f" (lo importan: {', '.join(sorted(quienes))})" if quienes else "")
	for patrones, suyos, motivo in AFECTA:
		if any(fnmatch.fnmatchcase(ruta, p) for p in patrones):
			return suyos, motivo
	return TODO, "no está en la tabla AFECTA: se corre todo"


def archivos_cambiados(ref: str) -> list[str]:
	"""`git diff --name-only ref...HEAD` más lo que no tiene commit (preparado, sin preparar y archivos nuevos)."""
	def git(*args: str) -> list[str]:
		hecho = subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")
		if hecho.returncode:
			raise RuntimeError(f"git {' '.join(args)}: {hecho.stderr.strip()}")
		return [l for l in hecho.stdout.splitlines() if l]
	return sorted(set(git("diff", "--name-only", "--no-renames", f"{ref}...HEAD")) | set(git("diff", "--name-only", "--no-renames", "HEAD"))
	              | set(git("ls-files", "--others", "--exclude-standard")))


def elegir_por_cambios(ref: str, todas: list[str]) -> list[str]:
	"""Las unidades de `todas` que tocan los archivos cambiados desde `ref`; imprime qué eligió y por qué."""
	modulos = {u.split(".")[0] for u in todas}
	try:
		cambiados = archivos_cambiados(ref)
	except (OSError, RuntimeError) as e:
		print(f"--cambios: no se pudo leer lo que cambió ({e}). Se corre todo.")
		return todas
	if not cambiados:
		print(f"--cambios: nada cambió desde {ref}.")
		return []
	elegidos, todo = set(), False
	print(f"--cambios desde {ref}: {len(cambiados)} archivo(s)")
	for archivo in cambiados:
		suyos, motivo = afectados(archivo, modulos)
		todo |= suyos == TODO
		elegidos |= set(suyos) & modulos
		cuantos = "TODO" if suyos == TODO else f"{len(suyos)} módulo(s)" if suyos else "ninguno"
		print(f"  {archivo} → {cuantos} ({motivo})")
	if todo:
		print("Se corre todo.")
		return todas
	print(f"Módulos elegidos ({len(elegidos)} de {len(modulos)}): {', '.join(sorted(elegidos)) or '(ninguno)'}")
	return [u for u in todas if u.split(".")[0] in elegidos]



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


def correr_interno(lista: list[str], estricto: bool = False) -> int:
	"""Corre las unidades en este proceso (un Chromium para todas) e imprime una línea `MARCA` por unidad.

	`estricto` (modo CI, H-114): toda prueba saltada, incluida una clase saltada en `setUpClass`, es una falla.
	"""
	sys.path.insert(0, str(RAIZ))
	os.chdir(RAIZ)
	algo_falla = False
	for unidad in lista:
		inicio = time.monotonic()
		try:
			suite = unittest.defaultTestLoader.loadTestsFromName(f"{PAQUETE}.{unidad}")
			resultado = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
			if estricto:
				for prueba, motivo in resultado.skipped:
					print(f"FALLA: {prueba}: saltada en la CI: {motivo}", flush=True)
			if resultado.errors:
				estado = "ERROR"
			elif resultado.failures or resultado.unexpectedSuccesses or (estricto and resultado.skipped):
				estado = "FAILED"
			else:
				estado = "OK"
			detalle = f"{resultado.testsRun} pruebas" + (f", {len(resultado.skipped)} saltadas" if resultado.skipped else "")
		except Exception as e:  # pragma: no cover  (un módulo que no importa)
			estado, detalle = "ERROR", f"{type(e).__name__}: {e}"
		algo_falla |= estado != "OK"
		print(f"{MARCA}\t{unidad}\t{estado}\t{time.monotonic() - inicio:.1f}\t{detalle}", flush=True)
	return 1 if algo_falla else 0


def correr_grupo(numero: int, lista: list[str], tope: float, en_vivo: bool, estricto: bool = False) -> tuple[int, list[tuple], str, float]:
	"""Corre un grupo en su propio proceso. Si pasa de `tope` segundos, lo detiene y lo marca como ERROR.

	`en_vivo`: imprime la salida a medida que llega (con un solo grupo); si no, se guarda y se muestra si algo falla.
	"""
	inicio = time.monotonic()
	entorno = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
	proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), *(["--estricto"] if estricto else []), "--interno", *lista], cwd=RAIZ, env=entorno,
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
	if (vencio.is_set() or proc.returncode) and all(f[1] == "OK" for f in filas):  # p. ej. se cayó al cerrar Chromium
		filas.append(("(grupo)", "ERROR", "0.0", motivo))
	return numero, filas, texto, time.monotonic() - inicio


def main() -> int:
	for f in (sys.stdout, sys.stderr):
		f.reconfigure(errors="replace", encoding="utf-8")
	ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
	ap.add_argument("--procesos", type=int, default=min(4, os.cpu_count() or 1), help="grupos que corren a la vez (por defecto, hasta 4)")
	ap.add_argument("--grupo", help="i/N: corre solo el grupo i de N (1 ≤ i ≤ N)")
	ap.add_argument("--tope", type=float, default=540, help="segundos máximos por grupo antes de detenerlo (por defecto, 540)")
	ap.add_argument("--listar", action="store_true", help="muestra los grupos (y cuántas pruebas hay) y sale")
	ap.add_argument("--cambios", nargs="?", const="origin/main", metavar="REF",
	                help="solo los módulos afectados por lo que cambió desde REF (por defecto, origin/main) y lo que no tiene commit")
	ap.add_argument("--estricto", action="store_true", help=argparse.SUPPRESS)  # lo pasa --grupo al proceso de cada grupo
	ap.add_argument("--interno", nargs="+", help=argparse.SUPPRESS)
	args = ap.parse_args()
	if args.interno:
		return correr_interno(args.interno, args.estricto)

	sys.path.insert(0, str(RAIZ))
	todas = unidades()
	if args.cambios and args.grupo:
		ap.error("--cambios es para local: no se combina con --grupo (la CI corre todo)")
	if args.cambios:
		todas = elegir_por_cambios(args.cambios, todas)
		if not todas:
			print("No hay pruebas en navegador que correr.")
			return 0
	if args.grupo:
		i, n = (int(x) for x in args.grupo.split("/"))
		if not 1 <= i <= n:
			ap.error("--grupo debe ser i/N con 1 ≤ i ≤ N")
	else:
		i, n = None, max(1, args.procesos)
		if args.cambios:
			n = min(n, len(todas))
	if n > len(todas):
		ap.error(f"hay {len(todas)} unidades de prueba: no alcanzan para {n} grupos")
	repartidos = repartir(todas, n)
	if args.cambios:  # con pocas unidades puede sobrar algún grupo (p. ej. solo los AISLADOS): se quitan
		repartidos = [lista for lista in repartidos if lista]
	grupos = {i: repartidos[i - 1]} if i else dict(enumerate(repartidos, start=1))
	vacios = [numero for numero, lista in grupos.items() if not lista]
	if vacios:  # un grupo vacío en la CI pasaría en verde sin probar nada
		print(f"Grupos sin pruebas: {vacios}. Usa menos grupos.")
		return 1

	for numero, lista in grupos.items():
		estimado = sum(TIEMPOS.get(u, POR_DEFECTO) for u in lista)
		print(f"Grupo {numero} (~{estimado:.0f} s): {', '.join(lista) or '(vacío)'}")
	if args.listar:
		cargar = unittest.defaultTestLoader.loadTestsFromName
		cuantas = sum(cargar(f"{PAQUETE}.{u}").countTestCases() for lista in grupos.values() for u in lista)
		print(f"{cuantas} pruebas en {sum(len(l) for l in grupos.values())} unidades")
		return 0
	sys.stdout.flush()

	inicio = time.monotonic()
	filas, fallaron = [], []
	with concurrent.futures.ThreadPoolExecutor(max_workers=len(grupos)) as ejecutor:
		en_vivo = len(grupos) == 1
		trabajos = [ejecutor.submit(correr_grupo, numero, lista, args.tope, en_vivo, bool(args.grupo)) for numero, lista in grupos.items()]
		for trabajo in concurrent.futures.as_completed(trabajos):
			numero, suyas, texto, segundos = trabajo.result()
			print(f"Grupo {numero} terminó en {segundos:.0f} s", flush=True)
			filas += [(numero, *f) for f in suyas]
			if any(f[1] != "OK" for f in suyas):
				fallaron.append((numero, texto))

	for numero, texto in sorted(fallaron):
		if len(grupos) > 1:  # con un solo grupo, la salida ya salió en vivo
			print(f"\n===== Salida del grupo {numero} =====\n{texto.rstrip()}")
	print("\nResumen por unidad (módulo o prueba):")
	for numero, unidad, estado, segundos, detalle in sorted(filas, key=lambda f: f[1]):
		print(f"  {estado:<6} {float(segundos):6.1f} s  g{numero}  {unidad}  ({detalle})")
	malos = [f for f in filas if f[2] != "OK"]
	print(f"\n{len(filas) - len(malos)} OK, {len(malos)} con fallas · {time.monotonic() - inicio:.0f} s en total")
	return 1 if malos else 0


if __name__ == "__main__":
	sys.exit(main())
