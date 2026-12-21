"""Mejoras visuales · entrega H-VIS-4 · piezas dentro del sitio (RN-2, RN-3, RN-6 · CU-1, CU-4).

Historia: specs/spec/historias/H-VIS-mejoras-visuales.md (criterios 4.1 a 4.9). Markup y archivos:
specs/grafico/h-vis/README.md (repo privado univia-landing-specs). Lo que se mide en pantalla (colores de las
portadas, 4.3 y la columna de Nosotros) va en `tests/navegador/test_diseno_top10.py`.
Las siglas nuevas (4.2) no se comparan letra por letra: solo su forma y que sean iguales en todas partes.
A mano: 4.2 (Joffre), 4.7 (contraste), 4.8 (lima ≤ 10 %, sin pantallas del ERP), 4.9 (CLS y LCP frente a main).
4.5 (industrias) ya lo cubre `test_one_industrias.py`.
"""

import re
import unittest
import xml.etree.ElementTree as ET
from functools import cache

from tests.estaticas import marca, sitio

CATEGORIA = {
	"que-es-un-erp": "digital",
	"excel-o-erp": "digital",
	"como-elegir-un-erp": "digital",
	"cierre-contable-mensual": "finanzas",
	"que-es-el-ats": "sri",
	"notas-de-credito-y-retenciones": "facturacion",
	"control-de-inventario": "inventario",
}
CATEGORIAS = sorted(set(CATEGORIA.values()))
IMG = sitio.RAIZ / "assets" / "img"
FAMILIAS = ("Finanzas", "Operaciones", "Comercial", "Personas", "Datos e integraciones", "Por industria")


@cache
def dom(ruta: str) -> marca.Nodo:
	return marca.arbol((sitio.RAIZ / ruta).read_text(encoding="utf-8"))


def paginas_con_portadas() -> list[str]:
	return ["index.html", "blog/index.html", *(f"blog/{s}/index.html" for s in CATEGORIA)]


def portadas(ruta: str) -> list[tuple[str, marca.Nodo]]:
	"""(artículo, portada) de cada tarjeta: la portada es `.cover`/`.pcover` dentro (o siendo) el enlace al artículo."""
	salida = []
	for n in dom(ruta).todos():
		if not {"cover", "pcover"} & set(n.clases):
			continue
		a = n
		while a and not (a.tag == "a" and a.a.get("href")):
			a = a.padre
		slug = next((s for s in CATEGORIA if a and re.search(rf"(^|/){s}/$", a.a["href"])), None)
		if slug:
			salida.append((slug, n))
	return salida


class PortadasDelBlog(unittest.TestCase):
	# RN-2 · H-VIS-4 criterio 4.1 (M6, P5): el fondo depende de la categoría, en todas partes igual
	def test_cada_portada_lleva_la_clase_de_su_categoria(self):
		total = 0
		for ruta in paginas_con_portadas():
			for slug, n in portadas(ruta):
				total += 1
				with self.subTest(pagina=ruta, articulo=slug):
					de_categoria = [c for c in n.clases if c.startswith("cover--")]
					self.assertEqual(de_categoria, [f"cover--{CATEGORIA[slug]}"], f"Clases: {n.clases}")
					self.assertNotIn("alt", n.clases, "La clase alternada «alt» debe desaparecer")
		self.assertGreaterEqual(total, 31, "Faltan portadas (7 en el blog, 3 en el inicio, 21 en «Sigue leyendo»)")

	# RN-2 · H-VIS-4 criterios 4.1 y 4.2: sigla de 2 a 4 caracteres, la misma en todas partes
	def test_sigla_de_2_a_4_caracteres_y_unica_por_articulo(self):
		siglas = {}
		for ruta in paginas_con_portadas():
			for slug, n in portadas(ruta):
				b = [h.texto() for h in n.todos() if h.tag == "b"]
				siglas.setdefault(slug, set()).add(b[0] if b else n.texto())
		self.assertEqual(sorted(siglas), sorted(CATEGORIA))
		for slug, s in siglas.items():
			with self.subTest(slug):
				self.assertEqual(len(s), 1, f"Siglas distintas: {s}")
				self.assertRegex(next(iter(s)), r"^[A-Z0-9]{2,4}$")

	# RN-2 · H-VIS-4 criterio 4.1: la categoría ya está en la etiqueta, no se repite dentro de la portada
	def test_la_categoria_no_se_repite_dentro_de_la_portada(self):
		for ruta in paginas_con_portadas():
			for slug, n in portadas(ruta):
				with self.subTest(pagina=ruta, articulo=slug):
					self.assertEqual([h.tag for h in n.todos() if h.tag == "small"], [], f"Repite: {n.texto()}")

	# RN-6 · H-VIS-4 criterio 4.1: un motivo por categoría, usado desde el CSS
	def test_cada_categoria_tiene_su_motivo(self):
		css = "".join(f.read_text(encoding="utf-8") for f in (sitio.RAIZ / "assets" / "css").glob("*.css"))
		for c in CATEGORIAS:
			with self.subTest(c):
				self.assertTrue((IMG / "portadas" / f"{c}.svg").is_file(), f"No existe assets/img/portadas/{c}.svg")
				self.assertIn(f"portadas/{c}.svg", css, "El CSS no usa ese motivo")


