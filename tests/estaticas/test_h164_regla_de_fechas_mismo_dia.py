"""La excepción «fecha de hoy» de la regla de fechas (H-164, univia-landing#164 · RN-2, RN-6).

Historia: specs/spec/historias/H-164-prueba-regla-de-fechas.md (repo privado univia-landing-specs), criterios 1, 2, 4 y 5.
El criterio 3 (fecha pasada) ya lo cubren `test_h152_sitemap_lastmod.py` y `test_h152_fechas_comando.py`.

Nacen en verde: la regla ya existe. Trabajan sobre copias temporales del sitio, como `test_h152_fechas_comando.py`.
"""

import json
import unittest
from datetime import date, datetime, timedelta, timezone
from unittest import mock

from tests.estaticas import test_h152_sitemap_lastmod as h152
from tests.estaticas.test_h152_sitemap_lastmod import COMANDO, REGISTRO, Copia, correr

RUTA = "/nosotros/"
ARCHIVO = "nosotros/index.html"


class _ConFecha(Copia):
	def preparar(self, fecha: str) -> dict:
		"""Deja la página con `fecha` declarada y registrada, escribe el registro y devuelve su contenido."""
		self.fechar()
		h152.poner_fecha(self.copia, RUTA, fecha)
		registro = {r: {"fecha": h152.fecha_declarada(self.copia, r), "huella": h152.huella(self.copia, r)} for r in h152.rutas()}
		(self.copia / REGISTRO).write_text(json.dumps(registro, indent=2) + "\n", encoding="utf-8", newline="\n")
		self.assertEqual(registro[RUTA]["fecha"], fecha)
		self.assertEqual(h152.problemas_de_fechas(self.copia, registro), [])
		return registro

	def cambiar_main(self):
		destino = self.copia / ARCHIVO
		texto = destino.read_text(encoding="utf-8")
		self.assertIn("</main>", texto)
		destino.write_text(texto.replace("</main>", "<p>Cambio sembrado</p></main>", 1), encoding="utf-8", newline="\n")

	def leer_registro(self) -> dict:
		return json.loads((self.copia / REGISTRO).read_text(encoding="utf-8"))


class TestFechaDeHoy(_ConFecha):
	def con_el_dia_estable(self, caso):
		"""Corre `caso(hoy)`; el comando usa el reloj real, así que si cambia el día en Ecuador a mitad, se repite."""
		hoy = h152.hoy_ec()
		try:
			caso(hoy)
		except AssertionError:
			if h152.hoy_ec() == hoy:
				raise
			caso(h152.hoy_ec())

	# RN-2 · H-164 (criterio 1)
	def test_criterio_1_con_fecha_de_hoy_solo_pide_actualizar_el_registro(self):
		def caso(hoy):
			registro = self.preparar(hoy)
			self.cambiar_main()
			problemas = h152.problemas_de_fechas(self.copia, registro)
			self.assertEqual(len(problemas), 1, problemas)
			self.assertTrue(problemas[0].startswith(f"{ARCHIVO}: la huella no coincide"), problemas)
			self.assertIn(COMANDO, problemas[0])
			self.assertNotIn("cambió el contenido principal", problemas[0])

		self.con_el_dia_estable(caso)

	# RN-2 · H-164 (criterio 2)
	def test_criterio_2_actualizar_acepta_la_misma_fecha_de_hoy(self):
		def caso(hoy):
			registro = self.preparar(hoy)
			self.cambiar_main()
			proceso = correr(self.copia, "scripts/fechas_paginas.py", "--actualizar")
			self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
			nuevo = self.leer_registro()
			self.assertEqual(nuevo[RUTA], {"fecha": hoy, "huella": h152.huella(self.copia, RUTA)})
			self.assertNotEqual(nuevo[RUTA]["huella"], registro[RUTA]["huella"])
			self.assertEqual(h152.problemas_de_fechas(self.copia, nuevo), [])

		self.con_el_dia_estable(caso)


class TestFechaFutura(_ConFecha):
	# RN-2 · H-164 (criterio 4)
	def test_criterio_4_una_fecha_futura_no_exime_de_actualizarla(self):
		futura = (date.fromisoformat(h152.hoy_ec()) + timedelta(days=30)).isoformat()
		registro = self.preparar(futura)
		self.cambiar_main()
		with self.subTest(paso="revisar"):
			problemas = h152.problemas_de_fechas(self.copia, registro)
			self.assertEqual(len(problemas), 1, problemas)
			self.assertTrue(
				problemas[0].startswith(f"{ARCHIVO}: cambió el contenido principal y la fecha sigue en {futura}"), problemas)
		with self.subTest(paso="actualizar"):
			antes = (self.copia / REGISTRO).read_bytes()
			proceso = correr(self.copia, "scripts/fechas_paginas.py", "--actualizar")
			salida = proceso.stdout + proceso.stderr
			self.assertNotEqual(proceso.returncode, 0, f"`{COMANDO}` aceptó una fecha futura sin cambiar: {salida}")
			self.assertNotIn("Traceback", salida)
			self.assertIn(f"{ARCHIVO}:", salida)
			self.assertEqual((self.copia / REGISTRO).read_bytes(), antes, "escribió el registro")


# 22 de diciembre a las 22:00 en Ecuador; en UTC ya es 23
INSTANTE = datetime(2026, 12, 23, 3, 0, tzinfo=timezone.utc)


class Reloj(datetime):
	"""`datetime` detenido en `INSTANTE`, con la máquina en UTC (no depende de `TZ` ni del día en que corre)."""

	@classmethod
	def now(cls, tz=None):
		return INSTANTE.astimezone(tz) if tz else INSTANTE.replace(tzinfo=None)

	@classmethod
	def utcnow(cls):
		return INSTANTE.replace(tzinfo=None)


class Calendario(date):
	@classmethod
	def today(cls):
		return date(2026, 12, 23)


class TestElDiaEsElDeEcuador(unittest.TestCase):
	# RN-2 · H-164 (criterio 5)
	def test_criterio_5_hoy_es_el_dia_en_ecuador(self):
		with mock.patch.object(h152, "datetime", Reloj), mock.patch.object(h152, "date", Calendario):
			self.assertEqual(h152.hoy_ec(), "2026-12-22")


if __name__ == "__main__":
	unittest.main()
