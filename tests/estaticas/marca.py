"""Ayudantes de H-VIS-3/4/5: medidas de PNG y JPEG (sin dependencias) y un árbol mínimo del HTML."""

import re
import struct
from html.parser import HTMLParser
from pathlib import Path

VACIAS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


def medida_png(ruta: Path) -> tuple[int, int]:
	datos = ruta.read_bytes()
	assert datos[:8] == b"\x89PNG\r\n\x1a\n", f"{ruta.name} no es un PNG"
	return struct.unpack(">II", datos[16:24])


def png_sin_transparencia(ruta: Path) -> bool:
	"""Sin canal alfa (tipo de color 0, 2 o 3) y sin bloque tRNS."""
	datos = ruta.read_bytes()
	return datos[25] in (0, 2, 3) and b"tRNS" not in datos


def medida_jpg(ruta: Path) -> tuple[int, int]:
	datos = ruta.read_bytes()
	assert datos[:2] == b"\xff\xd8", f"{ruta.name} no es un JPG"
	i = 2
	while i + 9 < len(datos):
		marca, largo = datos[i + 1], struct.unpack(">H", datos[i + 2 : i + 4])[0]
		if 0xC0 <= marca <= 0xCF and marca not in (0xC4, 0xC8, 0xCC):
			alto, ancho = struct.unpack(">HH", datos[i + 5 : i + 9])
			return ancho, alto
		i += 2 + largo
	raise AssertionError(f"{ruta.name}: no se encontró el tamaño")


class Nodo:
	def __init__(self, tag, atributos, padre):
		self.tag, self.a, self.padre = tag, {k: v or "" for k, v in atributos}, padre
		self.hijos, self.textos = [], []

	@property
	def clases(self) -> list[str]:
		return self.a.get("class", "").split()

	def todos(self):
		for h in self.hijos:
			yield h
			yield from h.todos()

	def texto(self) -> str:
		return re.sub(r"\s+", " ", "".join(t if isinstance(t, str) else t.texto() for t in self.textos)).strip()


class _Arbol(HTMLParser):
	def __init__(self):
		super().__init__()
		self.raiz = self.actual = Nodo("#raiz", [], None)

	def handle_starttag(self, tag, attrs):
		nodo = Nodo(tag, attrs, self.actual)
		self.actual.hijos.append(nodo)
		self.actual.textos.append(nodo)
		if tag not in VACIAS:
			self.actual = nodo

	def handle_startendtag(self, tag, attrs):
		nodo = Nodo(tag, attrs, self.actual)
		self.actual.hijos.append(nodo)

	def handle_endtag(self, tag):
		n = self.actual
		while n.padre and n.tag != tag:
			n = n.padre
		if n.padre:
			self.actual = n.padre

	def handle_data(self, data):
		self.actual.textos.append(data)


def arbol(texto: str) -> Nodo:
	p = _Arbol()
	p.feed(texto)
	p.close()
	return p.raiz
