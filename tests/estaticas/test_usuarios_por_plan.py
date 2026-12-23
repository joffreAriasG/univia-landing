"""Usuarios incluidos por plan: dato en la fuente única `PLANES`.

RN-11 · ADR 0003 · H-RN11 (usuarios por plan), criterio 1:
Dado `PLANES` en `assets/js/landing.js`, cuando se lee, entonces cada plan tiene `usuarios`:
Start 5, Smart 10, Next 25, One 50.
"""

import json
import re
import unittest

from tests.estaticas import sitio
from tests.estaticas.sitio import landing_js

ESPERADO = {"start": 5, "smart": 10, "next": 25, "one": 50}
SPAN_USUARIOS = re.compile(r'<span data-usuarios="(\w+)">([^<]*)</span>')


def texto_de(pagina, html: str) -> str:
	"""Como `texto()` de test_promesas, pero sobre un HTML ya ajustado."""
	from tests.estaticas import test_promesas as tp
	return tp.ETIQUETAS.sub(" ", tp.BLOQUES.sub(" ", html)) + " " + json.dumps(sitio.json_ld(pagina), ensure_ascii=False)


def usuarios_por_plan() -> dict[str, int | None]:
	"""`usuarios` de cada plan en `PLANES` (None si el plan no lo declara)."""
	bloque = re.search(r"var PLANES=\[(.*?)\n\s*\];", landing_js(), re.S)
	if not bloque:
		raise AssertionError("No se encontró `var PLANES=[...]` en assets/js/landing.js")
	resultado = {}
	for m in re.finditer(r"\{id:'(\w+)'(.*?)\n", bloque.group(1)):
		u = re.search(r"\busuarios:(\d+)", m.group(2))
		resultado[m.group(1)] = int(u.group(1)) if u else None
	return resultado


class UsuariosPorPlan(unittest.TestCase):
	# RN-11 · ADR 0003 · H-RN11 criterio 1
	def test_cada_plan_declara_sus_usuarios_en_planes(self):
		self.assertEqual(
			usuarios_por_plan(),
			ESPERADO,
			"Cada plan de PLANES debe declarar `usuarios` (Start 5, Smart 10, Next 25, One 50)",
		)


class MasEmpresasEnLaDemo(unittest.TestCase):
	# H-RN11 criterio 4 · RN-2: «más empresas» se remite a la demo, sin cifra
	def test_nota_de_mas_empresas_sin_cifra(self):
		pagina = sitio.RAIZ / "planes" / "index.html"
		# [H-156] sin el bloque generado: dos celdas vecinas de la tabla se leen como «50 Empresas»
		visible = texto_de(pagina, sitio.sin_planes_escritos(pagina, sitio.leer(pagina)))
		self.assertIn("¿Necesitas operar más empresas? Lo conversamos en tu demo.", visible)
		self.assertEqual(re.findall(r"\d+\s+(?:empresas|compañías)|(?:empresas|compañías)\s+adicionales", visible, re.I), [])


class SinUsuariosEscritosAMano(unittest.TestCase):
	# H-RN11 criterio 6 · RN-1: la cifra de usuarios solo vive en PLANES
	# H-USR criterio 2 (Joy, 2026-12-22): se acepta la cifra dentro de [data-usuarios=id] si coincide con PLANES
	def test_ninguna_cifra_de_usuarios_fuera_de_planes(self):
		fuera = re.sub(r"var PLANES=\[.*?\n\s*\];", "", landing_js(), flags=re.S)
		planes = usuarios_por_plan()

		def sin_cifras_de_planes(pagina):
			html = sitio.sin_planes_escritos(pagina, sitio.leer(pagina))  # [H-156]
			return SPAN_USUARIOS.sub(lambda m: m.group(0) if m.group(2) != str(planes.get(m.group(1))) else "", html)

		fuentes = [(sitio.ruta(p), texto_de(p, sin_cifras_de_planes(p))) for p in sitio.paginas()]
		fuentes += [("landing.js sin PLANES", fuera)]
		escritos = [f"{d}: «{m.group(0)}»" for d, c in fuentes for m in re.finditer(r"\b\d+\s+usuarios", c, re.I)]
		self.assertEqual(escritos, [])

	# La franja del inicio pide la cifra a PLANES (landing.js la llena por data-usuarios)
	def test_franja_del_inicio_lee_planes(self):
		html = (sitio.RAIZ / "index.html").read_text(encoding="utf-8")
		self.assertIn('data-usuarios="start"', html)
		self.assertIn("[data-usuarios]", landing_js())


class FranjaSinJavaScript(unittest.TestCase):
	# H-USR criterio 1 · RN-11: sin JavaScript la franja ya trae la cifra de PLANES
	def test_cada_data_usuarios_trae_la_cifra_de_planes(self):
		html = (sitio.RAIZ / "index.html").read_text(encoding="utf-8")
		planes = usuarios_por_plan()
		spans = SPAN_USUARIOS.findall(html)
		self.assertTrue(spans, "index.html debe tener al menos un <span data-usuarios=...>")
		for plan, cifra in spans:
			self.assertEqual(cifra, str(planes.get(plan)), f'<span data-usuarios="{plan}"> debe traer {planes.get(plan)} escrito en el HTML')


if __name__ == "__main__":
	unittest.main()
