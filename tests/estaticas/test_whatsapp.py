"""Un solo número de WhatsApp en todo el sitio (H-36 criterio 4, H-100 · RN-1 · ADR 0003).

Escenarios: specs/spec/escenarios/whatsapp.feature «un solo número de WhatsApp en todo el sitio», «el número visible
es el mismo» y «el número de contacto es el oficial» (repo privado univia-landing-specs).
"""

import re
import unittest
from pathlib import Path

from tests.estaticas import sitio

# [H-100] criterio 3: las cuatro formas de enlace a WhatsApp con número: wa.me/<n>, wa.me/+<n> (o %2B),
# api.whatsapp.com/send?phone=<n> y whatsapp://send?phone=<n> (phone puede no ser el primer parámetro).
NUMERO_WA = re.compile(
	r"(?:wa\.me/|(?:api\.whatsapp\.com|whatsapp:/)/send/?\?(?:[^\"'<>\s]*?(?:&amp;|&))?phone=)(?:\+|%2B)?(\d+)", re.I
)
# [H-100] criterio 5: un teléfono de Ecuador escrito a la vista: «+593 99 111 2222», «+593-99-111-2222», «+593991112222».
TELEFONO = re.compile(r"\+\s?593(?:[\s.\-]?\d){6,10}")
BANDA_FINAL = re.compile(r'<section class="cta-band">(.*?)</section>', re.S)
FLOTANTE = re.compile(r'<a class="wa-float[^"]*" href="([^"]*)"')


def solo_digitos(texto: str) -> str:
	return re.sub(r"\D", "", texto)


def sin_json_ld(html: str) -> str:
	return sitio.JSON_LD.sub("", html)


def telefonos_json_ld(dato) -> list[str]:
	"""Todos los valores `telephone` del JSON-LD, a cualquier profundidad (Organization, contactPoint…)."""
	if isinstance(dato, dict):
		return [str(v) for k, v in dato.items() if k == "telephone"] + [
			t for k, v in dato.items() if k != "telephone" for t in telefonos_json_ld(v)
		]
	if isinstance(dato, list):
		return [t for d in dato for t in telefonos_json_ld(d)]
	return []


def paginas_del_blog():
	return [p for p in sitio.paginas() if sitio.ruta(p).startswith("/blog/")]


class TestNumeroUnico(unittest.TestCase):
	maxDiff = None  # H-108 M6: el rojo nombra cada página

	# RN-1 · ADR 0003 · H-36 criterio 4 · H-100 criterio 3
	def test_todo_enlace_de_whatsapp_usa_el_numero_de_contacto(self):
		numero = sitio.contacto()["whatsapp"]
		hallados = [(sitio.ruta(p), n) for p in sitio.paginas() for n in NUMERO_WA.findall(sitio.leer(p))]
		self.assertTrue(hallados, "No se encontró ningún enlace de WhatsApp con número en las páginas")
		otros = [f"{ruta}: {n}" for ruta, n in hallados if n != numero]
		self.assertEqual(otros, [], f"Enlaces de WhatsApp con un número distinto de CONTACTO.whatsapp ({numero})")

	# H-100 criterio 3 · control positivo: la regla ve cada forma de enlace, y no ve «compartir» sin número
	def test_la_regla_detecta_cada_forma_de_enlace(self):
		formas = {
			'href="https://wa.me/593911111111?text=x"': ["593911111111"],
			'href="https://wa.me/+593911111111?text=x"': ["593911111111"],
			'href="https://wa.me/%2B593911111111"': ["593911111111"],
			'href="https://api.whatsapp.com/send?phone=593911111111&text=x"': ["593911111111"],
			'href="https://api.whatsapp.com/send/?phone=+593911111111"': ["593911111111"],
			'href="https://api.whatsapp.com/send?text=x&amp;phone=593911111111"': ["593911111111"],
			'href="whatsapp://send?phone=593911111111&text=x"': ["593911111111"],
			'href="https://wa.me/?text=Mira%20esto"': [],
		}
		for enlace, esperado in formas.items():
			with self.subTest(enlace=enlace):
				self.assertEqual(NUMERO_WA.findall(enlace), esperado)

	# H-100 criterio 4 · whatsapp.feature «WhatsApp desde el blog»: la regla de arriba no pasa por estar vacía
	def test_blog_tiene_whatsapp_en_banda_final_y_flotante(self):
		numero = sitio.contacto()["whatsapp"]
		paginas = paginas_del_blog()
		self.assertEqual(len(paginas), 8, "Se esperaban el índice del blog y 7 artículos")
		for p in paginas:
			html = sitio.leer(p)
			with self.subTest(pagina=sitio.ruta(p), donde="banda final"):
				banda = BANDA_FINAL.findall(html)
				self.assertTrue(banda, "La página no tiene la banda final (section.cta-band)")
				self.assertIn(f"wa.me/{numero}", banda[-1], f"La banda final no lleva wa.me/{numero}")
			with self.subTest(pagina=sitio.ruta(p), donde=".wa-float"):
				flotante = FLOTANTE.findall(html)
				self.assertTrue(flotante, "La página no tiene el botón flotante .wa-float con href")
				self.assertTrue(
					all(f"wa.me/{numero}" in h for h in flotante), f"El .wa-float no apunta a wa.me/{numero}: {flotante}"
				)


