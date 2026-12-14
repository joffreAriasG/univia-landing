"""Runner de las pruebas en navegador y su job en la CI (univia-landing#104, fase B de #97).

Sin navegador: revisa la tabla `AFECTA` de `--cambios` (que todo módulo de prueba se pueda elegir y que toda página,
CSS y JS del sitio tenga su entrada) y que `verificar.yml` fije la versión de Playwright en un solo lugar.
"""

import fnmatch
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

RUNNER = sitio.RAIZ / "scripts" / "pruebas_navegador.py"
FLUJO = sitio.RAIZ / ".github" / "workflows" / "verificar.yml"
NAVEGADOR = sitio.RAIZ / "tests" / "navegador"


def _runner():
	spec = importlib.util.spec_from_file_location("pruebas_navegador", RUNNER)
	modulo = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(modulo)
	return modulo


pn = _runner()
MODULOS = {f.stem for f in NAVEGADOR.glob("test_*.py")}


def fuente(modulo: str) -> str:
	return (NAVEGADOR / f"{modulo}.py").read_text(encoding="utf-8")


class TestTablaAfecta(unittest.TestCase):
	def test_todo_modulo_de_prueba_figura_en_alguna_entrada(self):
		con_entrada = set().union(*(suyos for _, suyos, _ in pn.AFECTA if suyos != pn.TODO))
		self.assertEqual(sorted(MODULOS - con_entrada), [], "Agrega estos módulos a una entrada de AFECTA")

	def test_la_tabla_no_nombra_modulos_que_no_existen(self):
		nombrados = set().union(*(suyos for _, suyos, _ in pn.AFECTA if suyos != pn.TODO))
		self.assertEqual(sorted(nombrados - MODULOS), [])

	def test_la_base_de_las_pruebas_corre_todo(self):
		for archivo in ("tests/navegador/servidor.py", "tests/navegador/erp_simulado.py", "tests/estaticas/sitio.py",
		                "scripts/pruebas_navegador.py"):
			with self.subTest(archivo=archivo):
				self.assertEqual(pn.afectados(archivo, MODULOS)[0], pn.TODO)

	def test_lo_que_no_esta_en_la_tabla_corre_todo(self):
		for archivo in ("media/demo-vertical.mp4", "assets/fuentes/space-grotesk-latin.woff2", "otra-pagina/index.html"):
			with self.subTest(archivo=archivo):
				self.assertEqual(pn.afectados(archivo, MODULOS)[0], pn.TODO)

	def test_cada_pagina_css_y_js_del_sitio_tiene_su_entrada(self):
		"""Ningún archivo que carga el navegador cae en «todo» por olvido, ni en «ninguno»."""
		archivos = [p.relative_to(sitio.RAIZ).as_posix() for p in sitio.paginas()]
		archivos += [p.relative_to(sitio.RAIZ).as_posix() for p in sitio.RAIZ.glob("assets/*/*") if p.suffix in (".js", ".css")]
		archivos.append("seguimiento.js")
		for archivo in archivos:
			with self.subTest(archivo=archivo):
				suyos, _ = pn.afectados(archivo, MODULOS)
				self.assertNotEqual(suyos, pn.TODO)
				self.assertTrue(suyos)

	def test_quien_abre_cada_pagina(self):
		"""Los conjuntos ABREN_* coinciden con los módulos que nombran esa página (test_pestana_nueva recorre todas)."""
		marcas = {
			"ABREN_INICIO": re.compile(r'"/(\?[^"]*)?"'),
			"ABREN_PLANES": re.compile(r"/planes/"),
			"ABREN_PLATAFORMA": re.compile(r"/plataforma/"),
			"ABREN_BLOG": re.compile(r'"/blog/"'),
			"ABREN_ARTICULOS": re.compile(r"/blog/[a-z]"),
			"ABREN_NOSOTROS": re.compile(r"/nosotros/"),  # [H-NOS] criterio 24
		}
		for nombre, marca in marcas.items():
			with self.subTest(conjunto=nombre):
				la_nombran = {m for m in MODULOS if marca.search(fuente(m))} | {"test_pestana_nueva"}
				self.assertEqual(sorted(getattr(pn, nombre, frozenset())), sorted(la_nombran))

	def test_ejemplos(self):
		agenda, _ = pn.afectados("assets/js/agenda.js", MODULOS)
		self.assertIn("test_agenda_aviso", agenda)
		self.assertIn("test_planes_sin_saltos", agenda)  # revisa la página entera
		self.assertNotIn("test_planes_precio_visible", agenda)
		articulo, _ = pn.afectados("blog/que-es-el-ats/index.html", MODULOS)
		self.assertEqual(articulo, pn.ABREN_ARTICULOS)
		self.assertEqual(pn.afectados("blog/index.html", MODULOS)[0], pn.ABREN_BLOG)
		self.assertEqual(pn.afectados("README.md", MODULOS)[0], pn.NINGUNO)
		self.assertEqual(pn.afectados("tests\\navegador\\servidor.py", MODULOS)[0], pn.TODO)  # rutas de Windows

	def test_un_modulo_de_prueba_cambiado_corre_con_los_que_lo_importan(self):
		suyos, _ = pn.afectados("tests/navegador/test_agenda_aviso.py", MODULOS)
		self.assertIn("test_agenda_aviso", suyos)
		self.assertIn("test_pestana_nueva", suyos)  # importa PruebaDeAgenda
		self.assertEqual(pn.afectados("tests/navegador/test_planes.py", MODULOS)[0], {"test_planes"})

	def test_un_modulo_de_prueba_borrado_corre_sus_importadores_o_todo(self):
		sin_el = MODULOS - {"test_whatsapp"}
		suyos, _ = pn.afectados("tests/navegador/test_whatsapp.py", sin_el)
		self.assertIn("test_whatsapp_blog", suyos)
		self.assertEqual(pn.afectados("tests/navegador/test_planes.py", MODULOS - {"test_planes"})[0], pn.TODO)

	def test_el_flujo_de_la_ci_corre_todo_y_el_resto_de_github_nada(self):
		self.assertEqual(pn.afectados(".github/workflows/verificar.yml", MODULOS)[0], pn.TODO)
		self.assertEqual(pn.afectados(".github/dependabot.yml", MODULOS)[0], pn.NINGUNO)


