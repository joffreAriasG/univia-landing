"""Publicación segura: build de producción, copia de prueba y nada interno (H-39, univia-landing#39 · RN-6, RN-7).

Escenarios: publicacion.feature (repo privado univia-landing-specs). El criterio 1 (noindex en el repo) ya lo cubre
`test_base.py`. El build corre como en Cloudflare y en el workflow, en una carpeta temporal: nunca toca `dist/`.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.estaticas import sitio

SCRIPT = sitio.RAIZ / "scripts" / "build_produccion.py"
HERRAMIENTAS = [".claude", "CLAUDE.md", "README.md", "scripts", "tests", ".github", ".venv", "dist"]
NOINDEX = '<meta name="robots" content="noindex,nofollow">'
ERP_PRODUCCION = "https://erp.univiatech.com"
ERP_PRUEBA = "https://qa.univiatech.com"
LEAD_JS = re.compile(r"<script[^>]*src=\"[^\"]*lead\.js[^\"]*\"[^>]*>")
TEXTOS = (".html", ".js", ".css", ".json", ".xml", ".txt")


def construir(salida: Path, *args: str, lanzamiento: bool = False) -> subprocess.CompletedProcess:
	env = {**os.environ, "PYTHONUTF8": "1"}
	env.pop("LANZAMIENTO", None)
	if lanzamiento:
		env["LANZAMIENTO"] = "1"
	return subprocess.run(
		[sys.executable, str(SCRIPT), "--salida", str(salida), *args],
		cwd=sitio.RAIZ, env=env, capture_output=True, text=True, encoding="utf-8",
	)


class PruebaDeBuild(unittest.TestCase):
	args: tuple[str, ...] = ()
	lanzamiento = False

	@classmethod
	def setUpClass(cls):
		cls._tmp = tempfile.TemporaryDirectory()
		cls.salida = Path(cls._tmp.name) / "sitio"
		cls.proceso = construir(cls.salida, *cls.args, lanzamiento=cls.lanzamiento)

	@classmethod
	def tearDownClass(cls):
		cls._tmp.cleanup()

	def paginas(self) -> list[Path]:
		return sorted(self.salida.rglob("index.html")) if self.salida.exists() else []

	def construyo_13_paginas(self):
		self.assertEqual(self.proceso.returncode, 0, self.proceso.stdout + self.proceso.stderr)
		self.assertEqual(len(self.paginas()), 13, f"El build no dejó las 13 páginas en {self.salida}")

	def sin_herramientas(self):
		self.construyo_13_paginas()
		presentes = [h for h in HERRAMIENTAS if (self.salida / h).exists()]
		self.assertEqual(presentes, [], "Herramientas del repo en la salida publicada")


class TestProduccionSinLanzar(PruebaDeBuild):
	# H-39 criterio 2
	def test_erp_y_dominio_de_produccion_con_noindex(self):
		self.construyo_13_paginas()
		for p in self.paginas():
			texto = p.read_text(encoding="utf-8")
			with self.subTest(pagina=p.parent.name):
				self.assertIn(NOINDEX, texto)
				self.assertNotIn("qa.univiatech.com", texto)
				self.assertNotIn("landing.univiatech.com", texto)
		self.assertFalse((self.salida / "robots.txt").exists())
		self.assertFalse((self.salida / "sitemap.xml").exists())

	# H-39 criterio 4
	def test_sin_herramientas(self):
		self.sin_herramientas()

	# [H-NOS] criterio 22 · «producción sin lanzar sigue sin indexarse»: dist/ trae /nosotros/ con noindex
	def test_nosotros_esta_en_dist_con_noindex(self):
		self.construyo_13_paginas()
		pagina = self.salida / "nosotros" / "index.html"
		self.assertTrue(pagina.exists(), "dist/ no trae nosotros/index.html")
		self.assertIn(NOINDEX, pagina.read_text(encoding="utf-8"))


class TestProduccionLanzada(PruebaDeBuild):
	lanzamiento = True

	# H-39 criterio 3
	def test_sin_noindex_con_robots_y_sitemap(self):
		self.construyo_13_paginas()
		con_noindex = [p.parent.name for p in self.paginas() if NOINDEX in p.read_text(encoding="utf-8")]
		self.assertEqual(con_noindex, [])
		self.assertIn("Sitemap: https://univiatech.com/sitemap.xml", (self.salida / "robots.txt").read_text(encoding="utf-8"))
		self.assertEqual((self.salida / "sitemap.xml").read_text(encoding="utf-8").count("<loc>"), 13)


	# [H-NOS] criterio 22 · publicacion.feature «el lanzamiento quita el noindex y publica el sitemap»: incluye /nosotros/
	def test_sitemap_incluye_nosotros(self):
		self.construyo_13_paginas()
		sitemap = (self.salida / "sitemap.xml").read_text(encoding="utf-8")
		self.assertIn("https://univiatech.com/nosotros/", sitemap)
		self.assertTrue((self.salida / "nosotros" / "index.html").exists())


class TestCopiaDePrueba(PruebaDeBuild):
	args = ("--landing",)

	# H-39 criterio 6 · la copia de prueba conserva QA, su dominio y el noindex
	def test_conserva_qa_dominio_y_noindex(self):
		self.construyo_13_paginas()
		for p in self.paginas():
			texto = p.read_text(encoding="utf-8")
			with self.subTest(pagina=p.parent.name):
				self.assertIn(NOINDEX, texto)
				self.assertNotIn("erp.univiatech.com", texto)
		self.assertIn("qa.univiatech.com", (self.salida / "index.html").read_text(encoding="utf-8"))
		self.assertIn("landing.univiatech.com", (self.salida / "index.html").read_text(encoding="utf-8"))

	# H-39 criterio 6 · sin herramientas
	def test_sin_herramientas(self):
		self.sin_herramientas()


def etiqueta_lead_js(pagina: Path) -> str:
	"""El `<script>` de lead.js de la página (cadena vacía si no hay)."""
	hallado = LEAD_JS.findall(pagina.read_text(encoding="utf-8"))
	return hallado[0] if len(hallado) == 1 else ""


def atributo(etiqueta: str, nombre: str) -> str:
	hallado = re.search(rf'(?<![A-Za-z-]){nombre}="([^"]*)"', etiqueta)
	return hallado.group(1) if hallado else ""


class LeadJsEnProduccion(PruebaDeBuild):
	# H-66 criterio 1 · RN-6 · publicacion.feature «dist/ apunta al ERP de producción»
	def test_las_13_paginas_cargan_lead_js_del_erp_de_produccion(self):
		self.construyo_13_paginas()
		for p in self.paginas():
			etiqueta = etiqueta_lead_js(p)
			with self.subTest(pagina=p.parent.name or "inicio"):
				self.assertTrue(etiqueta, "La página no carga exactamente un lead.js")
				self.assertTrue(atributo(etiqueta, "src").startswith(ERP_PRODUCCION + "/"), etiqueta)
				self.assertEqual(atributo(etiqueta, "data-erp"), ERP_PRODUCCION)
				self.assertEqual(atributo(etiqueta, "data-canal"), "landing-univia")

	# H-66 criterio 1 · ningún html, js, css, json, xml o txt menciona el ERP de QA
	def test_ningun_archivo_menciona_qa(self):
		self.construyo_13_paginas()
		con_qa = [
			str(a.relative_to(self.salida)) for a in self.salida.rglob("*")
			if a.is_file() and a.suffix in TEXTOS and ERP_PRUEBA in a.read_text(encoding="utf-8", errors="ignore")
		]
		self.assertEqual(con_qa, [], "Archivos del build de producción que aún nombran qa.univiatech.com")


class TestLeadJsEnProduccionSinLanzar(LeadJsEnProduccion):
	pass


class TestLeadJsEnProduccionLanzada(LeadJsEnProduccion):
	lanzamiento = True


class TestLeadJsEnCopiaDePrueba(PruebaDeBuild):
	args = ("--landing",)

	# H-66 criterio 2 · publicacion.feature «las herramientas no llegan a la copia de prueba» (el ERP de QA)
	def test_las_13_paginas_cargan_lead_js_de_qa_y_ninguna_nombra_el_erp_de_produccion(self):
		self.construyo_13_paginas()
		for p in self.paginas():
			etiqueta = etiqueta_lead_js(p)
			with self.subTest(pagina=p.parent.name or "inicio"):
				self.assertTrue(etiqueta, "La página no carga exactamente un lead.js")
				self.assertTrue(atributo(etiqueta, "src").startswith(ERP_PRUEBA + "/"), etiqueta)
				self.assertEqual(atributo(etiqueta, "data-erp"), ERP_PRUEBA)
				self.assertNotIn("erp.univiatech.com", p.read_text(encoding="utf-8"))


class TestElBuildNoDejaPasarUnaPaginaSinLeadJs(unittest.TestCase):
	"""H-66 criterio 3 · publicacion.feature «build sin lead.js». Trabaja en una copia temporal: no ensucia el repo."""

	def setUp(self):
		self._tmp = tempfile.TemporaryDirectory()
		self.copia = Path(self._tmp.name) / "sitio"
		(self.copia / "scripts").mkdir(parents=True)
		shutil.copy2(SCRIPT, self.copia / "scripts" / SCRIPT.name)
		for p in sitio.paginas():
			destino = self.copia / p.relative_to(sitio.RAIZ)
			destino.parent.mkdir(parents=True, exist_ok=True)
			shutil.copy2(p, destino)

	def tearDown(self):
		self._tmp.cleanup()

	def construir(self, *args: str) -> subprocess.CompletedProcess:
		env = {**os.environ, "PYTHONUTF8": "1"}
		env.pop("LANZAMIENTO", None)
		return subprocess.run(
			[sys.executable, str(self.copia / "scripts" / SCRIPT.name), "--salida", str(Path(self._tmp.name) / "out"), *args],
			cwd=self.copia, env=env, capture_output=True, text=True, encoding="utf-8",
		)

	def cambiar(self, ruta: str, fn):
		pagina = self.copia / ruta / "index.html"
		pagina.write_text(fn(pagina.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")

	# Resguardo: la copia mínima sí construye, así que los fallos de abajo se deben a lo que se le quitó
	def test_la_copia_intacta_construye(self):
		proceso = self.construir()
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)

	def test_falla_si_una_pagina_no_carga_lead_js(self):
		self.cambiar("planes", lambda t: LEAD_JS.sub("", t))
		proceso = self.construir()
		salida = proceso.stdout + proceso.stderr
		self.assertNotEqual(proceso.returncode, 0, "El build de producción dejó pasar una página sin lead.js")
		self.assertIn("planes", salida, f"El error no dice qué página falla: {salida}")

	def test_falla_si_una_pagina_carga_lead_js_de_otro_erp(self):
		self.cambiar("plataforma", lambda t: LEAD_JS.sub(
			lambda m: m.group(0).replace(ERP_PRUEBA, "https://otro.example.com"), t))
		proceso = self.construir()
		salida = proceso.stdout + proceso.stderr
		self.assertNotEqual(proceso.returncode, 0, "El build de producción dejó pasar un lead.js de otro ERP")
		self.assertIn("plataforma", salida, f"El error no dice qué página falla: {salida}")


	# H-82a criterios 1 y 2 · publicacion.feature «build sin lead.js»: la regla vale para las 13 páginas, no solo las con agenda
	def nombre(self, pagina: Path) -> str:
		return pagina.relative_to(sitio.RAIZ).as_posix()

	def debe_fallar_nombrando(self, ruta: str, mutacion, *args: str):
		"""Aplica la mutación a una página de la copia, corre el build y exige código != 0 con el nombre de la página."""
		original = (self.copia / ruta / "index.html").read_text(encoding="utf-8")
		self.cambiar(ruta, mutacion)
		try:
			proceso = self.construir(*args)
		finally:
			(self.copia / ruta / "index.html").write_text(original, encoding="utf-8", newline="\n")
		salida = proceso.stdout + proceso.stderr
		pagina = f"{ruta}/index.html" if ruta else "index.html"
		self.assertNotEqual(proceso.returncode, 0, f"El build dejó pasar la mutación en {pagina}")
		self.assertIn(f"{pagina}:", salida, f"El error no nombra la página {pagina}: {salida}")

	def rutas_de_las_13(self) -> list[str]:
		rutas = ["" if p.parent == sitio.RAIZ else p.parent.relative_to(sitio.RAIZ).as_posix() for p in sitio.paginas()]
		self.assertEqual(len(rutas), 13, rutas)
		return rutas

	def test_falla_en_cada_una_de_las_13_paginas_si_falta_lead_js(self):
		for ruta in self.rutas_de_las_13():
			with self.subTest(pagina=ruta or "inicio"):
				self.debe_fallar_nombrando(ruta, lambda t: LEAD_JS.sub("", t))

	def test_falla_en_cada_una_de_las_13_paginas_si_lead_js_es_de_otro_erp(self):
		for ruta in self.rutas_de_las_13():
			with self.subTest(pagina=ruta or "inicio"):
				self.debe_fallar_nombrando(ruta, lambda t: LEAD_JS.sub(lambda m: m.group(0).replace(ERP_PRUEBA, "https://otro.example.com"), t))

	def test_falla_en_cada_una_de_las_13_paginas_si_el_canal_es_otro(self):
		for ruta in self.rutas_de_las_13():
			with self.subTest(pagina=ruta or "inicio"):
				self.debe_fallar_nombrando(ruta, lambda t: LEAD_JS.sub(lambda m: m.group(0).replace('data-canal="landing-univia"', 'data-canal="otro-canal"'), t))

	def test_falla_si_el_indice_del_blog_no_carga_lead_js(self):
		self.debe_fallar_nombrando("blog", lambda t: LEAD_JS.sub("", t))

	def test_falla_si_un_articulo_del_blog_carga_el_lead_js_de_qa_en_produccion(self):
		# el build de producción cambia qa por producción: un lead.js de QA «escondido» (otro host) no debe pasar
		self.debe_fallar_nombrando("blog/que-es-el-ats", lambda t: LEAD_JS.sub(lambda m: m.group(0).replace(ERP_PRUEBA, "https://qa.otro.example.com"), t))

	def test_falla_si_la_politica_no_carga_lead_js(self):
		self.debe_fallar_nombrando("politica-de-datos", lambda t: LEAD_JS.sub("", t))

	def test_falla_si_la_politica_carga_lead_js_de_otro_erp(self):
		self.debe_fallar_nombrando("politica-de-datos", lambda t: LEAD_JS.sub(lambda m: m.group(0).replace(ERP_PRUEBA, "https://otro.example.com"), t))

	def test_la_copia_de_prueba_tambien_vigila_el_blog(self):
		self.debe_fallar_nombrando("blog", lambda t: LEAD_JS.sub("", t), "--landing")
		self.debe_fallar_nombrando("blog", lambda t: LEAD_JS.sub(lambda m: m.group(0).replace('data-canal="landing-univia"', 'data-canal="otro"'), t), "--landing")

	# Resguardo: una página sin agenda con su lead.js correcto no rompe el build (la regla no sobra)
	def test_blog_y_politica_intactos_construyen(self):
		for ruta in ("blog", "politica-de-datos"):
			self.assertTrue(LEAD_JS.search((self.copia / ruta / "index.html").read_text(encoding="utf-8")), ruta)
		self.assertEqual(self.construir().returncode, 0)
		self.assertEqual(self.construir("--landing").returncode, 0)


class TestNadaInternoEnElRepo(unittest.TestCase):
	# H-39 criterio 5 · RN-6 · ADR 0001
	def test_sin_secretos_ni_documentos_de_producto(self):
		archivos = subprocess.run(["git", "ls-files"], cwd=sitio.RAIZ, capture_output=True, text=True).stdout.split()
		prohibidos = [
			a for a in archivos
			if Path(a).name.startswith(".env") or Path(a).suffix in (".pem", ".key", ".p12", ".pfx")
			or Path(a).name in ("id_rsa", "id_ed25519", "site_config.json")
			or any(parte in ("adr", "historias") for parte in Path(a).parts) or Path(a).name.lower().startswith("prd")
		]
		self.assertTrue(archivos, "git ls-files no devolvió archivos")
		self.assertEqual(prohibidos, [])


if __name__ == "__main__":
	unittest.main()
