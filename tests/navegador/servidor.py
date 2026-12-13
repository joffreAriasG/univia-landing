"""Servidor local y navegador para las pruebas de comportamiento (ADR 0007: Playwright con Python).

Sirve el repo en un puerto libre y bloquea toda petición fuera de localhost: las pruebas nunca tocan el ERP de QA ni
de producción, ni Google, Meta o LinkedIn. Si falta Playwright, las pruebas se saltan con un aviso (así las
estáticas corren en cualquier PC); la CI lo instala y las corre siempre.
"""

import atexit
import functools
import http.server
import threading
import unittest
from pathlib import Path
from urllib.parse import urlsplit

RAIZ = Path(__file__).resolve().parents[2]

try:
	from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
	sync_playwright = None


class _Silencioso(http.server.SimpleHTTPRequestHandler):
	# #97: conexiones persistentes. Con HTTP/1.0 cada archivo abre una conexión nueva y, con varios procesos a la vez,
	# Windows se queda sin puertos locales (net::ERR_ADDRESS_IN_USE).
	protocol_version = "HTTP/1.1"

	def log_message(self, *args):
		pass


_COMPARTIDO = {}


def _compartido():
	"""Un servidor y un Chromium por proceso (#97): se crean la primera vez y se cierran al salir (atexit).

	Antes eran uno por clase (38 arranques de Chromium). Cada prueba sigue con su contexto y su página nuevos, así que
	no comparten cookies, almacenamiento, rutas ni viewport.
	"""
	if not _COMPARTIDO:
		manejador = functools.partial(_Silencioso, directory=str(RAIZ))
		servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), manejador)
		threading.Thread(target=servidor.serve_forever, daemon=True).start()
		pw = sync_playwright().start()
		_COMPARTIDO.update(
			servidor=servidor, base=f"http://127.0.0.1:{servidor.server_address[1]}", pw=pw, navegador=pw.chromium.launch()
		)
		atexit.register(_cerrar)
	return _COMPARTIDO


def _cerrar():
	c = dict(_COMPARTIDO)
	_COMPARTIDO.clear()
	for paso in (lambda: c["navegador"].close(), lambda: c["pw"].stop(), lambda: c["servidor"].shutdown()):
		try:
			paso()
		except Exception:  # pragma: no cover  (al salir, lo que quede abierto lo cierra el sistema)
			pass


class PruebaEnNavegador(unittest.TestCase):
	"""Base: servidor y Chromium sin cabeza compartidos por el proceso; un contexto y una página nuevos por prueba."""

	ancho, alto = 1440, 900

	@classmethod
	def setUpClass(cls):
		if sync_playwright is None:
			raise unittest.SkipTest("Playwright no está instalado (ver CLAUDE.md: .venv del sitio)")
		c = _compartido()
		cls.servidor, cls.base, cls.pw, cls.navegador = c["servidor"], c["base"], c["pw"], c["navegador"]

	def setUp(self):
		self.externas = []
		self.contexto = self.navegador.new_context(viewport={"width": self.ancho, "height": self.alto})
		self.addCleanup(self.contexto.close)
		self.contexto.route("**/*", self._solo_local)
		self.pagina = self.contexto.new_page()

	def _solo_local(self, ruta):
		if ruta.request.url.startswith(self.base):
			ruta.continue_()
		else:
			self.externas.append(ruta.request.url)
			ruta.abort()

	def esperar_externa(self, dominios, ms: int = 2000):
		"""Espera hasta `ms` (tiempo real) a que se intente abrir una URL de `dominios`; sale apenas aparece (#97).

		Solo para pruebas que esperan que SÍ se abra (sale apenas aparece). Para comprobar que algo NO se abre, sigue
		haciendo falta una espera fija.
		"""
		for _ in range(ms // 50):
			if any(urlsplit(u).netloc in dominios for u in self.externas):
				return
			self.pagina.wait_for_timeout(50)

	def abrir(self, camino: str):
		respuesta = self.pagina.goto(self.base + camino, wait_until="domcontentloaded")
		# [H-NOS] una página que no existe falla aquí con un mensaje claro, no con un selector o un tiempo agotado más abajo
		self.assertLess(respuesta.status, 400, f"{camino} responde {respuesta.status}: la página no existe")
		return self.pagina