class TestImportsEntrePruebas(unittest.TestCase):
	def test_formas_reconocidas(self):
		texto = """from tests.navegador.test_a import X
from tests.navegador import test_b, test_c as c, servidor
import tests.navegador.test_d
import tests.navegador.test_e as e
from tests.navegador.servidor import PruebaEnNavegador
"""
		self.assertEqual(pn.modulos_importados(texto), {"test_a", "test_b", "test_c", "test_d", "test_e"})

	def test_ningun_modulo_importa_otro_de_una_forma_no_reconocida(self):
		"""Si aparece otra forma de import (p. ej. entre paréntesis en varias líneas), amplía `modulos_importados`."""
		base = re.compile(r"\s*from tests\.navegador\.(servidor|erp_simulado) import [\w ,]+")
		for modulo in sorted(MODULOS):
			for linea in pn.IMPORT_NAVEGADOR.findall(fuente(modulo)):
				with self.subTest(modulo=modulo, linea=linea.strip()):
					self.assertTrue(base.fullmatch(linea) or pn.modulos_importados(linea), "forma de import no reconocida")


class TestAssetsSegunLosHtml(unittest.TestCase):
	"""Deriva de los <script src> y <link href> reales qué páginas cargan cada JS/CSS del sitio y exige que su entrada
	en AFECTA cubra cada una de esas páginas con los módulos que la revisan entera (PAGINA_ENTERA que la abren; si
	ninguno la abre, todos los que la abren)."""

	ASSET = re.compile(r'(?:src|href)="((?:\.\./)*(?:assets/(?:js|css)/[\w.-]+|seguimiento\.js))(?:\?[^"]*)?"')

	@staticmethod
	def abren(pagina: str) -> frozenset:
		for patron, conjunto in (("index.html", pn.ABREN_INICIO), ("planes/*", pn.ABREN_PLANES),
		                         ("plataforma/*", pn.ABREN_PLATAFORMA), ("blog/index.html", pn.ABREN_BLOG),
		                         ("blog/*", pn.ABREN_ARTICULOS), ("politica-de-datos/*", pn.ABREN_POLITICA),
		                         ("nosotros/*", getattr(pn, "ABREN_NOSOTROS", None))):  # [H-NOS] criterio 24
			if fnmatch.fnmatchcase(pagina, patron):
				if conjunto is None:
					raise AssertionError("[H-NOS] scripts/pruebas_navegador.py no define ABREN_NOSOTROS (los módulos que abren /nosotros/)")
				return conjunto
		raise AssertionError(f"Página sin familia en esta prueba: {pagina}")

	def test_cada_asset_cubre_las_paginas_que_lo_cargan(self):
		paginas = [p.relative_to(sitio.RAIZ).as_posix() for p in sitio.paginas()]
		self.assertEqual(len(paginas), 13)  # [H-NOS] 12 + /nosotros/
		revisados = 0
		for pagina in paginas:
			abren = self.abren(pagina)
			requeridos = (abren & pn.PAGINA_ENTERA) or abren
			for ruta in self.ASSET.findall((sitio.RAIZ / pagina).read_text(encoding="utf-8")):
				asset = ruta.replace("../", "")
				suyos, _ = pn.afectados(asset, MODULOS)
				revisados += 1
				if suyos == pn.TODO:
					continue
				with self.subTest(asset=asset, pagina=pagina):
					self.assertEqual(sorted(requeridos - suyos), [], f"{asset} se carga en {pagina}")
		self.assertGreater(revisados, 40)

	def test_seguimiento_cubre_las_13_paginas(self):
		suyos, _ = pn.afectados("seguimiento.js", MODULOS)
		for conjunto in (pn.ABREN_LANDING, pn.ABREN_BLOG, pn.ABREN_ARTICULOS, pn.ABREN_POLITICA):
			self.assertLessEqual(conjunto, suyos)