class TestNumeroVisible(unittest.TestCase):
	maxDiff = None  # H-108 M6: el rojo nombra cada página

	# H-100 criterio 2 · whatsapp.feature «el número visible es el mismo»
	def test_whatsapp_visible_es_el_mismo_numero(self):
		c = sitio.contacto()
		self.assertEqual(
			re.sub(r"[\s+\-]", "", c["whatsappVisible"]),
			c["whatsapp"],
			f"CONTACTO.whatsappVisible ({c['whatsappVisible']!r}) no es el mismo número que CONTACTO.whatsapp",
		)

	# H-100 criterio 5 · pies del blog, «Teléfono» y pie de la política de datos
	def test_todo_telefono_a_la_vista_es_el_de_contacto(self):
		c = sitio.contacto()
		visible = " ".join(c["whatsappVisible"].split())
		hallados = {sitio.ruta(p): TELEFONO.findall(sin_json_ld(sitio.leer(p))) for p in sitio.paginas()}
		otros = [
			f"{ruta}: {t!r}"
			for ruta, telefonos in hallados.items()
			for t in telefonos
			if " ".join(t.split()) != visible or solo_digitos(t) != c["whatsapp"]
		]
		self.assertEqual(otros, [], f"Teléfonos a la vista distintos de CONTACTO ({visible} / {c['whatsapp']})")
		# Que no pase vacía: los 8 pies del blog y los 2 de la política de datos (Teléfono y pie).
		for p in paginas_del_blog():
			self.assertGreaterEqual(len(hallados[sitio.ruta(p)]), 1, f"{sitio.ruta(p)}: el pie no muestra el teléfono")
		self.assertGreaterEqual(len(hallados["/politica-de-datos/"]), 2, "La política de datos debe mostrar el teléfono dos veces")

	# H-100 criterio 5 · `telephone` del JSON-LD (Joffre, parada 1: siempre es el número de WhatsApp)
	def test_telephone_del_json_ld_es_el_de_contacto(self):
		esperado = "+" + sitio.contacto()["whatsapp"]
		hallados = {sitio.ruta(p): [t for b in sitio.json_ld(p) for t in telefonos_json_ld(b)] for p in sitio.paginas()}
		otros = [f"{ruta}: {t!r}" for ruta, ts in hallados.items() for t in ts if t != esperado]
		self.assertEqual(otros, [], f"`telephone` del JSON-LD distinto de {esperado}")
		for ruta in ("/", "/blog/"):
			self.assertTrue(hallados[ruta], f"{ruta}: el JSON-LD Organization no tiene `telephone`")


class TestNumeroOficial(unittest.TestCase):
	maxDiff = None  # H-108 M6: el rojo nombra cada página

	# H-100 criterio 7 · whatsapp.feature «el número de contacto es el oficial»
	def test_contacto_es_el_numero_oficial(self):
		self.assertEqual(
			sitio.contacto()["whatsapp"],
			sitio.NUMERO_OFICIAL,
			"CONTACTO.whatsapp no es el número oficial. Si el cambio es a propósito, cambia también "
			"NUMERO_OFICIAL en tests/estaticas/sitio.py",
		)

	# H-100 criterio 1 · ninguna prueba escribe el número oficial: lo leen de CONTACTO con `sitio.contacto()`
	def test_ninguna_prueba_escribe_el_numero_oficial(self):
		# Por dígitos: también la forma visible «+593 99 111 2222» o «593-99-111-2222»… (separadores opcionales: espacio, guion, punto, +).
		# Sin dígitos pegados antes ni después, para no confundirlo con un trozo de una secuencia más larga.
		numero = re.compile(r"(?<!\d)" + r"[\s.\-+]*".join(sitio.NUMERO_OFICIAL) + r"(?!\d)")
		propio = Path(sitio.__file__).resolve()
		con_literal = [
			p.relative_to(sitio.RAIZ).as_posix()
			for p in sorted((sitio.RAIZ / "tests").rglob("*.py"))
			if p.resolve() != propio and numero.search(p.read_text(encoding="utf-8"))
		]
		self.assertEqual(con_literal, [], "Pruebas con el número escrito a mano: usen sitio.contacto()['whatsapp']")


class TestCompartirSinNumero(unittest.TestCase):
	maxDiff = None  # H-108 M6: el rojo nombra cada página

	# H-100 criterio 8 · borde de H-36: «compartir por WhatsApp» no lleva número (no manda el artículo a nuestro chat)
	def test_sh_wa_sin_numero(self):
		articulo_js = (sitio.RAIZ / "assets" / "js" / "articulo.js").read_text(encoding="utf-8")
		m = re.search(r"getElementById\('sh-wa'\)\.href\s*=\s*'([^']*)'", articulo_js)
		self.assertIsNotNone(m, "No se encontró cómo articulo.js arma el href de #sh-wa")
		self.assertEqual(m.group(1), "https://wa.me/?text=", "#sh-wa debe ser wa.me/?text= (sin número)")
		self.assertEqual(NUMERO_WA.findall(articulo_js), [], "articulo.js no debe escribir ningún número de WhatsApp")


if __name__ == "__main__":
	unittest.main()
