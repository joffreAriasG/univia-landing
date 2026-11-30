"""Un solo número de WhatsApp en todo el sitio (H-36 criterio 4, ADR 0003).

Escenario: specs/spec/escenarios/whatsapp.feature «un solo número de WhatsApp en todo el sitio».
"""

import re
import unittest

from tests.estaticas import sitio

NUMERO_WA = re.compile(r"wa\.me/(\d+)")


class TestNumeroUnico(unittest.TestCase):
	# RN-1 · ADR 0003 · H-36 criterio 4
	def test_todo_wa_me_usa_el_numero_de_contacto(self):
		numero = sitio.contacto()["whatsapp"]
		otros = [
			f"{sitio.ruta(p)}: wa.me/{n}" for p in sitio.paginas() for n in NUMERO_WA.findall(sitio.leer(p)) if n != numero
		]
		self.assertEqual(otros, [], f"Enlaces de WhatsApp con un número distinto de CONTACTO.whatsapp ({numero})")

	def test_la_regla_detecta_otro_numero(self):
		self.assertEqual(NUMERO_WA.findall('href="https://wa.me/593911111111?text=x"'), ["593911111111"])


if __name__ == "__main__":
	unittest.main()
