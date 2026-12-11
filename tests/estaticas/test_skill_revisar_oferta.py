"""La skill revisar-oferta deja de describir «Próximamente» (H-V5-skill · RN-2, RN-1, RN-6).

Historia: specs/spec/historias/H-V5-skill-revisar-oferta.md (repo privado univia-landing-specs), criterios 1 a 5.
Configuración, sin escenario: aplica RN-2 vigente desde H-V5 y RN-6 / ADR 0001 (repo público).
Las pruebas fijan palabras clave, no frases: la redacción de la skill queda libre.
"""

import re
import unicodedata
import unittest

from tests.estaticas import sitio

RUTA = ".claude/skills/revisar-oferta/SKILL.md"
INICIO_BLOQUE = re.compile(r"^\s*(?:-|\d+\.)\s")
# Criterio 5: nada de la oferta concreta; los planes, las RN y las rutas sí pueden aparecer
PROHIBIDAS = ("rr. hh.", "rrhh", "recursos humanos", "nomina", "educacion", "salud", "restaurantes",
	"cursos en linea", "academias")


def normalizar(texto):
	"""Minúsculas y sin tildes, para buscar palabras clave."""
	sin = unicodedata.normalize("NFD", texto)
	return "".join(c for c in sin if unicodedata.category(c) != "Mn").lower()


def leer():
	return (sitio.RAIZ / RUTA).read_text(encoding="utf-8")


def bloques(texto):
	"""Viñetas e ítems numerados con sus continuaciones; el resto, párrafo por párrafo."""
	salida, actual = [], []
	for linea in texto.splitlines():
		if INICIO_BLOQUE.match(linea) or not linea.strip():
			if actual:
				salida.append(" ".join(actual))
			actual = [linea.strip()] if linea.strip() else []
		elif actual:
			actual.append(linea.strip())
		else:
			actual = [linea.strip()]
	if actual:
		salida.append(" ".join(actual))
	return salida


def normalizar_bloques(texto_normalizado):
	return bloques(texto_normalizado)


class SkillRevisarOferta(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		cls.texto = leer()
		cls.norm = normalizar(cls.texto)
		cls.bloques = [normalizar(b) for b in bloques(cls.texto)]

	def test_1_sin_proximamente(self):
		"""Criterio 1: la skill no contiene «próximamente» en ninguna forma."""
		self.assertFalse("proximamente" in self.norm,
			f"{RUTA} aún menciona «Próximamente»: RN-2 ya no lo permite como estado de un módulo")

	def test_2_paso_2_nombra_modulos_incluidos_y_por_industria(self):
		"""Criterio 2: el paso 2 nombra los módulos incluidos por plan y, en One, por industria."""
		despues = self.norm.split("## pasos", 1)
		self.assertEqual(len(despues), 2, "No se encontró la sección «Pasos» de la skill")
		paso = [b for b in normalizar_bloques(despues[1]) if b.startswith("2.")]
		self.assertTrue(paso, "No se encontró el paso 2 en «Pasos» (ítem numerado «2.»)")
		self.assertTrue("modulos incluidos" in paso[0],
			"El paso 2 debe decir «módulos incluidos» (por plan), sin estados intermedios")
		self.assertTrue("por industria" in paso[0], "El paso 2 debe nombrar los módulos «por industria» de One")

	def test_3_lista_cerrada_en_no_se_publica(self):
		"""Criterio 3: en «No se publica (RN)», los módulos por industria de One son una lista cerrada."""
		vineta = [b for b in self.bloques if "no se publica (rn)" in b]
		self.assertTrue(vineta, "No se encontró la vineta «No se publica (RN)»")
		for clave in ("lista cerrada", "one", "industria"):
			self.assertTrue(clave in vineta[0],
				f"La vineta «No se publica (RN)» debe contener «{clave}» (los módulos por industria de One "
				"son una lista cerrada en el PRD y en el md)")

	def test_4_modulo_futuro_es_duda(self):
		"""Criterio 4: un módulo mostrado como futuro o por llegar es una diferencia de tipo Duda."""
		hay = [b for b in self.bloques if "futuro" in b and "duda" in b]
		self.assertTrue(hay,
			"Falta una línea que diga que ningún módulo se publica como «futuro» y que, si el sitio, el md o "
			"la presentación lo muestran así, la diferencia es de tipo «Duda»")

	def test_5_sigue_generica(self):
		"""Criterio 5: sin módulos ni industrias concretas, sin `$` con cifra ni porcentajes (RN-6, ADR 0001)."""
		for palabra in PROHIBIDAS:
			patron = r"(?<![a-z])" + re.escape(palabra) + r"(?![a-z])"
			self.assertIsNone(re.search(patron, self.norm),
				f"La skill nombra «{palabra}»: el repo es público y la oferta vive en PLANES y en el md")
		self.assertIsNone(re.search(r"\$\s?\d", self.texto), "La skill copia un precio con «$»")
		self.assertIsNone(re.search(r"\d\s?%", self.texto), "La skill copia un porcentaje de la oferta")


if __name__ == "__main__":
	unittest.main()
