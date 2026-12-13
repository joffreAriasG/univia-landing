"""El correo de contacto de todo el sitio sale de CONTACTO (H-122, univia-landing#122 · RN-1 · ADR 0003).

Escenarios: specs/spec/escenarios/whatsapp.feature «el correo se cambia en un solo lugar» y, por analogía,
«WhatsApp sin JS en inicio, planes y plataforma» (repo privado univia-landing-specs).

Toda dirección de correo que aparece en las páginas (texto, `mailto:`, `email` del JSON-LD y texto del `FAQPage`) debe
ser la de `CONTACTO.correo`. El correo se lee con `sitio.contacto()`, nunca se escribe aquí. La regla de qué es «un
correo» (`CORREO`) es la misma que usa `scripts/sincronizar_contacto.py` (criterio 3), como `NUMERO_WA` en H-100.
Las pruebas de la carpeta `tests/navegador/` no se tocan: el dato de prueba del formulario.
"""

import html
import importlib.util
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from tests.estaticas import sitio
from tests.estaticas.test_publicacion import construir
from tests.estaticas.test_whatsapp_sin_js import PAGINAS, encode_uri_component, pagina

# [H-122] Una dirección de correo: algo antes de la «@» (así «@type» y «@context» del JSON-LD no cuentan) y un dominio con punto.
# [H-124] Estricta: el final no es una extensión de archivo (logo@2x.png no es un correo) y termina en límite (sin pedazos).
CORREO = re.compile(
	r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*"
	r"\.(?!(?i:png|jpe?g|webp|gif|svg|avif|ico|woff2?|ttf|otf|eot|css|js|mjs|json|map|html?|xml|txt|pdf|mp4|webm|mp3)(?![A-Za-z0-9]))"
	r"[A-Za-z]{2,}(?![A-Za-z0-9\-]|\.[A-Za-z0-9])"
)
# [H-122] criterio 2: direcciones que SÍ pueden ser distintas de CONTACTO.correo, por ruta pública. Hoy: ninguna.
EXCEPCIONES: dict[str, set[str]] = {}
ASUNTO = re.compile(
	r"getElementById\('mail-link'\)\.href='mailto:'\+CONTACTO\.correo\+'\?subject='\+encodeURIComponent\('([^']*)'\)"
)
SCRIPT = sitio.RAIZ / "scripts" / "sincronizar_contacto.py"


def correos_de(texto: str) -> list[str]:
	return CORREO.findall(texto)


def atributo_de(camino: str, id_: str, atributo: str) -> str | None:
	"""Valor del atributo del elemento con ese id (entidades resueltas); None si no existe el elemento o el atributo."""
	etiqueta = re.search(rf"<\w+\b[^>]*\bid=\"{id_}\"[^>]*>", sitio.leer(pagina(camino)), re.S)
	if not etiqueta:
		return None
	valor = re.search(rf'\b{atributo}="([^"]*)"', etiqueta.group(0))
	return html.unescape(valor.group(1)) if valor else None


def texto_del_elemento(camino: str, id_: str) -> str | None:
	m = re.search(rf'<(\w+)\b[^>]*\bid="{id_}"[^>]*>(.*?)</\1>', sitio.leer(pagina(camino)), re.S)
	return html.unescape(re.sub(r"<[^>]+>", "", m.group(2))) if m else None


class TestCorreoUnico(unittest.TestCase):
	maxDiff = None  # el rojo nombra cada página y cada dirección

	# RN-1 · ADR 0003 · H-122 criterio 2 · «el correo se cambia en un solo lugar»
	def test_2_toda_direccion_es_la_de_contacto(self):
		correo = sitio.contacto()["correo"]
		hallados = [(sitio.ruta(p), c) for p in sitio.paginas() for c in correos_de(sitio.leer(p))]
		self.assertTrue(hallados, "No se encontró ningún correo en las páginas")
		otros = [f"{ruta}: {c}" for ruta, c in hallados if c != correo and c not in EXCEPCIONES.get(ruta, set())]
		self.assertEqual(otros, [], f"Direcciones de correo distintas de CONTACTO.correo ({correo})")

	# H-122 criterio 2 · las 12 páginas traen el correo (si la regla dejara de verlo, la prueba anterior no vigilaría nada)
	def test_2_las_13_paginas_traen_el_correo(self):
		correo = sitio.contacto()["correo"]
		sin = [sitio.ruta(p) for p in sitio.paginas() if correo not in sitio.leer(p)]
		self.assertEqual(len(sitio.paginas()), 13)  # [H-NOS] 12 + /nosotros/
		self.assertEqual(sin, [], "Páginas sin el correo de CONTACTO")

	# H-122 criterio 2 · control positivo: la regla ve el texto, el mailto, el JSON-LD y el FAQ, y no ve «@type»
	def test_2_la_regla_detecta_cada_forma(self):
		formas = {
			"texto": "Escríbenos a otro.nombre@example.org y te respondemos.",
			"mailto": '<a href="mailto:ventas@ejemplo.com.ec?subject=Hola">',
			"JSON-LD email": '{"@type":"Organization","email":"info@ejemplo.com"}',
			"texto del FAQ": '"text": "Sí, escríbenos a datos@ejemplo.com y te respondemos"',
		}
		for nombre, texto in formas.items():
			with self.subTest(forma=nombre):
				self.assertEqual(len(correos_de(texto)), 1, f"La regla no vio el correo en la forma {nombre!r}: {texto!r}")
		self.assertEqual(correos_de('{"@context":"https://schema.org","@type":"FAQPage","@id":"x"}'), [])

	# H-122 criterio 2 · «una lista explícita de excepciones existe y hoy está vacía»
	def test_2_sin_excepciones(self):
		self.assertEqual(EXCEPCIONES, {}, "Hay excepciones al correo único: cada una debe aprobarse en una historia")

	# H-122 criterio 3 · esta prueba no escribe el correo: lo lee de CONTACTO
	def test_3_la_prueba_no_escribe_el_correo(self):
		correo = sitio.contacto()["correo"]
		self.assertNotIn(correo, Path(__file__).read_text(encoding="utf-8"), "test_correo.py escribe el correo en vez de leerlo de CONTACTO")

	# H-122 criterio 3 · el script y la prueba comparten UNA regla de qué es «un correo»
	def test_3_el_script_usa_la_misma_regla_de_correo(self):
		self.assertTrue(SCRIPT.exists(), "No existe scripts/sincronizar_contacto.py")
		spec = importlib.util.spec_from_file_location("sincronizar_contacto_h122", SCRIPT)
		modulo = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(modulo)
		self.assertTrue(hasattr(modulo, "CORREO"), "scripts/sincronizar_contacto.py no define CORREO (la regla compartida con test_correo)")
		self.assertIs(modulo.CORREO, CORREO, "El script y test_correo.py deben compartir la misma regla CORREO, no copiarla")