# RN-7 · H-NOS criterio 24 · la tabla AFECTA conoce la página nueva
class TestNosotrosEnAfecta(unittest.TestCase):
	# Módulos de tests/navegador que abren /nosotros/ (los escribe la prueba roja de H-NOS): ninguno puede faltar
	ABREN = {"test_nosotros", "test_agenda_aviso", "test_demo_movil", "test_diseno_top10", "test_pestana_nueva", "test_whatsapp", "test_whatsapp_sin_js"}

	def test_hay_una_entrada_nosotros_en_afecta(self):
		self.assertTrue(
			any(fnmatch.fnmatchcase("nosotros/index.html", p) for patrones, _, _ in pn.AFECTA for p in patrones),
			"AFECTA no tiene la entrada `nosotros/*`",
		)

	def test_cambiar_nosotros_corre_los_modulos_que_abren_la_pagina_y_no_todo(self):
		suyos, _ = pn.afectados("nosotros/index.html", MODULOS)
		self.assertNotEqual(suyos, pn.TODO, "Un cambio en nosotros/ corre TODO: falta su entrada en AFECTA")
		self.assertEqual(sorted(self.ABREN - suyos), [], "nosotros/ no corre estos módulos que abren la página")
		self.assertEqual(sorted(self.ABREN - MODULOS), [], "Faltan módulos de prueba de /nosotros/")

	def test_landing_js_landing_css_y_seguimiento_incluyen_los_modulos_de_nosotros(self):
		for archivo in ("assets/js/landing.js", "assets/css/landing.css", "seguimiento.js"):
			with self.subTest(archivo=archivo):
				suyos, _ = pn.afectados(archivo, MODULOS)
				if suyos != pn.TODO:
					self.assertEqual(sorted(self.ABREN - suyos), [], f"{archivo} no corre los módulos de /nosotros/")


