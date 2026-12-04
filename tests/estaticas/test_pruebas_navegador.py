"""Runner de las pruebas en navegador y su job en la CI (univia-landing#104, fase B de #97).

Sin navegador: revisa la tabla `AFECTA` de `--cambios` (que todo módulo de prueba se pueda elegir y que toda página,
CSS y JS del sitio tenga su entrada) y que `verificar.yml` fije la versión de Playwright en un solo lugar.
"""

import fnmatch
import importlib.util
import re
import unittest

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
		}
		for nombre, marca in marcas.items():
			with self.subTest(conjunto=nombre):
				la_nombran = {m for m in MODULOS if marca.search(fuente(m))} | {"test_pestana_nueva"}
				self.assertEqual(sorted(getattr(pn, nombre)), sorted(la_nombran))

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
		                         ("blog/*", pn.ABREN_ARTICULOS), ("politica-de-datos/*", pn.ABREN_POLITICA)):
			if fnmatch.fnmatchcase(pagina, patron):
				return conjunto
		raise AssertionError(f"Página sin familia en esta prueba: {pagina}")

	def test_cada_asset_cubre_las_paginas_que_lo_cargan(self):
		paginas = [p.relative_to(sitio.RAIZ).as_posix() for p in sitio.paginas()]
		self.assertEqual(len(paginas), 12)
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

	def test_seguimiento_cubre_las_12_paginas(self):
		suyos, _ = pn.afectados("seguimiento.js", MODULOS)
		for conjunto in (pn.ABREN_LANDING, pn.ABREN_BLOG, pn.ABREN_ARTICULOS, pn.ABREN_POLITICA):
			self.assertLessEqual(conjunto, suyos)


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

	def test_el_respaldo_escribe_respaldo_en_el_resumen(self):
		# Revisor de H-112, advertencia 2: si el script de bajada se cae, solo el paso de respaldo lo deja dicho.
		self.assertRegex(self.paso("--with-deps", self.SIN_IMAGEN), r'respaldo.*>>\s*"\$GITHUB_STEP_SUMMARY"')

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


if __name__ == "__main__":
	unittest.main()
