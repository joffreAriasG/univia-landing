"""Runner de las pruebas en navegador y su job en la CI (univia-landing#104, fase B de #97).

Sin navegador: revisa la tabla `AFECTA` de `--cambios` (que todo módulo de prueba se pueda elegir y que toda página,
CSS y JS del sitio tenga su entrada) y que `verificar.yml` fije la versión de Playwright en un solo lugar.
"""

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
		self.assertIn("image: mcr.microsoft.com/playwright/python:v${{ matrix.playwright }}-noble", self.texto)
		self.assertIn('"playwright==${{ matrix.playwright }}"', self.texto)
		self.assertEqual(re.findall(r"playwright[=@:]v?\d", self.texto), [], "ninguna otra versión escrita a mano")

	def test_grupos_de_la_matriz_coinciden_con_el_runner(self):
		grupos = re.search(r"^\s+grupo: \[([\d, ]+)\]", self.texto, re.M).group(1)
		n = len(grupos.split(","))
		self.assertEqual([int(g) for g in grupos.split(",")], list(range(1, n + 1)))
		self.assertIn(f"name: navegador (${{{{ matrix.grupo }}}}/{n})", self.texto)
		self.assertIn(f"--grupo ${{{{ matrix.grupo }}}}/{n}", self.texto)

	def test_el_check_requerido_se_sigue_llamando_verificar(self):
		self.assertRegex(self.texto, r"(?m)^  verificar:\n    needs: \[sitio, navegador\]\n    if: always\(\)")


if __name__ == "__main__":
	unittest.main()