class TestOrigenEnAfecta(unittest.TestCase):
	# [H-ORIG] criterio 11 · sin escenario · el módulo nuevo se corre cuando cambia lo que guarda o muestra el origen
	MODULO = "test_origen_desde_el_blog"

	def test_el_modulo_existe(self):
		self.assertIn(self.MODULO, MODULOS)

	def test_cambiar_origen_js_corre_el_modulo(self):
		suyos, _ = pn.afectados("assets/js/origen.js", MODULOS)
		self.assertIn(self.MODULO, suyos)

	def test_cambiar_la_politica_o_el_blog_corre_el_modulo(self):
		for archivo in ("politica-de-datos/index.html", "blog/index.html", "blog/excel-o-erp/index.html", "blog/que-es-el-ats/index.html"):
			with self.subTest(archivo=archivo):
				suyos, _ = pn.afectados(archivo, MODULOS)
				self.assertIn(self.MODULO, suyos)

	def test_cambiar_landing_js_corre_el_modulo(self):  # lee el origen para armar el lead
		suyos, _ = pn.afectados("assets/js/landing.js", MODULOS)
		self.assertIn(self.MODULO, suyos)


class TestTiempos(unittest.TestCase):
	def test_los_tiempos_son_de_modulos_que_existen(self):
		self.assertEqual(sorted({u.split(".")[0] for u in pn.TIEMPOS} - MODULOS), [])

	def test_los_aislados_existen(self):
		self.assertEqual(sorted(set(pn.AISLADOS) - MODULOS), [])


class TestJobNavegador(unittest.TestCase):
	texto = FLUJO.read_text(encoding="utf-8")

	def test_version_de_playwright_fija_en_un_solo_lugar(self):
		versiones = re.findall(r'^\s+playwright: \["(\d+\.\d+\.\d+)"\]', self.texto, re.M)
		self.assertEqual(len(versiones), 1, "matrix.playwright con una sola versión exacta (x.y.z)")
		# H-112: la imagen se define una vez (env IMAGEN del job) y sale de matrix.playwright
		self.assertIn("IMAGEN: mcr.microsoft.com/playwright/python:v${{ matrix.playwright }}-noble", _job_navegador())
		self.assertEqual(self.texto.count("mcr.microsoft.com/"), 1, "la imagen se escribe una sola vez")
		self.assertEqual(self.texto.count('"playwright==${{ matrix.playwright }}"'), 2, "contenedor y respaldo")
		self.assertEqual(re.findall(r"playwright==(?!\$\{\{ matrix\.playwright \}\})", self.texto), [])
		self.assertEqual(re.findall(r"playwright[=@:]v?\d", self.texto), [], "ninguna otra versión escrita a mano")

	def test_grupos_de_la_matriz_coinciden_con_el_runner(self):
		grupos = re.search(r"^\s+grupo: \[([\d, ]+)\]", self.texto, re.M).group(1)
		n = len(grupos.split(","))
		self.assertEqual([int(g) for g in grupos.split(",")], list(range(1, n + 1)))
		self.assertIn(f"name: navegador (${{{{ matrix.grupo }}}}/{n})", self.texto)
		self.assertIn(f"--grupo ${{{{ matrix.grupo }}}}/{n}", self.texto)

	def test_el_check_requerido_se_sigue_llamando_verificar(self):
		self.assertRegex(self.texto, r"(?m)^  verificar:\n    needs: \[sitio, navegador\]\n    if: always\(\)")


def _job_navegador() -> str:
	"""El bloque del job `navegador` de verificar.yml, sin las líneas de comentario."""
	texto = FLUJO.read_text(encoding="utf-8")
	bloque = re.search(r"(?ms)^  navegador:\n(.*?)(?=^  \w[\w-]*:\n|\Z)", texto).group(1)
	return "".join(linea for linea in bloque.splitlines(keepends=True) if not linea.lstrip().startswith("#"))


def _pasos() -> list[str]:
	"""Cada paso del job `navegador`, como texto."""
	return re.split(r"(?m)^      - ", _job_navegador().split("    steps:\n", 1)[1])[1:]


