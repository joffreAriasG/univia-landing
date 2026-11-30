"""La página de planes no salta al cargar (H-50, univia-landing#50 · RN-1 · ADR 0003).

Escenario: precios.feature «las tarjetas no mueven la página al cargar» (repo privado univia-landing-specs).
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

CLS = """() => new Promise(fin => { let cls = 0;
	new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) cls += e.value; })
		.observe({type: 'layout-shift', buffered: true});
	setTimeout(() => fin(Math.round(cls * 1000) / 1000), 2500); })"""

HUECO = """() => { const w = document.getElementById('plans'), cs = [...w.querySelectorAll('.plan')];
	const fondo = Math.max(...cs.map(c => c.getBoundingClientRect().bottom));
	return Math.round(w.getBoundingClientRect().bottom - fondo); }"""


class TestSinSaltosMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	def cls_al_cargar(self, camino: str) -> float:
		pagina = self.contexto.new_page()
		cdp = self.contexto.new_cdp_session(pagina)
		cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
		cdp.send("Network.enable")  # 4G simulada, como la medición: el HTML pinta antes de que llegue landing.js
		cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 150,
			"downloadThroughput": 1.6 * 1024 * 1024 / 8, "uploadThroughput": 750 * 1024 / 8})
		pagina.goto(self.base + camino, wait_until="domcontentloaded")
		cls = pagina.evaluate(CLS)
		pagina.close()
		return cls

	# H-50 criterio 1
	def test_cls_bajo_en_planes_e_inicio(self):
		for camino in ("/planes/", "/"):
			with self.subTest(pagina=camino):
				self.assertLessEqual(self.cls_al_cargar(camino), 0.02)

	# H-50 criterio 2 · mensual y anual
	def test_sin_hueco_debajo_de_las_tarjetas(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan")
		self.assertLessEqual(self.pagina.evaluate(HUECO), 1, "Queda un hueco vacío debajo de las tarjetas (mensual)")
		self.pagina.click("#bill-y")
		self.assertLessEqual(self.pagina.evaluate(HUECO), 1, "Queda un hueco vacío debajo de las tarjetas (anual)")


class TestSinSaltosTableta(TestSinSaltosMovil):
	ancho, alto = 768, 1024


class TestSinSaltosEscritorio(TestSinSaltosMovil):
	ancho, alto = 1440, 900


if __name__ == "__main__":
	unittest.main()
