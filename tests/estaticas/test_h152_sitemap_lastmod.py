"""El sitemap lleva la fecha real de cada página (H-152, univia-landing#152, criterios 6 a 9 · opción 1).

Contrato que fijan estas pruebas (el verde lo sigue):
- Artículos (`blog/<slug>/index.html`): su fecha es el `dateModified` del nodo `BlogPosting` del JSON-LD (va dentro de `@graph`).
- Las otras 6 páginas (inicio, planes, plataforma, nosotros, blog, política de datos): la declaran en el `<head>` con
  `<meta property="og:updated_time" content="AAAA-MM-DD">`, una sola vez.
- Con LANZAMIENTO=1, el `lastmod` de cada URL de `sitemap.xml` es esa fecha. Si una página no la tiene o está mal
  formada, el build sale con código distinto de 0 y escribe `<archivo>:` (como con lead.js). Sin LANZAMIENTO no la exige.
- `tests/estaticas/h152_fechas.json` registra, por ruta pública (`/`, `/planes/`, …), `{"fecha": …, "huella": …}`.
  La huella es `huella()`: sha256 del contenido de `<main>…</main>` con los espacios normalizados; en inicio y planes
  suma el bloque de oferta de `assets/js/landing.js` (`PLANES`, `implementacion` y `BOLSAS`: sus cifras se escriben con
  JavaScript).
- `python scripts/fechas_paginas.py --actualizar` regenera ese archivo (puede importar `huella()` de este módulo).

Todo lo que muta páginas trabaja sobre copias temporales: nunca toca el repo ni `dist/`.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from tests.estaticas import sitio

REPO = sitio.RAIZ
DOMINIO = "https://univiatech.com"
REGISTRO = Path("tests") / "estaticas" / "h152_fechas.json"
COMANDO = "python scripts/fechas_paginas.py --actualizar"
CON_PLANES = ("/", "/planes/")
META = re.compile(r'<meta property="og:updated_time" content="([^"]*)">')
MAIN = re.compile(r"<main\b[^>]*>(.*?)</main>", re.S)
# De `var PLANES=[` hasta antes de `window.__univia=`: PLANES, `implementacion` y BOLSAS (todo lo que da cifras).
PLANES = re.compile(r"var PLANES=\[.*?(?=\n\s*window\.__univia=)", re.S)
URL = re.compile(r"<url>\s*<loc>([^<]*)</loc>(?:\s*<lastmod>([^<]*)</lastmod>)?\s*</url>")


def hoy_ec() -> str:
	"""La fecha de hoy en Ecuador (UTC-5, sin horario de verano)."""
	return datetime.now(timezone(timedelta(hours=-5))).date().isoformat()


def rutas() -> list[str]:
	return [sitio.ruta(p) for p in sitio.paginas()]


def archivo(ruta: str) -> str:
	return f"{ruta.strip('/')}/index.html".lstrip("/")


def es_articulo(ruta: str) -> bool:
	return ruta.startswith("/blog/") and ruta != "/blog/"


def texto_de(raiz: Path, ruta: str) -> str:
	return (raiz / archivo(ruta)).read_text(encoding="utf-8")


def fecha_valida(valor: str | None) -> bool:
	if not valor or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", valor):
		return False
	try:
		date.fromisoformat(valor)
	except ValueError:
		return False
	return True


def fecha_declarada(raiz: Path, ruta: str) -> str | None:
	"""La fecha que declara la página (sin validar), o None si no declara exactamente una."""
	texto = texto_de(raiz, ruta)
	if es_articulo(ruta):
		bloques = [json.loads(b) for b in sitio.JSON_LD.findall(texto)]
		nodos = [n for b in bloques for n in b.get("@graph", [b])]
		halladas = [n.get("dateModified") for n in nodos if n.get("@type") == "BlogPosting"]
	else:
		halladas = META.findall(texto)
	return halladas[0] if len(halladas) == 1 else None


def huella(raiz: Path, ruta: str) -> str:
	"""sha256 del contenido principal de la página (y de `PLANES` en inicio y planes), sin importar los espacios."""
	main = MAIN.findall(texto_de(raiz, ruta))
	if len(main) != 1:
		raise AssertionError(f"{archivo(ruta)}: se esperaba un solo <main>, hay {len(main)}")
	partes = main
	if ruta in CON_PLANES:
		planes = PLANES.search((raiz / "assets" / "js" / "landing.js").read_text(encoding="utf-8"))
		if not planes:
			raise AssertionError("No se encontró `var PLANES=[...]` en assets/js/landing.js")
		partes = main + [planes.group(0)]
	return hashlib.sha256("\n".join(" ".join(p.split()) for p in partes).encode("utf-8")).hexdigest()


def problemas_de_fechas(raiz: Path, registro: dict) -> list[str]:
	"""Lo que hay que corregir, página por página (criterio 9)."""
	problemas = []
	for ruta in rutas():
		nombre, fecha, anotada = archivo(ruta), fecha_declarada(raiz, ruta), registro.get(ruta)
		if not fecha_valida(fecha):
			problemas.append(f"{nombre}: no declara una fecha AAAA-MM-DD válida (declara {fecha!r})")
		elif not anotada:
			problemas.append(f"{nombre}: no está en {REGISTRO.as_posix()}; corre `{COMANDO}`")
		elif huella(raiz, ruta) != anotada.get("huella") and fecha == anotada.get("fecha") and fecha != hoy_ec():
			problemas.append(f"{nombre}: cambió el contenido principal y la fecha sigue en {fecha}; actualiza la fecha de la página y corre `{COMANDO}`")
		elif fecha != anotada.get("fecha"):
			problemas.append(f"{nombre}: declara {fecha} y el registro dice {anotada.get('fecha')}; corre `{COMANDO}`")
		elif huella(raiz, ruta) != anotada.get("huella"):
			problemas.append(f"{nombre}: la huella no coincide; corre `{COMANDO}`")
	return problemas


def fechas_de_prueba() -> dict[str, str]:
	"""Una fecha distinta por página, todas lejos de hoy (criterio 7)."""
	return {r: (date(2001, 1, 1) + timedelta(days=40 * i)).isoformat() for i, r in enumerate(rutas())}


def poner_fecha(raiz: Path, ruta: str, valor: str | None) -> None:
	"""Declara `valor` como fecha de la página de la copia; con None se la quita."""
	texto = texto_de(raiz, ruta)
	if es_articulo(ruta):
		if valor is None:
			nuevo = texto.replace('"dateModified"', '"sinDateModified"')
		else:
			nuevo = re.sub(r'("dateModified":\s*")[^"]*(")', rf"\g<1>{valor}\g<2>", texto)
	else:
		nuevo = META.sub("", texto)
		if valor is not None:
			nuevo = nuevo.replace("<head>", f'<head>\n<meta property="og:updated_time" content="{valor}">', 1)
	(raiz / archivo(ruta)).write_text(nuevo, encoding="utf-8", newline="\n")


def correr(raiz: Path, *args: str, lanzamiento: bool = False) -> subprocess.CompletedProcess:
	env = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
	env.pop("LANZAMIENTO", None)
	if lanzamiento:
		env["LANZAMIENTO"] = "1"
	return subprocess.run([sys.executable, *args], cwd=raiz, env=env, capture_output=True, text=True, encoding="utf-8")


def construir(raiz: Path, salida: Path, lanzamiento: bool = True) -> subprocess.CompletedProcess:
	return correr(raiz, str(raiz / "scripts" / "build_produccion.py"), "--salida", str(salida), lanzamiento=lanzamiento)


def sitemap(salida: Path) -> dict[str, str]:
	"""{ruta pública: lastmod} del `sitemap.xml` generado."""
	xml = (salida / "sitemap.xml").read_text(encoding="utf-8")
	return {loc.removeprefix(DOMINIO): lastmod for loc, lastmod in URL.findall(xml)}


class Copia(unittest.TestCase):
	"""Copia temporal mínima: las 13 páginas, `landing.js`, `scripts/` y `tests/`."""

	def setUp(self):
		tmp = tempfile.TemporaryDirectory()
		self.addCleanup(tmp.cleanup)
		self.copia = Path(tmp.name) / "sitio"
		self.salida = Path(tmp.name) / "salida"
		for carpeta in ("scripts", "tests"):
			shutil.copytree(REPO / carpeta, self.copia / carpeta, ignore=shutil.ignore_patterns("__pycache__"))
		for origen in (*sitio.paginas(), REPO / "assets" / "js" / "landing.js"):
			destino = self.copia / origen.relative_to(REPO)
			destino.parent.mkdir(parents=True, exist_ok=True)
			shutil.copy2(origen, destino)

	def fechar(self) -> dict[str, str]:
		fechas = fechas_de_prueba()
		for ruta, fecha in fechas.items():
			poner_fecha(self.copia, ruta, fecha)
		return fechas


class TestSitemapDelRepo(unittest.TestCase):
	# RN-7 · H-152 (criterio 6)
	def test_el_lastmod_de_las_13_paginas_es_la_fecha_que_declara_cada_una(self):
		with tempfile.TemporaryDirectory() as tmp:
			salida = Path(tmp) / "sitio"
			proceso = construir(REPO, salida)
			self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
			publicado = sitemap(salida)
		self.assertEqual(len(rutas()), 13)
		self.assertEqual(publicado, {r: fecha_declarada(REPO, r) for r in rutas()})


class TestSitemapNoDependeDelDia(Copia):
	# RN-7 · H-152 (criterio 7): con 13 fechas distintas y ninguna de hoy, un lastmod sacado del reloj no puede coincidir
	def test_el_sitemap_sale_solo_de_las_fechas_declaradas(self):
		fechas = self.fechar()
		self.assertEqual(len(set(fechas.values())), 13)
		self.assertNotIn(date.today().isoformat(), fechas.values())
		proceso = construir(self.copia, self.salida)
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
		self.assertEqual(sitemap(self.salida), fechas)


class TestElBuildExigeLaFecha(Copia):
	def debe_fallar_nombrando(self, ruta: str, valor: str | None):
		original = texto_de(self.copia, ruta)
		poner_fecha(self.copia, ruta, valor)
		try:
			proceso = construir(self.copia, self.salida)
		finally:
			(self.copia / archivo(ruta)).write_text(original, encoding="utf-8", newline="\n")
		salida = proceso.stdout + proceso.stderr
		self.assertNotEqual(proceso.returncode, 0, f"El build de lanzamiento dejó pasar {archivo(ruta)} con fecha {valor!r}")
		self.assertNotIn("Traceback", salida)
		self.assertRegex(salida, rf"(?<![\w/-]){re.escape(archivo(ruta))}:", f"El error no nombra la página: {salida}")

	# Resguardo (pasa también hoy): con las 13 fechas puestas el build construye; los fallos de abajo son por la fecha
	def test_la_copia_con_fechas_validas_construye(self):
		self.fechar()
		proceso = construir(self.copia, self.salida)
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)

	# RN-7 · H-152 (criterio 8)
	def test_falla_en_cada_pagina_sin_fecha(self):
		self.fechar()
		for ruta in rutas():
			with self.subTest(pagina=ruta):
				self.debe_fallar_nombrando(ruta, None)

	# RN-7 · H-152 (criterio 8)
	def test_falla_en_cada_pagina_con_la_fecha_mal_formada(self):
		self.fechar()
		for ruta in rutas():
			with self.subTest(pagina=ruta):
				self.debe_fallar_nombrando(ruta, "23/12/2026")

	# RN-7 · H-152 (criterio 8): vacía, con forma correcta pero imposible, y con hora
	def test_falla_con_otras_fechas_invalidas(self):
		self.fechar()
		for ruta in ("/planes/", "/blog/que-es-el-ats/"):
			for valor in ("", "2026-13-40", "2026-12-23T10:00:00"):
				with self.subTest(pagina=ruta, fecha=valor):
					self.debe_fallar_nombrando(ruta, valor)

	# Resguardo (pasa también hoy) · H-152 (criterio 8): sin LANZAMIENTO no se exige, la publicación de hoy no se rompe
	def test_sin_lanzamiento_no_exige_la_fecha(self):
		for ruta in rutas():
			poner_fecha(self.copia, ruta, None)
		proceso = construir(self.copia, self.salida, lanzamiento=False)
		self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)


class TestFechasAlDia(unittest.TestCase):
	# RN-2 · H-152 (criterio 9): esta es la vigilancia sobre el repo real
	def test_ninguna_pagina_cambio_sin_actualizar_su_fecha(self):
		ruta_registro = REPO / REGISTRO
		registro = json.loads(ruta_registro.read_text(encoding="utf-8")) if ruta_registro.exists() else {}
		problemas = problemas_de_fechas(REPO, registro)
		self.assertEqual(problemas, [], "\n" + "\n".join(problemas))


class TestLaVigilanciaDetectaCambios(Copia):
	def registrar(self) -> dict:
		return {r: {"fecha": fecha_declarada(self.copia, r), "huella": huella(self.copia, r)} for r in rutas()}

	def sembrar(self, relativo: str, viejo: str, nuevo: str):
		destino = self.copia / relativo
		texto = destino.read_text(encoding="utf-8")
		self.assertIn(viejo, texto)
		destino.write_text(texto.replace(viejo, nuevo, 1), encoding="utf-8", newline="\n")

	# Resguardo de la propia vigilancia (pasa también hoy) · H-152 (criterio 9)
	def test_un_cambio_en_main_sin_tocar_la_fecha_se_detecta_y_nombra_la_pagina(self):
		self.fechar()
		registro = self.registrar()
		self.assertEqual(problemas_de_fechas(self.copia, registro), [])
		self.sembrar("nosotros/index.html", "</main>", "<p>Cambio sembrado</p></main>")
		problemas = problemas_de_fechas(self.copia, registro)
		self.assertEqual(len(problemas), 1, problemas)
		self.assertTrue(problemas[0].startswith("nosotros/index.html: cambió el contenido principal"), problemas)
		self.assertIn(COMANDO, problemas[0])

	# Resguardo (pasa también hoy) · H-152 (criterio 9): un cambio en PLANES obliga en inicio y planes
	def test_un_cambio_en_planes_se_detecta_en_inicio_y_planes(self):
		self.fechar()
		registro = self.registrar()
		self.sembrar("assets/js/landing.js", "var PLANES=[", "var PLANES=[ /* cambio sembrado */")
		nombradas = sorted(p.split(":")[0] for p in problemas_de_fechas(self.copia, registro))
		self.assertEqual(nombradas, ["index.html", "planes/index.html"])

	# Resguardo (pasa también hoy) · H-152 (criterio 9): espacios, <head> y pie no cuentan como modificación
	def test_espacios_head_y_pie_no_obligan_a_cambiar_la_fecha(self):
		self.fechar()
		registro = self.registrar()
		self.sembrar("nosotros/index.html", "</head>", '<meta name="sembrado" content="x"></head>')
		self.sembrar("nosotros/index.html", "</main>", "\n\n   </main>")
		self.sembrar("nosotros/index.html", "</body>", "<p>fuera de main</p></body>")
		self.assertEqual(problemas_de_fechas(self.copia, registro), [])

	# H-152 (criterio 9): el comando que dice el mensaje de fallo existe y deja el registro al día
	def test_el_comando_de_actualizar_regenera_el_registro(self):
		self.fechar()
		(self.copia / REGISTRO).unlink(missing_ok=True)
		proceso = correr(self.copia, "scripts/fechas_paginas.py", "--actualizar")
		self.assertEqual(proceso.returncode, 0, f"`{COMANDO}` falló: {proceso.stdout}{proceso.stderr}")
		self.assertTrue((self.copia / REGISTRO).exists(), f"no escribió {REGISTRO.as_posix()}")
		registro = json.loads((self.copia / REGISTRO).read_text(encoding="utf-8"))
		self.assertEqual(sorted(registro), sorted(rutas()))
		self.assertEqual(problemas_de_fechas(self.copia, registro), [])


if __name__ == "__main__":
	unittest.main()