class TestBajadaDeLaImagen(unittest.TestCase):
	"""H-112: el job corre en el runner; la imagen se baja con tope y reintentos y hay un respaldo sin Docker."""

	IMAGEN_OK = "if: steps.imagen.outcome == 'success'"
	SIN_IMAGEN = "if: steps.imagen.outcome == 'failure'"

	def paso(self, marca: str, condicion: str = "") -> str:
		hallados = [p for p in _pasos() if marca in p and condicion in p]
		self.assertEqual(len(hallados), 1, f"un solo paso con «{marca}» {condicion}")
		return hallados[0]

	def test_el_job_no_usa_container(self):
		job = _job_navegador()
		self.assertNotRegex(job, r"(?m)^    (container|services):")
		self.assertRegex(job, r"(?m)^    runs-on: ubuntu-latest$")

	def test_un_paso_baja_la_imagen_con_90_s_y_3_intentos(self):
		paso = self.paso("scripts/bajar_imagen.py")
		self.assertRegex(paso, r"(?m)^\s+id: imagen$")
		self.assertIn('--imagen "$IMAGEN"', paso)
		self.assertRegex(paso, r"--intentos 3\b")
		self.assertRegex(paso, r"--tope 90\b")
		self.assertNotIn("--comando-pull", paso)
		self.assertNotIn("docker pull", _job_navegador(), "el pull solo lo hace el script, con su tope")

	def test_solo_la_bajada_puede_fallar_sin_tumbar_el_job(self):
		self.assertRegex(self.paso("scripts/bajar_imagen.py"), r"(?m)^\s+continue-on-error: true$")
		self.assertEqual(_job_navegador().count("continue-on-error"), 1, "una prueba roja sigue poniendo el job en rojo")

	def test_con_la_imagen_las_pruebas_corren_con_docker_run(self):
		paso = self.paso("docker run", self.IMAGEN_OK)
		for trozo in ("--rm", "--ipc=host", '"$IMAGEN"', "$GITHUB_WORKSPACE:", '"playwright==${{ matrix.playwright }}"',
		              "scripts/pruebas_navegador.py --grupo ${{ matrix.grupo }}/5"):
			self.assertIn(trozo, paso)
		self.assertRegex(paso, r"(\s-w|--workdir)[ =]")
		self.assertNotRegex(paso, r"\s(-u|--user)[ =]", "como root, igual que con container:")

	def test_con_la_imagen_una_instalacion_fallida_no_deja_verde_sin_pruebas(self):
		# Revisor de H-112, advertencia 1: si pip falla, las pruebas se saltan (SkipTest) y el runner da OK.
		# El `&&` corta antes; un `;`, `||` o `|| true` dejaría el job en verde sin haber probado nada.
		comando = self.paso("docker run", self.IMAGEN_OK).split("bash -c", 1)[1]
		self.assertRegex(comando, r'"playwright==\$\{\{ matrix\.playwright \}\}"\s*&&\s*python3 scripts/pruebas_navegador\.py')
		self.assertNotIn("||", comando)
		self.assertNotIn(";", comando)

	def test_el_respaldo_escribe_en_el_resumen_solo_si_el_script_no_lo_hizo(self):
		# H-114, criterio 2: GITHUB_STEP_SUMMARY es un archivo por paso, así que un `grep` nunca ve lo que escribió el
		# script en el suyo. Lo que sí cruza de paso es su salida `via`: vacía = se cayó antes de escribirla.
		job = _job_navegador().replace("\\\n", " ")
		self.assertNotRegex(job, r"grep[^\n]*GITHUB_STEP_SUMMARY")
		escribe = re.compile(r'echo "Playwright por la vía: respaldo"\s*>>\s*"?\$\{?GITHUB_STEP_SUMMARY\}?"?')
		self.assertEqual(job.count("Playwright por la vía: respaldo"), 1, "una sola escritura en el job")
		paso = self.paso("Playwright por la vía: respaldo", self.SIN_IMAGEN)
		linea = next(l.strip() for l in paso.splitlines() if "Playwright por la vía: respaldo" in l)
		self.assertRegex(linea, escribe)
		# Se acepta la condición en la propia línea ([ -z … ] && · [ -n … ] ||) o en el `if:` del paso.
		via = r'"\$\{\{ steps\.imagen\.outputs\.via \}\}"'
		en_la_linea = re.match(rf"(\[ -z {via} \] &&|\[ -n {via} \] \|\|)\s*echo ", linea)
		en_el_if = re.search(r"(?m)^\s*if: steps\.imagen\.outcome == 'failure' && steps\.imagen\.outputs\.via == ''$", paso)
		self.assertTrue(en_la_linea or en_el_if, f"falta condicionar a steps.imagen.outputs.via vacío: {linea}")

	def test_el_checkout_del_navegador_no_guarda_el_token(self):
		# Revisor de H-112, advertencia 3: el workspace se monta en Docker; sin token en .git/config.
		self.assertRegex(_job_navegador(), r"uses: actions/checkout@v4\s+with:\s+persist-credentials: false")

	def test_el_respaldo_instala_en_un_venv_con_tope_de_7_min(self):
		paso = self.paso("--with-deps", self.SIN_IMAGEN)
		self.assertRegex(paso, r"(?m)^\s+timeout-minutes: 7$")
		self.assertRegex(paso, r"-m venv \S+")
		self.assertIn('"playwright==${{ matrix.playwright }}"', paso)
		self.assertRegex(paso, r"-m playwright install --with-deps chromium\b")
		self.assertNotIn("pruebas_navegador.py", paso, "el tope de 7 min es de la instalación, no de las pruebas")

	def test_el_respaldo_corre_las_mismas_pruebas_del_grupo(self):
		paso = self.paso("pruebas_navegador.py", self.SIN_IMAGEN)
		self.assertRegex(paso, r"bin/python3? scripts/pruebas_navegador\.py --grupo \$\{\{ matrix\.grupo \}\}/5")
		pasos = _pasos()
		instalar = next((i for i, p in enumerate(pasos) if "--with-deps" in p), None)
		self.assertIsNotNone(instalar)
		self.assertLess(instalar, pasos.index(paso), "primero instala, después prueba")

	def test_el_tope_del_job_queda_como_red_final(self):
		self.assertRegex(_job_navegador(), r"(?m)^    timeout-minutes: 15$")
		self.paso("scripts/bajar_imagen.py")  # 15 min nunca es el tope de la bajada: la tiene el script


