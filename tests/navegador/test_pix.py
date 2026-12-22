"""H-PIX criterios 2 y 3 · el Pixel de Meta y el Insight Tag solo cargan en univiatech.com y después de aceptar.

Historia: specs/spec/historias/H-PIX-pixel-meta-e-insight-linkedin.md (repo privado). Se sirve el `seguimiento.js` del
repo con los IDs reales escritos (como hace el build de producción) y se simula cada dominio sirviendo el sitio local
bajo esa URL. Las peticiones a Meta y LinkedIn se registran y se cortan: nunca salen del navegador de prueba.
"""

import re
from urllib.parse import urlsplit

from tests.navegador.servidor import RAIZ, PruebaEnNavegador

IDS_PRODUCCION = {"META_PIXEL": "2254797408582361", "LINKEDIN": "10331594"}
REDES = ("facebook", "fbcdn", "linkedin", "licdn")


def seguimiento_con(ids: dict[str, str]) -> str:
	js = (RAIZ / "seguimiento.js").read_text(encoding="utf-8")
	for clave, valor in ids.items():
		js = re.sub(rf"(\b{clave}:\s*)''", rf"\g<1>'{valor}'", js)
	return js


def simular_dominio(prueba: PruebaEnNavegador, origen: str):
	"""Sirve el sitio local bajo `origen` (p. ej. https://univiatech.com): misma página, otro `location.hostname`.

	Se registra después de las rutas de la prueba, así que las atiende primero; `seguimiento.js` y `lead.js` se le
	devuelven a esas rutas.
	"""
	local = prueba.base  # el servidor de prueba, aunque luego la prueba cambie su `base` al dominio simulado

	def servir(ruta):
		partes = urlsplit(ruta.request.url)
		if partes.path.endswith(("seguimiento.js", "lead.js")):
			return ruta.fallback()  # los sirve la ruta simulada de la prueba (IDs escritos, ERP simulado)
		camino = partes.path + (f"?{partes.query}" if partes.query else "")
		ruta.fulfill(response=ruta.fetch(url=local + camino))
	prueba.contexto.route(re.compile("^" + re.escape(origen) + "/"), servir)


class _ConIds(PruebaEnNavegador):
	def setUp(self):
		super().setUp()
		js = seguimiento_con(IDS_PRODUCCION)
		self.contexto.route("**/seguimiento.js*", lambda r: r.fulfill(body=js, content_type="text/javascript"))

	def en(self, origen: str, camino: str = "/"):
		simular_dominio(self, origen)
		self.pagina.goto(origen + camino, wait_until="domcontentloaded")

	def a_redes(self) -> list[str]:
		return [u for u in self.externas if any(r in urlsplit(u).netloc for r in REDES)]


class TestFueraDeUniviatech(_ConIds):
	# H-PIX criterio 2: con IDs, fuera de univiatech.com y www no hay aviso, ni enlace «Cookies», ni peticiones a redes
	def test_2_otros_dominios_no_miden(self):
		for origen in ("https://landing.univiatech.com", "https://qa.univiatech.com", "https://erp.univiatech.com",
		               "https://univia-landing.pages.dev", None):
			with self.subTest(origen=origen or "local"):
				self.externas.clear()
				if origen:
					self.en(origen)
				else:
					self.abrir("/")
				self.pagina.wait_for_timeout(600)
				self.assertEqual(self.pagina.locator(".ck-aviso").count(), 0, "Aparece el aviso de cookies")
				self.assertEqual(self.pagina.get_by_role("button", name="Cookies").count()
				                 + self.pagina.get_by_role("link", name="Cookies").count(), 0, "Aparece el enlace «Cookies»")
				self.assertEqual(self.a_redes(), [])


class TestEnUniviatech(_ConIds):
	# H-PIX criterio 3: en univiatech.com y www, sin decisión no se pide nada; al aceptar cargan Meta y LinkedIn con sus IDs
	def test_3_carga_solo_al_aceptar(self):
		for origen in ("https://univiatech.com", "https://www.univiatech.com"):
			with self.subTest(origen=origen):
				self.externas.clear()
				self.en(origen)
				self.pagina.wait_for_selector(".ck-aviso")
				self.pagina.wait_for_timeout(400)
				self.assertEqual(self.a_redes(), [], "Se pidió algo a Meta o LinkedIn antes de aceptar")
				self.pagina.click(".ck-si")
				self.pagina.wait_for_timeout(600)
				pedidos = self.a_redes()
				self.assertTrue(any("connect.facebook.net" in u and "fbevents.js" in u for u in pedidos), pedidos)
				self.assertTrue(any("snap.licdn.com" in u and "insight.min.js" in u for u in pedidos), pedidos)
				fb = self.pagina.evaluate("() => ((window.fbq && window.fbq.queue) || []).map(x => Array.prototype.slice.call(x))")
				self.assertIn(["init", "2254797408582361"], fb)
				self.assertIn(["track", "PageView"], fb)
				self.assertEqual(self.pagina.evaluate("window._linkedin_partner_id"), "10331594")
				self.contexto.clear_cookies()
				self.pagina.evaluate("localStorage.clear()")