class TestReglaEstricta(unittest.TestCase):
	"""[H-124] La regla CORREO no toma nombres de archivo con «@» ni devuelve pedazos de una dirección."""

	# RN-1 · ADR 0003 · H-124 criterio 1 · control negativo: ningún nombre de archivo con «@» es un correo
	def test_1_la_regla_no_ve_nombres_de_archivo(self):
		archivos = {
			"src": '<img src="logo@2x.png">',
			"srcset": '<img srcset="img/hero@2x.webp 2x, hero@3x.JPG 3x">',
			"url() de CSS": "background:url(fondo@2x.jpg)",
			"fuente": '<link href="fuentes/x@1.woff2">',
		}
		for nombre, texto in archivos.items():
			with self.subTest(forma=nombre):
				self.assertEqual(correos_de(texto), [], f"La regla toma un nombre de archivo como correo en {nombre!r}: {texto!r}")

	# H-124 criterio 1 · control positivo: sigue viendo exactamente 1 en cada forma real (también con TLD cortos y con .ec)
	def test_1_la_regla_sigue_viendo_los_correos_reales(self):
		formas = {
			"texto": "Escríbenos a otro.nombre@example.org y te respondemos.",
			"mailto con asunto": '<a href="mailto:ventas@ejemplo.com.ec?subject=Hola%20Univia">',
			"JSON-LD email": '{"@type":"Organization","email":"info@ejemplo.com"}',
			"texto del FAQ": '"text": "Sí, escríbenos a datos@ejemplo.com y te respondemos"',
			"TLD corto": "a@b.co",
			"con punto final de frase": "Escribe a datos@ejemplo.com.",
		}
		for nombre, texto in formas.items():
			with self.subTest(forma=nombre):
				self.assertEqual(len(correos_de(texto)), 1, f"La regla no vio exactamente 1 correo en {nombre!r}: {texto!r} -> {correos_de(texto)}")
		self.assertEqual(correos_de('{"@context":"https://schema.org","@type":"FAQPage","@id":"x"}'), [])

	# H-124 criterio 2 · sin coincidencias truncadas: o ve la dirección completa o no ve nada
	def test_2_la_regla_no_devuelve_pedazos_de_una_direccion(self):
		for ficha in ("x@1.woff2", "a@b.comx2", "datos@ejemplo.comx2", "fuentes/x@1.woff2"):
			for texto in (ficha, f'href="{ficha}"', f"escribe a {ficha} ahora"):
				with self.subTest(texto=texto):
					trozos = [c for c in correos_de(texto) if c not in ficha.split("/")[-1:] ]
					self.assertEqual(trozos, [], f"La regla devuelve un pedazo de {ficha!r}: {correos_de(texto)}")

	# H-124 criterio 3 · guarda: la regla encuentra las mismas 26 direcciones en las 12 páginas, todas la de CONTACTO
	def test_3_la_regla_estricta_sigue_viendo_las_29_copias(self):
		correo = sitio.contacto()["correo"]
		hallados = [c for p in sitio.paginas() for c in correos_de(sitio.leer(p))]
		# [H-NOS] 26 de las 12 páginas + 3 de /nosotros/ (#mail-val, #mail-link, #foot-contact)
		self.assertEqual(len(hallados), 29, "La regla ya no ve las 29 direcciones de las 13 páginas")
		self.assertEqual({c for c in hallados}, {correo})

	# H-124 criterio 6 · el script importa EXCEPCIONES de test_correo (el mismo objeto), no una copia
	def test_6_el_script_usa_las_mismas_excepciones(self):
		self.assertTrue(SCRIPT.exists(), "No existe scripts/sincronizar_contacto.py")
		spec = importlib.util.spec_from_file_location("sincronizar_contacto_h124", SCRIPT)
		modulo = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(modulo)
		self.assertTrue(hasattr(modulo, "EXCEPCIONES"), "scripts/sincronizar_contacto.py no define EXCEPCIONES (la lista compartida con test_correo)")
		self.assertIs(modulo.EXCEPCIONES, EXCEPCIONES, "El script y test_correo.py deben compartir la misma EXCEPCIONES, no copiarla")