MOTIVO = "falta el navegador de mentira"
# Módulos de navegador de mentira (sin Playwright). El primero se salta como lo hace servidor.py: en `setUpClass`.
SALTA_LA_CLASE = f"""import unittest


class Prueba(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		raise unittest.SkipTest("{MOTIVO}")

	def test_algo(self):
		pass
"""
SALTA_UNA_PRUEBA = f"""import unittest


class Prueba(unittest.TestCase):
	def test_pasa(self):
		pass

	def test_se_salta(self):
		raise unittest.SkipTest("{MOTIVO}")
"""
SIN_SALTOS = """import unittest


class Prueba(unittest.TestCase):
	def test_pasa(self):
		pass
"""


class TestSaltadasEnLaCI(unittest.TestCase):
	"""H-114, criterio 3: con `--grupo` (la CI) una prueba saltada es una falla; en local siguen como hoy.

	Corre una copia del runner en un árbol temporal que solo tiene el módulo de mentira.
	"""

	def correr(self, modulo: str, *args: str) -> tuple[int, str]:
		temporal = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
		self.addCleanup(temporal.cleanup)
		raiz = Path(temporal.name)
		(raiz / "scripts").mkdir()
		shutil.copy(RUNNER, raiz / "scripts" / RUNNER.name)
		navegador = raiz / "tests" / "navegador"
		navegador.mkdir(parents=True)
		for archivo, texto in ((raiz / "tests" / "__init__.py", ""), (navegador / "__init__.py", ""),
		                       (navegador / "test_de_mentira.py", modulo)):
			archivo.write_text(texto, encoding="utf-8")
		proc = subprocess.run(
			[sys.executable, str(raiz / "scripts" / RUNNER.name), *args], cwd=raiz, capture_output=True, text=True,
			encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONUTF8="1"), timeout=60,
		)
		salida = proc.stdout + proc.stderr
		self.assertIn("test_de_mentira", salida, "el runner no llegó a correr el módulo de mentira")
		return proc.returncode, salida

	def assert_falla_por_saltada(self, modulo: str):
		codigo, salida = self.correr(modulo, "--grupo", "1/1")
		self.assertEqual(codigo, 1, salida)
		self.assertIn(f"saltada en la CI: {MOTIVO}", salida)

	def test_en_la_ci_una_prueba_saltada_es_una_falla(self):
		self.assert_falla_por_saltada(SALTA_UNA_PRUEBA)

	def test_en_la_ci_una_clase_saltada_en_setupclass_es_una_falla(self):
		self.assert_falla_por_saltada(SALTA_LA_CLASE)

	def test_en_local_los_saltos_siguen_en_verde(self):
		for modulo in (SALTA_UNA_PRUEBA, SALTA_LA_CLASE):
			with self.subTest(modulo=modulo):
				codigo, salida = self.correr(modulo, "--procesos", "1")
				self.assertEqual(codigo, 0, salida)
				self.assertIn("1 saltadas", salida)
				self.assertNotIn("saltada en la CI", salida)

	def test_en_la_ci_sin_saltos_sigue_en_verde(self):
		codigo, salida = self.correr(SIN_SALTOS, "--grupo", "1/1")
		self.assertEqual(codigo, 0, salida)
		self.assertNotIn("saltada", salida)
		# H-128, criterio 5 (sin corrida nueva) · el encabezado habla de unidades, no solo de módulos
		self.assertIn("Resumen por unidad (m", salida, "el encabezado del resumen sigue diciendo «por módulo»")
		self.assertNotIn("Resumen por módulo", salida)


