"""Servidor local y navegador para las pruebas de comportamiento (ADR 0007: Playwright con Python).

Sirve el repo en un puerto libre y bloquea toda petición fuera de localhost: las pruebas nunca tocan el ERP de QA ni
de producción, ni Google, Meta o LinkedIn. Si falta Playwright, las pruebas se saltan con un aviso (así las
estáticas corren en cualquier PC); la CI lo instala y las corre siempre.
"""

import functools
import http.server
import threading
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]

try:
	from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
	sync_playwright = None


class _Silencioso(http.server.SimpleHTTPRequestHandler):
	def log_message(self, *args):
		pass


class PruebaEnNavegador(unittest.TestCase):
	"""Base: un servidor y un Chromium sin cabeza para toda la clase; una página nueva por prueba."""

	ancho, alto = 1440, 900

	@classmethod
	def setUpClass(cls):
		if sync_playwright is None:
			raise unittest.SkipTest("Playwright no está instalado (ver CLAUDE.md: .venv del sitio)")
		manejador = functools.partial(_Silencioso, directory=str(RAIZ))
		cls.servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), manejador)
		threading.Thread(target=cls.servidor.serve_forever, daemon=True).start()
		cls.base = f"http://127.0.0.1:{cls.servidor.server_address[1]}"
		cls.pw = sync_playwright().start()
		cls.navegador = cls.pw.chromium.launch()

	@classmethod
	def tearDownClass(cls):
		cls.navegador.close()
		cls.pw.stop()
		cls.servidor.shutdown()

	def setUp(self):
		self.externas = []
		self.contexto = self.navegador.new_context(viewport={"width": self.ancho, "height": self.alto})
		self.contexto.route("**/*", self._solo_local)
		self.pagina = self.contexto.new_page()

	def tearDown(self):
		self.contexto.close()

	def _solo_local(self, ruta):
		if ruta.request.url.startswith(self.base):
			ruta.continue_()
		else:
			self.externas.append(ruta.request.url)
			ruta.abort()

	def abrir(self, camino: str):
		self.pagina.goto(self.base + camino, wait_until="domcontentloaded")
		return self.pagina