class TestCorreoSinJS(unittest.TestCase):
	# H-122 criterio 5 · whatsapp.feature «WhatsApp sin JS…» por analogía: la tarjeta «Correo» ya viene en el HTML
	def test_5_mail_val_con_el_correo(self):
		correo = sitio.contacto()["correo"]
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				texto = texto_del_elemento(camino, "mail-val")
				self.assertIsNotNone(texto, f"{camino}: no hay #mail-val")
				self.assertEqual(texto.strip(), correo, f"{camino}: #mail-val dice {texto!r} en el HTML")

	# H-122 criterio 5 · #mail-link abre `mailto:<correo>?subject=<asunto de landing.js>` sin JS
	def test_5_mail_link_con_mailto_y_asunto(self):
		asunto = ASUNTO.search(sitio.landing_js())
		self.assertIsNotNone(asunto, "No se encontró el asunto del mailto de #mail-link en assets/js/landing.js")
		esperado = f"mailto:{sitio.contacto()['correo']}?subject={encode_uri_component(asunto.group(1))}"
		for camino in PAGINAS:
			with self.subTest(pagina=camino):
				self.assertEqual(atributo_de(camino, "mail-link", "href"), esperado, f"{camino}: #mail-link sin el mailto en el HTML")


class TestDocumentacion(unittest.TestCase):
	# H-122 criterio 1 · el docstring del script explica el cambio del correo (la revisión fina es a mano, del revisor)
	def test_1_el_docstring_del_script_explica_el_correo(self):
		self.assertTrue(SCRIPT.exists())
		doc = SCRIPT.read_text(encoding="utf-8").split('"""')[1]
		for palabra in ("CONTACTO.correo", "correo", "mailto"):
			self.assertIn(palabra, doc, f"El docstring de scripts/sincronizar_contacto.py no menciona {palabra!r} (H-122)")

	# H-122 criterio 1 · el README ya no dice que el correo se escribe a mano
	def test_1_el_readme_explica_el_correo(self):
		readme = (sitio.RAIZ / "README.md").read_text(encoding="utf-8")
		self.assertIn("CONTACTO.correo", readme, "El README no explica cómo cambiar el correo (CONTACTO.correo + el script)")
		self.assertNotIn("correo del pie sigue escrito a mano", readme, "El README aún dice que el correo se escribe a mano")

	# H-124 criterio 8 · el docstring dice que los nombres de archivo con «@» no cuentan y que se respeta EXCEPCIONES
	def test_8_el_docstring_explica_archivos_con_arroba_y_excepciones(self):
		self.assertTrue(SCRIPT.exists())
		doc = SCRIPT.read_text(encoding="utf-8").split('"""')[1]
		self.assertIn("EXCEPCIONES", doc, "El docstring de scripts/sincronizar_contacto.py no menciona EXCEPCIONES (H-124)")
		lineas = [l for l in doc.splitlines() if "@" in l and "archivo" in l.lower()]
		self.assertTrue(lineas, "El docstring no dice que los nombres de archivo con «@» no cuentan como correo (H-124)")


class TestBuild(unittest.TestCase):
	# H-122 criterio 9 · publicacion.feature · el build no publica el script y sale con el mismo correo que el repo
	def test_9_el_build_sale_con_el_correo_y_sin_el_script(self):
		correo = sitio.contacto()["correo"]
		with tempfile.TemporaryDirectory() as tmp:
			salida = Path(tmp) / "sitio"
			proceso = construir(salida)
			self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
			self.assertFalse((salida / "scripts").exists(), "El build publica scripts/")
			self.assertEqual(list(salida.rglob("sincronizar_contacto.py")), [])
			paginas = sorted(salida.rglob("index.html"))
			self.assertEqual(len(paginas), 13)
			otros = [
				f"{p.parent.relative_to(salida).as_posix()}: {c}"
				for p in paginas for c in correos_de(p.read_text(encoding="utf-8")) if c != correo
			]
			self.assertEqual(otros, [], f"El build sale con correos distintos de CONTACTO.correo ({correo})")
			# 13 páginas con el correo (H-122: 26 copias; H-NOS suma 3)
			total = sum(p.read_text(encoding="utf-8").count(correo) for p in paginas)
			self.assertEqual(total, 29, "El build no trae las 29 copias del correo")


if __name__ == "__main__":
	unittest.main()