# RN: ninguna (herramienta de desarrollo) · H-128
CP1252 = {"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}  # así se reproduce la consola de Windows, también en Linux


class TestRunnerH128(unittest.TestCase):
	"""H-128, criterios 1 a 5 · sin caerse con «→» y «≤», con tope que mata el árbol y sin quedarse leyendo el pipe.

	Corre una copia del runner en un árbol temporal con módulos de mentira (sin Playwright), como `TestSaltadasEnLaCI`.
	Son 5 corridas (4 de grupos y `--cambios`), una sola vez cada una, a la vez y con `--tope` de 1 s (si el equipo está muy cargado y el nieto no alcanza a arrancar, se repite con 3 y 6 s) (criterio 7).
	"""

	CORRIDAS = h128.Corridas(RUNNER, "navegador", {
		"flecha_1": dict(args=["--procesos", "1"], modulos={"test_flecha": h128.FLECHA}, entorno=CP1252),
		"flecha_2": dict(args=["--procesos", "2"], modulos={"test_flecha": h128.FLECHA, "test_bien": h128.BIEN}, entorno=CP1252),
		"tope": dict(args=["--procesos", "2"], modulos={"test_nieto": h128.CON_NIETO, "test_bien": h128.BIEN}, topes=(1, 3, 6)),
		"ayuda": dict(args=["--help"], modulos={"test_bien": h128.BIEN}, entorno=CP1252),
		"cambios": dict(args=["--cambios", "HEAD", "--listar"], modulos={"test_bien": h128.BIEN}, entorno=CP1252, git=True),
	})

	@classmethod
	def corrida(cls, nombre: str) -> h128.Corrida:
		return cls.CORRIDAS[nombre]

	def assert_resumen_completo(self, c: h128.Corrida):
		self.assertFalse("UnicodeEncodeError" in c.salida, "el runner se cayó con «→»: " + c.texto)
		self.assertEqual(c.codigo, 1, c.texto)
		self.assertIn("Resumen por", c.salida, "no hay resumen: " + c.texto)
		self.assertRegex(c.salida, r"FAILED\s+\S+ s\s+g\d+\s+test_flecha\s+\(1 pruebas\)", "la unidad no quedó en FAILED con 1 pruebas: " + c.texto)

	# Criterio 1 · una prueba que falla con «→» no tumba el runner (consola cp1252 y pipe): una sola unidad (salida en vivo)
	def test_una_prueba_con_flecha_deja_el_resumen_con_un_proceso(self):
		self.assert_resumen_completo(self.corrida("flecha_1"))

	# Criterio 1 · lo mismo con 2 procesos (pasa por «Salida del grupo»)
	def test_una_prueba_con_flecha_deja_el_resumen_con_dos_procesos(self):
		self.assert_resumen_completo(self.corrida("flecha_2"))

	# Criterio 2 · --help (imprime «≤») sale con 0 aunque la consola sea cp1252
	def test_la_ayuda_sale_con_0_en_cp1252(self):
		c = self.corrida("ayuda")
		self.assertFalse("UnicodeEncodeError" in c.salida, c.texto)
		self.assertEqual(c.codigo, 0, c.texto)
		self.assertIn("--cambios", c.salida)

	# Criterio 2 · --cambios (imprime «→») sale con 0 y nombra el archivo cambiado, aunque la consola sea cp1252
	def test_cambios_sale_con_0_en_cp1252(self):
		c = self.corrida("cambios")
		self.assertFalse("UnicodeEncodeError" in c.salida, c.texto)
		self.assertEqual(c.codigo, 0, c.texto)
		self.assertIn("index.html", c.salida)

	# Criterio 3 · con el tope vencido el runner termina en <= tope + 3 s, la unidad queda en ERROR y el código es 1
	def test_el_tope_termina_el_runner_en_tope_mas_3_s_con_la_unidad_en_error(self):
		c = self.corrida("tope")
		self.assertIsNotNone(c.codigo, f"el runner seguía vivo a los {c.segundos:.0f} s con --tope {c.tope:g}: el tope no mató al nieto, que tenía abierto el pipe")
		self.assertLessEqual(c.segundos, c.tope + 3, f"el runner tardó {c.segundos:.1f} s con --tope {c.tope:g} (máximo tope + 3 s)")
		self.assertEqual(c.codigo, 1, c.texto)
		self.assertRegex(c.salida, r"ERROR\s+\S+ s\s+g\d+\s+test_nieto\s", c.texto)
		self.assertIn("venció el plazo", c.salida)

	# Criterio 3 · al terminar el runner, el nieto de la prueba (en la vida real, Chromium o el servidor) ya no vive
	def test_el_tope_mata_tambien_al_nieto(self):
		c = self.corrida("tope")
		self.assertIsNotNone(c.pid_nieto, "el nieto no llegó a escribir su PID antes del tope: " + c.texto)
		self.assertFalse(c.nieto_vivo, f"el nieto (PID {c.pid_nieto}) seguía vivo después del tope")

	# Criterio 4 · lo que ya llegó del grupo entra en su salida, y no se espera al pipe más allá del margen
	def test_con_el_tope_vencido_la_salida_del_grupo_trae_lo_que_ya_llego(self):
		c = self.corrida("tope")
		self.assertIsNotNone(c.codigo, f"el runner se quedó leyendo el pipe más de {c.segundos:.0f} s")
		self.assertRegex(c.salida, r"===== Salida del grupo \d+ =====[\s\S]*LINEA_ANTES_DEL_TOPE", c.texto)

	# Criterio 5 · el docstring (que es la ayuda del runner) habla de unidades, como el encabezado del resumen
	def test_el_docstring_dice_resumen_por_unidad(self):
		self.assertNotIn("resumen por módulo", pn.__doc__.lower(), "el docstring sigue diciendo «resumen por módulo»")
		self.assertIn("resumen por unidad", pn.__doc__.lower())


if __name__ == "__main__":
	unittest.main()