class IconosDeModulos(unittest.TestCase):
	# RN-2 · H-VIS-4 criterios 4.4 y 4.5 (P6)
	def test_cada_familia_tiene_su_icono_decorativo(self):
		raiz = dom("plataforma/index.html")
		simbolos = {n.a.get("id"): n for n in raiz.todos() if n.tag == "symbol"}
		modulos = next(n for n in raiz.todos() if n.a.get("id") == "modulos")
		titulos = [n for n in modulos.todos() if n.tag == "h3"]
		self.assertEqual([t.texto() for t in titulos], list(FAMILIAS))
		for h3 in titulos:
			with self.subTest(h3.texto()):
				svg = [n for n in h3.hijos if n.tag == "svg"]
				self.assertEqual(len(svg), 1, "El h3 no tiene su ícono SVG")
				svg = svg[0]
				self.assertEqual(svg.a.get("aria-hidden"), "true")
				usos = [n.a.get("href", "")[1:] for n in svg.todos() if n.tag == "use"]
				partes = [svg, *svg.todos()]
				for u in usos:
					partes += [simbolos[u], *simbolos[u].todos()]
				valores = lambda clave: {n.a[clave] for n in partes if clave in n.a}
				self.assertIn("currentColor", valores("stroke"))
				self.assertIn("0 0 24 24", valores("viewbox"))
				self.assertIn("1.5", valores("stroke-width"))
				colores = (valores("stroke") | valores("fill")) - {"currentColor", "none"}
				self.assertEqual(colores, set(), "El ícono fija colores: no se invierte con el tema")


class VisualDeNosotros(unittest.TestCase):
	# RN-2 · H-VIS-4 criterios 4.6 y 4.8 (P7): SVG en línea, decorativo, sin texto ni recursos externos
	def test_intro_lleva_la_composicion_en_linea(self):
		intro = next(n for n in dom("nosotros/index.html").todos() if "page-intro" in n.clases)
		visuales = [n for n in intro.todos() if n.tag == "svg" and len([h for h in n.todos() if h.tag in ("path", "rect", "circle")]) > 4]
		self.assertEqual(len(visuales), 1, "El intro de Nosotros no tiene la composición de marca")
		svg = visuales[0]
		self.assertEqual(svg.a.get("aria-hidden"), "true")
		self.assertEqual([n.tag for n in svg.todos() if n.tag in ("text", "image", "foreignobject")], [])


class PatronDeFondo(unittest.TestCase):
	# RN-2 · H-VIS-4 criterio 4.7 (P8)
	def test_las_bandas_de_cta_usan_el_patron(self):
		self.assertTrue((IMG / "patron-curvas.svg").is_file(), "No existe assets/img/patron-curvas.svg")
		# `.cta-band` está definida en los dos CSS (las páginas comerciales usan uno y el blog otro)
		for nombre in ("landing.css", "blog.css"):
			with self.subTest(nombre):
				css = (sitio.RAIZ / "assets" / "css" / nombre).read_text(encoding="utf-8")
				self.assertRegex(css, r"\.cta-band[^{}]*\{[^{}]*patron-curvas\.svg")


class SvgNuevos(unittest.TestCase):
	# RN-2, RN-3, RN-6 · H-VIS-4 criterio 4.8: XML válido, sin terceros, sin texto ni cifras
	def test_svg_propios_validos_y_sin_externos(self):
		archivos = sorted(IMG.rglob("*.svg"))
		self.assertTrue(archivos, "No hay ningún SVG en assets/img/")
		for f in archivos:
			with self.subTest(f.relative_to(IMG).as_posix()):
				raiz = ET.parse(f).getroot()  # un «--» dentro de un comentario lo rompe
				etiquetas = {e.tag.split("}")[-1] for e in raiz.iter()}
				self.assertEqual(etiquetas & {"text", "image", "script", "foreignObject"}, set())
				texto = f.read_text(encoding="utf-8").replace("http://www.w3.org/", "")
				self.assertNotRegex(texto, r"https?://|url\(//")


if __name__ == "__main__":
	unittest.main()
