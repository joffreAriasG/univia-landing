"""El número de WhatsApp de todo el sitio sale de CONTACTO (H-106, univia-landing#106 · RN-1 · ADR 0003).

Escenario: specs/spec/escenarios/whatsapp.feature «el número se cambia en un solo lugar» (repo privado
univia-landing-specs). Opción (c) de la parada 1: un script reescribe las copias escritas a mano y las pruebas de
H-100 (`test_whatsapp.py`) son el guardián.

Interfaz del script (la fijan estas pruebas):
	python scripts/sincronizar_contacto.py [--raiz CARPETA] [--comprobar]
	- `--raiz`: raíz del sitio a sincronizar (por omisión, la carpeta padre de `scripts/`).
	- Sin `--comprobar`: reescribe con `CONTACTO` (de `assets/js/landing.js` de esa raíz) los enlaces `wa.me`, los
	  teléfonos a la vista y el `telephone` del JSON-LD de las 12 páginas; solo escribe los archivos que cambian.
	  Sale con 0.
	- `--comprobar`: no escribe nada. Sale con 0 si no hay desfase; con 1 si lo hay, y lista cada página
	  (ruta pública, p. ej. `/blog/que-es-el-ats/`) con el número que encontró.
	- Si no puede leer `CONTACTO` o `whatsappVisible` no es el mismo número que `whatsapp`: sale con 2 sin escribir.
	- Lee `CONTACTO` con `sitio.analizar_contacto()` (el mismo analizador que las pruebas, criterio 7).

[H-108] Desde H-108 inicio, planes y plataforma también traen el número en el HTML (7 `.js-wa`, `#wa-val` y
`#foot-contact`): el script los ve en las 12 páginas sin lógica nueva (41 copias: 23 wa.me, 16 a la vista, 2 telephone).

Todo corre sobre una COPIA temporal del repo (sin `.git`, `media/`, `dist/`, `_site/`): nunca toca el repo.
El número nuevo de la mutación se arma en tiempo de ejecución (no queda escrito en las pruebas).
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

from tests.estaticas import sitio
from tests.estaticas.test_whatsapp import BANDA_FINAL, FLOTANTE, NUMERO_WA, TELEFONO, sin_json_ld

NOMBRE = "sincronizar_contacto.py"
SCRIPT = sitio.RAIZ / "scripts" / NOMBRE
# Lo que no se copia al sitio temporal: historia de git, videos pesados y salidas del build.
NO_COPIAR = shutil.ignore_patterns(".git", "media", "dist", "_site", ".venv", "node_modules", "__pycache__", ".claude")
# Número de la mutación (criterio 8): «593» y nueve dígitos iguales, armado aquí para no escribirlo literal. Siempre
# distinto de NUMERO_OFICIAL y de CONTACTO (QA: si el repo ya usa «593» y nueve ceros, la mutación usa nueve unos).
_DIGITO = next(d for d in "0123" if "593" + d * 9 not in {sitio.NUMERO_OFICIAL, sitio.contacto()["whatsapp"]})
NUEVO = "593" + _DIGITO * 9
NUEVO_VISIBLE = "+593 " + " ".join((_DIGITO * 2, _DIGITO * 3, _DIGITO * 4))
# [H-108] Las 12 páginas llevan el número escrito en el HTML (H-106: 10; H-108 suma planes y plataforma y, en el
# inicio, los .js-wa, #wa-val y #foot-contact). Ya no hay páginas «sin número».
BLOG = [sitio.ruta(p) for p in sitio.paginas() if sitio.ruta(p).startswith("/blog/")]
# [H-NOS] suma /nosotros/ (13 páginas): 4 wa.me (intro, banda, tarjeta, flotante), #wa-val y #foot-contact, 3 correos.
CON_NUMERO = sorted(BLOG + ["/politica-de-datos/", "/", "/planes/", "/plataforma/", "/nosotros/"])
SCRIPT_TAG = re.compile(r"<script\b[^>]*>")


def archivo(raiz: Path, ruta: str) -> Path:
	return raiz / ruta.strip("/") / "index.html" if ruta != "/" else raiz / "index.html"


def foto(raiz: Path) -> dict[str, tuple[bytes, int]]:
	"""Contenido y mtime de cada archivo de la copia (sin cachés de Python)."""
	return {
		p.relative_to(raiz).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
		for p in sorted(raiz.rglob("*"))
		if p.is_file() and "__pycache__" not in p.parts
	}


class CopiaDelSitio(unittest.TestCase):
	"""Cada prueba recibe su propia copia del repo, hecha desde una plantilla común (rápido)."""

	@classmethod
	def setUpClass(cls):
		cls._plantilla = tempfile.TemporaryDirectory()
		cls.plantilla = Path(cls._plantilla.name) / "sitio"
		shutil.copytree(sitio.RAIZ, cls.plantilla, ignore=NO_COPIAR)

	@classmethod
	def tearDownClass(cls):
		cls._plantilla.cleanup()

	def setUp(self):
		self._tmp = tempfile.TemporaryDirectory()
		self.tmp = Path(self._tmp.name)
		self.copia = self.tmp / "sitio"
		shutil.copytree(self.plantilla, self.copia)
		# [H-NOS] la página nueva forma parte del sitio y de CON_NUMERO: sin ella, estas pruebas fallan aquí y no con FileNotFoundError
		self.assertTrue((self.copia / "nosotros" / "index.html").exists(), "Falta nosotros/index.html (H-NOS): el sitio no tiene la página «Nosotros»")
		self.viejo = sitio.contacto()["whatsapp"]
		self.viejo_visible = sitio.contacto()["whatsappVisible"]

	def tearDown(self):
		self._tmp.cleanup()

	def entorno(self) -> dict[str, str]:
		return {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}

	def correr(self, *args: str) -> subprocess.CompletedProcess:
		"""Corre el script de la copia con `--raiz <copia>`, desde otra carpeta (cwd no debe importar)."""
		script = self.copia / "scripts" / NOMBRE
		self.assertTrue(script.exists(), f"No existe scripts/{NOMBRE} (H-106)")
		return subprocess.run(
			[sys.executable, str(script), "--raiz", str(self.copia), *args],
			cwd=self.tmp, env=self.entorno(), capture_output=True, text=True, encoding="utf-8",
		)

	def sincronizar(self) -> subprocess.CompletedProcess:
		proceso = self.correr()
		self.assertEqual(proceso.returncode, 0, f"El script falló:\n{proceso.stdout}{proceso.stderr}")
		return proceso

	def leer(self, ruta: str) -> str:
		return archivo(self.copia, ruta).read_text(encoding="utf-8")

	def cambiar_contacto(self, whatsapp: str = NUEVO, visible: str = NUEVO_VISIBLE, oficial: bool = True) -> None:
		"""Criterio 8: cambia CONTACTO (whatsapp y whatsappVisible) en la copia, y NUMERO_OFICIAL de su sitio.py."""
		landing = self.copia / "assets" / "js" / "landing.js"
		texto = landing.read_text(encoding="utf-8")
		texto, n1 = re.subn(r"(var CONTACTO=\{[^}]*?whatsapp:')[^']*'", rf"\g<1>{whatsapp}'", texto)
		texto, n2 = re.subn(r"(whatsappVisible:')[^']*'", rf"\g<1>{visible}'", texto, count=1)
		self.assertEqual((n1, n2), (1, 1), "No se pudo cambiar CONTACTO en la copia de landing.js")
		landing.write_text(texto, encoding="utf-8", newline="\n")
		self.assertEqual(sitio.analizar_contacto(texto)["whatsapp"], whatsapp)
		if oficial:
			pruebas = self.copia / "tests" / "estaticas" / "sitio.py"
			texto, n = re.subn(r'NUMERO_OFICIAL = "\d+"', f'NUMERO_OFICIAL = "{whatsapp}"', pruebas.read_text(encoding="utf-8"))
			self.assertEqual(n, 1, "No se pudo cambiar NUMERO_OFICIAL en la copia de sitio.py")
			pruebas.write_text(texto, encoding="utf-8", newline="\n")

	def pruebas_h100(self) -> subprocess.CompletedProcess:
		"""Las pruebas de H-100 SIN CAMBIOS, corridas dentro de la copia (su `sitio.RAIZ` es la copia)."""
		return subprocess.run(
			[sys.executable, "-X", "utf8", "-m", "unittest", "tests.estaticas.test_whatsapp"],
			cwd=self.copia, env=self.entorno(), capture_output=True, text=True, encoding="utf-8",
		)


class TestInterfaz(CopiaDelSitio):
	# H-106 criterio 1 · el script existe y explica el cambio en 3 pasos (la revisión fina es a mano, del revisor)
	def test_1_el_script_existe_y_explica_los_tres_pasos(self):
		self.assertTrue(SCRIPT.exists(), f"No existe scripts/{NOMBRE}")
		doc = SCRIPT.read_text(encoding="utf-8")
		for paso in ("CONTACTO", "?v=", "landing.js", NOMBRE):
			self.assertIn(paso, doc, f"El docstring de scripts/{NOMBRE} no menciona {paso!r}")

	def test_1_el_readme_explica_el_script(self):
		readme = (sitio.RAIZ / "README.md").read_text(encoding="utf-8")
		self.assertTrue(NOMBRE in readme, f"El README no explica cómo cambiar el número con scripts/{NOMBRE}")

	def test_1_ayuda_documenta_raiz_y_comprobar(self):
		proceso = self.correr("--help")
		self.assertEqual(proceso.returncode, 0, proceso.stderr)
		for opcion in ("--raiz", "--comprobar"):
			self.assertIn(opcion, proceso.stdout)
		# QA: la ayuda muestra los 3 pasos del docstring
		for paso in ("1. ", "2. ", "3. ", "CONTACTO", "?v="):
			self.assertIn(paso, proceso.stdout, f"--help no muestra {paso!r}")

	def test_1_raiz_inexistente_sale_con_2(self):
		script = self.copia / "scripts" / NOMBRE
		self.assertTrue(script.exists(), f"No existe scripts/{NOMBRE} (H-106)")
		proceso = subprocess.run(
			[sys.executable, str(script), "--raiz", str(self.tmp / "no-existe")],
			cwd=self.tmp, env=self.entorno(), capture_output=True, text=True, encoding="utf-8",
		)
		self.assertEqual(proceso.returncode, 2, proceso.stdout + proceso.stderr)
		self.assertIn("no existe", proceso.stdout + proceso.stderr)


class TestReescribe(CopiaDelSitio):
	# H-106 criterios 2 y 4 · H-108 criterio 5 · las 41 copias cambian y NADA más cambia en todo el sitio
	def test_2_reescribe_solo_las_copias_del_numero(self):
		self.cambiar_contacto()
		antes = foto(self.copia)
		# Lo esperado: exactamente estas tres sustituciones en las 12 páginas; el resto del árbol, byte a byte igual.
		sustituciones = (
			(f"wa.me/{self.viejo}?", f"wa.me/{NUEVO}?"),
			(self.viejo_visible, NUEVO_VISIBLE),
			(f'"telephone":"+{self.viejo}"', f'"telephone":"+{NUEVO}"'),
		)
		esperado, conteo = {}, {s[0]: 0 for s in sustituciones}
		for ruta in CON_NUMERO:
			clave = archivo(self.copia, ruta).relative_to(self.copia).as_posix()
			texto = antes[clave][0].decode("utf-8")
			for viejo, nuevo in sustituciones:
				conteo[viejo] += texto.count(viejo)
				texto = texto.replace(viejo, nuevo)
			esperado[clave] = texto.encode("utf-8")
		# [H-108] 16 wa.me del blog + 7 .js-wa = 23; 8 pies + 2 de la política + 3 #wa-val + 3 #foot-contact = 16;
		# 2 JSON-LD. Total 41 (H-106 eran 28: [16, 10, 2]).
		# [H-NOS] /nosotros/ suma 4 wa.me, 2 a la vista (#wa-val, #foot-contact) y ningún JSON-LD: [27, 18, 2], total 47.
		# [H-VIS-1] la banda de cierre suma un .js-wa en inicio, planes y plataforma: [30, 18, 2], total 50.
		# Ajustado con OK de Joy (2026-12-21, H-VIS-1).
		# [H-MED2] la fila de desarrollos a medida suma un wa.me en inicio y en planes: [32, 18, 2], total 52.
		# Ajustado con OK de Joy (2026-12-22, H-MED2).
		self.assertEqual(list(conteo.values()), [32, 18, 2], "El sitio de partida no tiene las copias que describe H-108")

		self.sincronizar()

		despues = foto(self.copia)
		self.assertEqual(sorted(despues), sorted(antes), "El script creó o borró archivos")
		distintos = [
			k for k in antes
			if despues[k][0] != esperado.get(k, antes[k][0])
		]
		self.assertEqual(distintos, [], "Archivos con cambios distintos de las 47 copias del número")

	# H-106 criterio 2 · los pies conservan el correo y el «·»
	def test_2_pies_usan_whatsapp_visible_y_conservan_el_correo(self):
		self.cambiar_contacto()
		self.sincronizar()
		correo = sitio.contacto()["correo"]
		for ruta in BLOG + ["/politica-de-datos/"]:
			with self.subTest(pagina=ruta):
				self.assertIn(f"<span>{NUEVO_VISIBLE} · {correo}</span>", self.leer(ruta))
		self.assertIn(f"<strong>Teléfono:</strong> {NUEVO_VISIBLE}</li>", self.leer("/politica-de-datos/"))

	# H-106 criterio 2 · `telephone` del JSON-LD = «+» + whatsapp
	def test_2_telephone_del_json_ld(self):
		self.cambiar_contacto()
		self.sincronizar()
		for ruta in ("/", "/blog/"):
			with self.subTest(pagina=ruta):
				self.assertIn(f'"telephone":"+{NUEVO}"', self.leer(ruta))
				self.assertNotIn(self.viejo, self.leer(ruta))

	# H-106 criterio 5 · sin JS el blog enlaza el número nuevo con href real (y conserva el ?text=)
	def test_5_blog_enlaza_el_numero_nuevo_sin_js(self):
		self.cambiar_contacto()
		texto_original = {r: FLOTANTE.findall(self.leer(r)) for r in BLOG}
		self.sincronizar()
		for ruta in BLOG:
			html = self.leer(ruta)
			with self.subTest(pagina=ruta, donde="banda final"):
				self.assertIn(f'href="https://wa.me/{NUEVO}?text=', BANDA_FINAL.findall(html)[-1])
			with self.subTest(pagina=ruta, donde=".wa-float"):
				self.assertEqual(
					FLOTANTE.findall(html), [h.replace(self.viejo, NUEVO) for h in texto_original[ruta]]
				)

	# H-106 criterio 6 · sin scripts ni peticiones nuevas: las mismas etiquetas <script> en las 12 páginas
	def test_6_mismas_etiquetas_script(self):
		self.cambiar_contacto()
		antes = {r: SCRIPT_TAG.findall(self.leer(r)) for r in CON_NUMERO}
		self.sincronizar()
		for ruta, etiquetas in antes.items():
			with self.subTest(pagina=ruta):
				self.assertEqual(SCRIPT_TAG.findall(self.leer(ruta)), etiquetas)


class TestMutacion(CopiaDelSitio):
	# H-106 criterio 8 · whatsapp.feature «el número se cambia en un solo lugar»: con el script, H-100 en verde
	def test_8_con_el_script_las_pruebas_de_h100_pasan_en_la_copia(self):
		self.cambiar_contacto()
		self.sincronizar()
		proceso = self.pruebas_h100()
		self.assertEqual(proceso.returncode, 0, f"H-100 en rojo tras sincronizar:\n{proceso.stderr[-3000:]}")
		self.assertNotIn(self.viejo, "".join(self.leer(r) for r in CON_NUMERO), "Quedó el número viejo")

	# H-106 criterio 8 · H-108 M6 · control: sin correr el script, H-100 queda en rojo nombrando cada una de las 12 páginas
	# (pasa hoy: confirma que la regla que vigila al script ve cada página)
	def test_8_sin_el_script_h100_queda_en_rojo_nombrando_cada_pagina(self):
		self.cambiar_contacto()
		proceso = self.pruebas_h100()
		self.assertNotEqual(proceso.returncode, 0, "H-100 quedó en verde con CONTACTO cambiado y el HTML viejo")
		for ruta in CON_NUMERO:
			with self.subTest(pagina=ruta):
				self.assertIn(f"{ruta}:", proceso.stderr, f"El rojo de H-100 no nombra {ruta}")

	# H-106 criterio 8 · las reglas de H-100 sobre la copia: NUMERO_WA, TELEFONO y telephone ven solo el nuevo
	def test_8_reglas_de_h100_solo_ven_el_numero_nuevo(self):
		self.cambiar_contacto()
		self.sincronizar()
		for ruta in CON_NUMERO:
			html = self.leer(ruta)
			with self.subTest(pagina=ruta):
				self.assertTrue(all(n == NUEVO for n in NUMERO_WA.findall(html)), NUMERO_WA.findall(html))
				visibles = TELEFONO.findall(sin_json_ld(html))
				self.assertTrue(all(t == NUEVO_VISIBLE for t in visibles), visibles)


class TestIdempotente(CopiaDelSitio):
	# H-106 criterio 3 · sobre el sitio ya sincronizado (el repo de hoy) no escribe nada
	def test_3_sitio_sincronizado_no_cambia(self):
		antes = foto(self.copia)
		self.sincronizar()
		self.assertEqual(foto(self.copia), antes, "El script tocó archivos (contenido o mtime) sin desfase")

	# H-106 criterio 3 · segunda corrida tras un cambio: sin cambios (contenido ni mtime)
	def test_3_segunda_corrida_no_cambia(self):
		self.cambiar_contacto()
		self.sincronizar()
		antes = foto(self.copia)
		self.sincronizar()
		self.assertEqual(foto(self.copia), antes, "La segunda corrida volvió a escribir archivos")

	def test_3_comprobar_sale_0_sin_desfase(self):
		antes = foto(self.copia)
		proceso = self.correr("--comprobar")
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
		self.assertEqual(foto(self.copia), antes, "--comprobar escribió")

	def test_3_comprobar_sale_1_y_lista_pagina_y_numero_sin_escribir(self):
		self.cambiar_contacto()
		antes = foto(self.copia)
		proceso = self.correr("--comprobar")
		salida = proceso.stdout + proceso.stderr
		self.assertEqual(proceso.returncode, 1, f"--comprobar con desfase debe salir con 1:\n{salida}")
		for ruta in CON_NUMERO:
			with self.subTest(pagina=ruta):
				self.assertIn(ruta, salida, f"--comprobar no nombra {ruta}")
		self.assertIn(self.viejo, salida, "--comprobar no dice qué número encontró")
		self.assertEqual(foto(self.copia), antes, "--comprobar escribió")

	def test_3_comprobar_tras_sincronizar_sale_0(self):
		self.cambiar_contacto()
		self.sincronizar()
		proceso = self.correr("--comprobar")
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)


class TestLimites(CopiaDelSitio):
	def sembrar(self) -> list[Path]:
		"""Archivos con el número viejo FUERA de las 12 páginas: el script no debe tocarlos."""
		enlace = f'<a href="https://wa.me/{self.viejo}?text=x">{self.viejo_visible}</a>'
		semillas = [
			self.copia / "dist" / "blog" / "index.html",
			self.copia / "_site" / "index.html",
			self.copia / "tests" / "estaticas" / "datos" / "index.html",
			self.copia / "assets" / "js" / "otro.js",
			self.copia / "blog" / "borrador.html",
		]
		for s in semillas:
			s.parent.mkdir(parents=True, exist_ok=True)
			s.write_text(enlace, encoding="utf-8", newline="\n")
		return semillas

	# H-106 criterio 4 · no toca assets/, tests/, dist/, _site/ ni HTML que no sea una de las 12 páginas
	def test_4_no_toca_fuera_de_las_12_paginas(self):
		semillas = self.sembrar()
		self.cambiar_contacto()
		antes = foto(self.copia)
		self.sincronizar()
		despues = foto(self.copia)
		for s in semillas + [self.copia / "assets" / "js" / "landing.js", self.copia / "assets" / "js" / "articulo.js"]:
			clave = s.relative_to(self.copia).as_posix()
			with self.subTest(archivo=clave):
				self.assertEqual(despues[clave], antes[clave], f"El script tocó {clave}")

	# H-106 criterio 4 · borde de H-36: #sh-wa sin número y los placeholder 09XXXXXXXX quedan igual
	def test_4_no_toca_sh_wa_ni_placeholder(self):
		self.cambiar_contacto()
		def contar():
			html = "".join(self.leer(r) for r in CON_NUMERO)
			return html.count('id="sh-wa" href="#"'), html.count('placeholder="09XXXXXXXX"')
		antes = contar()
		self.assertTrue(all(antes), f"La copia no tiene #sh-wa o placeholder que vigilar: {antes}")
		self.sincronizar()
		self.assertEqual(contar(), antes)

	# H-106 criterio 4 · H-108 criterio 7 · no agrega números fuera de las copias esperadas: en cada una de las 12
	# páginas, el mismo conteo de enlaces wa.me, teléfonos a la vista y `telephone` antes y después de sincronizar
	def test_4_no_agrega_numeros_fuera_de_las_copias_esperadas(self):
		self.cambiar_contacto()
		def contar(ruta):
			html = self.leer(ruta)
			return len(NUMERO_WA.findall(html)), len(TELEFONO.findall(sin_json_ld(html))), html.count('"telephone":')
		antes = {r: contar(r) for r in CON_NUMERO}
		self.sincronizar()
		for ruta, conteo in antes.items():
			with self.subTest(pagina=ruta):
				self.assertEqual(contar(ruta), conteo)


class TestAnalizadorCompartido(CopiaDelSitio):
	# H-106 criterio 7 · el script lee CONTACTO con el mismo analizador que las pruebas: sitio.analizar_contacto()
	def test_7_el_script_usa_sitio_analizar_contacto(self):
		self.assertTrue(SCRIPT.exists(), f"No existe scripts/{NOMBRE}")
		fuente = SCRIPT.read_text(encoding="utf-8")
		self.assertIn("analizar_contacto", fuente, "El script no usa sitio.analizar_contacto()")
		self.assertNotIn("CONTACTO=\\{", fuente, "El script tiene su propio analizador de CONTACTO")

	def test_7_las_pruebas_usan_el_mismo_analizador(self):
		self.assertEqual(sitio.contacto(), sitio.analizar_contacto(sitio.landing_js()))

	# Error como diseño: sin CONTACTO legible o con whatsappVisible de otro número, sale con 2 y no escribe
	def test_7_sin_contacto_sale_con_2_sin_escribir(self):
		landing = self.copia / "assets" / "js" / "landing.js"
		landing.write_text(landing.read_text(encoding="utf-8").replace("var CONTACTO=", "var OTRO="), encoding="utf-8", newline="\n")
		antes = foto(self.copia)
		proceso = self.correr()
		self.assertEqual(proceso.returncode, 2, proceso.stdout + proceso.stderr)
		self.assertIn("CONTACTO", proceso.stdout + proceso.stderr)
		self.assertEqual(foto(self.copia), antes)

	# QA: si una página no es UTF-8, sale con 2 nombrándola y no escribe NINGUNA (valida todas antes de escribir)
	def test_7_pagina_no_utf8_sale_con_2_sin_escribir(self):
		self.cambiar_contacto()
		planes = archivo(self.copia, "/planes/")
		planes.write_bytes(planes.read_bytes() + bytes([0xFF, 0xFE]))
		antes = foto(self.copia)
		proceso = self.correr()
		self.assertEqual(proceso.returncode, 2, proceso.stdout + proceso.stderr)
		self.assertIn("/planes/", proceso.stdout + proceso.stderr)
		self.assertEqual(foto(self.copia), antes, "El script escribió páginas antes de fallar")

	def test_7_visible_de_otro_numero_sale_con_2_sin_escribir(self):
		self.cambiar_contacto(visible=self.viejo_visible, oficial=False)
		antes = foto(self.copia)
		proceso = self.correr()
		self.assertEqual(proceso.returncode, 2, proceso.stdout + proceso.stderr)
		self.assertIn("whatsappVisible", proceso.stdout + proceso.stderr)
		self.assertEqual(foto(self.copia), antes)


class TestPublicacion(CopiaDelSitio):
	# H-106 criterio 9 · el script no se publica: `scripts` sigue en FUERA de build_produccion.py
	def test_9_scripts_sigue_fuera_de_lo_publicado(self):
		spec = importlib.util.spec_from_file_location("build_produccion", sitio.RAIZ / "scripts" / "build_produccion.py")
		build = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(build)
		self.assertIn("scripts", build.FUERA)

	# H-106 criterio 9 · dist/ y _site/ salen con el mismo número que el repo sincronizado, sin el script
	def test_9_build_publica_el_numero_sincronizado(self):
		self.cambiar_contacto()
		self.sincronizar()
		for args in ((), ("--landing",)):
			salida = self.tmp / ("site" if args else "dist")
			with self.subTest(build=args or "producción"):
				proceso = subprocess.run(
					[sys.executable, str(self.copia / "scripts" / "build_produccion.py"), "--salida", str(salida), *args],
					cwd=self.copia, env={k: v for k, v in self.entorno().items() if k != "LANZAMIENTO"},
					capture_output=True, text=True, encoding="utf-8",
				)
				self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
				self.assertFalse((salida / "scripts").exists(), "El build publicó scripts/")
				for ruta in CON_NUMERO:
					html = archivo(salida, ruta).read_text(encoding="utf-8")
					self.assertFalse(self.viejo in html or self.viejo_visible in html, f"{ruta} publicada con el número viejo")
					self.assertTrue(NUEVO in html or NUEVO_VISIBLE in html, f"{ruta} publicada sin el número nuevo")


# ---------------------------------------------------------------------------------------------------------------------
# [H-122] El correo sigue el mismo camino que el número (ADR 0003): el script reescribe las 26 copias de CONTACTO.correo
# (20 escritas a mano + #mail-val y #mail-link de inicio, planes y plataforma). Interfaz sin cambios: `--raiz`, `--comprobar`
# (0 / 1 / 2). El correo nuevo es dato de prueba (criterio 8) y no es el real.
# ---------------------------------------------------------------------------------------------------------------------
CORREO_NUEVO = "prueba@example.com"
COPIAS_DEL_CORREO = 29  # [H-NOS] 26 de las 12 páginas + 3 de /nosotros/ (#mail-val, #mail-link, #foot-contact)


class CopiaConCorreo(CopiaDelSitio):
	def setUp(self):
		super().setUp()
		self.correo = sitio.contacto()["correo"]
		self.assertNotEqual(self.correo, CORREO_NUEVO)

	def cambiar_correo(self, nuevo: str = CORREO_NUEVO) -> None:
		"""Cambia SOLO `CONTACTO.correo` en la copia de landing.js (el número queda igual)."""
		landing = self.copia / "assets" / "js" / "landing.js"
		texto, n = re.subn(r"(var CONTACTO=\{[^}]*?correo:')[^']*'", rf"\g<1>{nuevo}'", landing.read_text(encoding="utf-8"))
		self.assertEqual(n, 1, "No se pudo cambiar CONTACTO.correo en la copia de landing.js")
		landing.write_text(texto, encoding="utf-8", newline="\n")
		self.assertEqual(sitio.analizar_contacto(texto)["correo"], nuevo)

	def pruebas_correo(self) -> subprocess.CompletedProcess:
		"""Las pruebas del correo y del sitio sin JS, SIN CAMBIOS, corridas dentro de la copia."""
		return subprocess.run(
			[sys.executable, "-X", "utf8", "-m", "unittest", "tests.estaticas.test_correo", "tests.estaticas.test_whatsapp_sin_js"],
			cwd=self.copia, env=self.entorno(), capture_output=True, text=True, encoding="utf-8",
		)

	def copias(self, correo: str) -> int:
		return sum(self.leer(r).count(correo) for r in CON_NUMERO)


class TestReescribeElCorreo(CopiaConCorreo):
	# H-122 criterio 4 · el sitio de partida tiene las 26 copias (20 a mano + 6 de #mail-val y #mail-link) en 12 páginas
	def test_4_el_sitio_de_partida_tiene_29_copias_en_13_paginas(self):
		self.assertEqual(len(CON_NUMERO), 13)
		self.assertEqual(self.copias(self.correo), COPIAS_DEL_CORREO, "El sitio de partida no tiene las 29 copias que describe H-122 + H-NOS")

	# H-122 criterio 4 · whatsapp.feature «el correo se cambia en un solo lugar»: cambian las 26 copias y NADA más
	def test_4_reescribe_solo_las_copias_del_correo(self):
		self.cambiar_correo()
		antes = foto(self.copia)
		esperado = {}
		for ruta in CON_NUMERO:
			clave = archivo(self.copia, ruta).relative_to(self.copia).as_posix()
			esperado[clave] = antes[clave][0].decode("utf-8").replace(self.correo, CORREO_NUEVO).encode("utf-8")

		self.sincronizar()

		despues = foto(self.copia)
		self.assertEqual(sorted(despues), sorted(antes), "El script creó o borró archivos")
		distintos = [k for k in antes if despues[k][0] != esperado.get(k, antes[k][0])]
		self.assertEqual(distintos, [], "Archivos con cambios distintos de las copias del correo (o copias sin reescribir)")

	# H-122 criterio 4 · el número, el saludo de wa.me, el ?subject= y el texto «·» no cambian
	def test_4_no_toca_el_numero_el_saludo_ni_el_asunto(self):
		self.cambiar_correo()
		def conservado():
			html = "".join(self.leer(r) for r in CON_NUMERO)
			return (len(NUMERO_WA.findall(html)), html.count(self.viejo), html.count(self.viejo_visible),
				html.count("?subject="), html.count(" · "), html.count("Correo para temas de datos"))
		antes = conservado()
		self.sincronizar()
		self.assertEqual(conservado(), antes)
		self.assertEqual(self.copias(self.correo), 0, "Quedó el correo viejo")
		self.assertEqual(self.copias(CORREO_NUEVO), COPIAS_DEL_CORREO, "El correo nuevo no quedó en las 29 copias")

	# H-122 criterio 7 · un cambio solo del correo no cambia el número
	def test_7_cambiar_el_correo_no_cambia_el_numero(self):
		self.cambiar_correo()
		antes = (self.copias(self.viejo), self.copias(self.viejo_visible))
		self.sincronizar()
		self.assertGreater(self.copias(CORREO_NUEVO), 0, "El script no reescribió el correo")
		self.assertEqual((self.copias(self.viejo), self.copias(self.viejo_visible)), antes, "Un cambio del correo tocó el número")

	# H-122 criterio 7 · un cambio solo del número no cambia el correo (las pruebas de H-100, H-106 y H-108 siguen en verde)
	def test_7_cambiar_el_numero_no_cambia_el_correo(self):
		self.cambiar_contacto()
		antes = self.copias(self.correo)
		self.sincronizar()
		self.assertEqual(self.copias(self.correo), antes, "Un cambio del número tocó el correo")


class TestIdempotenteCorreo(CopiaConCorreo):
	# H-122 criterio 6 · segunda corrida tras cambiar el correo: sin cambios (contenido ni mtime)
	def test_6_segunda_corrida_no_cambia(self):
		self.cambiar_correo()
		self.sincronizar()
		self.assertEqual(self.copias(CORREO_NUEVO), COPIAS_DEL_CORREO, "La primera corrida no dejó las 29 copias nuevas")
		antes = foto(self.copia)
		self.sincronizar()
		self.assertEqual(foto(self.copia), antes, "La segunda corrida volvió a escribir archivos")

	# H-122 criterio 6 · sitio sincronizado: --comprobar sale con 0 y no escribe
	def test_6_comprobar_sale_0_con_el_sitio_sincronizado(self):
		antes = foto(self.copia)
		proceso = self.correr("--comprobar")
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
		self.assertEqual(foto(self.copia), antes, "--comprobar escribió")

	# H-122 criterio 6 · un correo distinto: --comprobar sale con 1, lista página y correo y no escribe
	def test_6_comprobar_sale_1_y_lista_pagina_y_correo_sin_escribir(self):
		self.cambiar_correo()
		antes = foto(self.copia)
		proceso = self.correr("--comprobar")
		salida = proceso.stdout + proceso.stderr
		self.assertEqual(proceso.returncode, 1, f"--comprobar con un correo distinto debe salir con 1:\n{salida}")
		for ruta in CON_NUMERO:
			with self.subTest(pagina=ruta):
				self.assertIn(ruta, salida, f"--comprobar no nombra {ruta}")
		self.assertIn(self.correo, salida, "--comprobar no dice qué correo encontró")
		self.assertEqual(foto(self.copia), antes, "--comprobar escribió")

	# H-122 criterio 6 · sale con 2, sin escribir, si CONTACTO.correo falta o no tiene forma de correo
	def test_6_sin_correo_o_con_correo_invalido_sale_con_2_sin_escribir(self):
		landing = self.copia / "assets" / "js" / "landing.js"
		original = landing.read_text(encoding="utf-8")
		casos = {
			"sin correo": re.sub(r",\s*correo:'[^']*'", "", original, count=1),
			"sin arroba": original.replace(f"correo:'{self.correo}'", "correo:'no-es-un-correo'"),
			"vacío": original.replace(f"correo:'{self.correo}'", "correo:''"),
		}
		for nombre, texto in casos.items():
			with self.subTest(caso=nombre):
				self.assertNotEqual(texto, original, "El caso no cambió landing.js")
				landing.write_text(texto, encoding="utf-8", newline="\n")
				antes = foto(self.copia)
				for args in ((), ("--comprobar",)):
					proceso = self.correr(*args)
					self.assertEqual(proceso.returncode, 2, f"{nombre} {args}: debe salir con 2\n{proceso.stdout}{proceso.stderr}")
					self.assertIn("correo", (proceso.stdout + proceso.stderr).lower())
				self.assertEqual(foto(self.copia), antes, "El script escribió con un CONTACTO.correo inválido")
		landing.write_text(original, encoding="utf-8", newline="\n")


class TestMutacionDelCorreo(CopiaConCorreo):
	# H-122 criterio 8 · con el script, las pruebas del correo y del sitio sin JS pasan en la copia; 29 copias en 13 páginas
	def test_8_con_el_script_las_pruebas_del_correo_pasan_en_la_copia(self):
		self.cambiar_correo()
		self.sincronizar()
		cambiadas = [r for r in CON_NUMERO if CORREO_NUEVO in self.leer(r)]
		self.assertEqual(len(cambiadas), 13, f"El correo nuevo no llegó a las 13 páginas: {cambiadas}")
		self.assertEqual(self.copias(CORREO_NUEVO), COPIAS_DEL_CORREO)
		self.assertEqual(self.copias(self.correo), 0, "Quedó el correo viejo")
		proceso = self.pruebas_correo()
		self.assertEqual(proceso.returncode, 0, f"test_correo en rojo tras sincronizar:\n{proceso.stderr[-3000:]}")

	# H-122 criterio 8 · control: sin correr el script, test_correo queda en rojo nombrando cada una de las 12 páginas
	# (pasa hoy: confirma que la regla que vigila al script ve cada página)
	def test_8_sin_el_script_test_correo_queda_en_rojo_nombrando_cada_pagina(self):
		self.cambiar_correo()
		proceso = self.pruebas_correo()
		self.assertNotEqual(proceso.returncode, 0, "test_correo quedó en verde con CONTACTO.correo cambiado y el HTML viejo")
		for ruta in CON_NUMERO:
			with self.subTest(pagina=ruta):
				self.assertIn(f"{ruta}:", proceso.stderr, f"El rojo de test_correo no nombra {ruta}")

	# H-122 criterio 9 · el build de la copia sincronizada no publica scripts/ y sale con el correo nuevo
	def test_9_el_build_sale_con_el_correo_nuevo(self):
		self.cambiar_correo()
		self.sincronizar()
		salida = self.tmp / "dist"
		proceso = subprocess.run(
			[sys.executable, str(self.copia / "scripts" / "build_produccion.py"), "--salida", str(salida)],
			cwd=self.copia, env={k: v for k, v in self.entorno().items() if k != "LANZAMIENTO"},
			capture_output=True, text=True, encoding="utf-8",
		)
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
		self.assertFalse((salida / "scripts").exists(), "El build publicó scripts/")
		for ruta in CON_NUMERO:
			html = archivo(salida, ruta).read_text(encoding="utf-8")
			self.assertNotIn(self.correo, html, f"{ruta} publicada con el correo viejo")
			self.assertIn(CORREO_NUEVO, html, f"{ruta} publicada sin el correo nuevo")


# ---------------------------------------------------------------------------------------------------------------------
# [H-124] La regla CORREO no toma nombres de archivo con «@» y el script respeta EXCEPCIONES (por ruta). Datos de prueba
# (logo@2x.png, otra@example.org) solo en la copia temporal; la lista real de EXCEPCIONES sigue vacía.
# ---------------------------------------------------------------------------------------------------------------------
IMAGEN_2X = '<img src="img/logo@2x.png" srcset="img/logo@2x.png 2x, img/hero@3x.JPG 3x">'
OTRA = "otra@example.org"


class CopiaConExcepciones(CopiaConCorreo):
	def agregar(self, ruta: str, fragmento: str) -> None:
		"""Escribe el fragmento justo antes de </body> de esa página de la copia."""
		pagina = archivo(self.copia, ruta)
		texto = pagina.read_text(encoding="utf-8")
		self.assertIn("</body>", texto)
		pagina.write_text(texto.replace("</body>", fragmento + "</body>", 1), encoding="utf-8", newline="\n")

	def excepcion(self, ruta: str, direccion: str) -> None:
		"""Declara la excepción SOLO en el test_correo.py de la copia (el del repo no se toca)."""
		prueba = self.copia / "tests" / "estaticas" / "test_correo.py"
		texto = prueba.read_text(encoding="utf-8")
		nuevo, n = re.subn(r"^EXCEPCIONES: dict\[str, set\[str\]\] = \{\}$", f"EXCEPCIONES: dict[str, set[str]] = {{{ruta!r}: {{{direccion!r}}}}}", texto, count=1, flags=re.M)
		self.assertEqual(n, 1, "No se pudo declarar la excepción en la copia de test_correo.py")
		prueba.write_text(nuevo, encoding="utf-8", newline="\n")


class TestNombresDeArchivoConArroba(CopiaConExcepciones):
	# H-124 criterio 4 · una imagen @2x queda igual byte a byte; las 26 copias cambian y --comprobar sale con 0
	def test_4_no_toca_nombres_de_archivo_con_arroba(self):
		self.agregar("/planes/", IMAGEN_2X)
		self.cambiar_correo()
		self.sincronizar()
		self.assertIn(IMAGEN_2X, self.leer("/planes/"), "El script reescribió o rompió la etiqueta con nombres de archivo @2x")
		self.assertEqual(self.copias(CORREO_NUEVO), COPIAS_DEL_CORREO, "El correo nuevo no quedó en las 29 copias")
		self.assertEqual(self.copias(self.correo), 0, "Quedó el correo viejo")
		proceso = self.correr("--comprobar")
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)

	# H-124 criterio 4 · sin cambiar el correo, el script tampoco toca la imagen y --comprobar no la lista como desfase
	def test_4_comprobar_no_lista_nombres_de_archivo(self):
		self.agregar("/planes/", IMAGEN_2X)
		antes = foto(self.copia)
		proceso = self.correr("--comprobar")
		self.assertEqual(proceso.returncode, 0, f"--comprobar toma un nombre de archivo @2x como correo:\n{proceso.stdout}{proceso.stderr}")
		self.assertEqual(foto(self.copia), antes, "--comprobar escribió")


class TestExcepcionesEnElScript(CopiaConExcepciones):
	def correo_en_la_copia(self) -> subprocess.CompletedProcess:
		"""test_correo de la copia (con su EXCEPCIONES de prueba): la prueba de direcciones, no la de «lista vacía»."""
		return subprocess.run(
			[sys.executable, "-X", "utf8", "-m", "unittest", "tests.estaticas.test_correo.TestCorreoUnico.test_2_toda_direccion_es_la_de_contacto"],
			cwd=self.copia, env=self.entorno(), capture_output=True, text=True, encoding="utf-8",
		)

	def preparar(self, cambiar: bool) -> None:
		self.agregar("/politica-de-datos/", f"<p>{OTRA}</p>")
		self.agregar("/planes/", f"<p>{OTRA}</p>")
		self.excepcion("/politica-de-datos/", OTRA)
		if cambiar:
			self.cambiar_correo()

	def verificar(self, cambiar: bool) -> None:
		self.preparar(cambiar)
		self.sincronizar()
		self.assertIn(f"<p>{OTRA}</p>", self.leer("/politica-de-datos/"), "El script pisó la dirección de EXCEPCIONES en su página")
		planes = self.leer("/planes/")
		self.assertNotIn(OTRA, planes, "La misma dirección en OTRA página debe reescribirse (la excepción es por ruta)")
		proceso = self.correr("--comprobar")
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
		proceso = self.correo_en_la_copia()
		self.assertEqual(proceso.returncode, 0, f"test_correo en rojo en la copia:\n{proceso.stderr[-3000:]}")

	# H-124 criterio 5 · con el correo cambiado, la dirección de EXCEPCIONES no cambia en su página y sí en otra
	def test_5_respeta_la_excepcion_con_el_correo_cambiado(self):
		self.verificar(cambiar=True)

	# H-124 criterio 5 · con el correo sin cambiar, igual
	def test_5_respeta_la_excepcion_con_el_correo_sin_cambiar(self):
		self.verificar(cambiar=False)

	# H-124 criterio 5 · --comprobar no lista la excepción como desfase (sitio sincronizado salvo la excepción)
	def test_5_comprobar_no_lista_la_excepcion(self):
		self.agregar("/politica-de-datos/", f"<p>{OTRA}</p>")
		self.excepcion("/politica-de-datos/", OTRA)
		antes = foto(self.copia)
		proceso = self.correr("--comprobar")
		self.assertEqual(proceso.returncode, 0, f"--comprobar lista la dirección de EXCEPCIONES como desfase:\n{proceso.stdout}{proceso.stderr}")
		self.assertNotIn(OTRA, proceso.stdout + proceso.stderr)
		self.assertEqual(foto(self.copia), antes, "--comprobar escribió")

	# H-124 · #mail-val y #mail-link nunca admiten excepción: siempre son CONTACTO.correo
	def test_5_mail_val_y_mail_link_no_admiten_excepcion(self):
		pagina = archivo(self.copia, "/planes/")
		texto = pagina.read_text(encoding="utf-8")
		self.assertIn(f">{self.correo}<", texto)
		self.excepcion("/planes/", OTRA)
		pagina.write_text(re.sub(r'(id="mail-val"[^>]*>)[^<]*', rf"\g<1>{OTRA}", texto, count=1), encoding="utf-8", newline="\n")
		self.sincronizar()
		val = re.search(r'id="mail-val"[^>]*>([^<]*)', self.leer("/planes/")).group(1)
		self.assertEqual(val.strip(), self.correo, "#mail-val admitió una excepción: debe ser siempre CONTACTO.correo")


if __name__ == "__main__":
	unittest.main()
