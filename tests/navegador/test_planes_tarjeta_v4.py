"""Tarjeta con jerarquía clara, franja del inicio y página sin saltos (H-TAR · RN-1 · RN-8 · RN-12 · ADR 0003).

Historia: specs/spec/historias/H-TAR-tarjetas-y-franja-v4.md. Propuesta: specs/diseno/planes-precios-v4-2026-11-30.md.
Las cifras se leen de PLANES en la página.
"""

import unittest

from tests.navegador.servidor import PruebaEnNavegador

TARJETAS = """() => { const u = window.__univia;
	return [...document.querySelectorAll('#plans .plan')].map((c, i) => { const p = u.PLANES[i];
		const estilo = e => e ? {color: getComputedStyle(e).color, peso: +getComputedStyle(e).fontWeight} : null;
		const lineas = e => e ? Math.round(e.getBoundingClientRect().height / parseFloat(getComputedStyle(e).lineHeight)) : 0;
		const costo = c.querySelector('.costo'), datos = [...c.querySelectorAll('.datos li')];
		return {id: p.id, act: u.usd(p.activacion), horas: p.horasActivacion, cap: p.capacitacion, usuarios: p.usuarios,
			costo: costo ? costo.innerText.trim() : null, datos: datos.map(d => d.innerText.trim()),
			estiloCosto: estilo(costo), estiloDato: estilo(datos[0]),
			lineasCosto: lineas(costo), lineasDatos: datos.map(lineas),
			texto: c.innerText}; }); }"""


def luminancia(rgb: str) -> float:
	r, g, b = [int(x) for x in rgb[rgb.index("(") + 1:rgb.index(")")].split(",")[:3]]
	return 0.2126 * r + 0.7152 * g + 0.0722 * b


class TestTarjeta(PruebaEnNavegador):
	ancho, alto = 1440, 900

	# H-TAR criterios 1, 2 y 3 · inicio y planes, mensual y anual
	def test_linea_de_costo_y_lista_compacta(self):
		for camino in ("/", "/planes/"):
			self.abrir(camino)
			self.pagina.wait_for_selector("#plans .plan")
			for modo, boton in (("mensual", "#bill-m"), ("anual", "#bill-y")):
				self.pagina.click(boton)
				for t in self.pagina.evaluate(TARJETAS):
					with self.subTest(pagina=camino, modo=modo, plan=t["id"]):
						self.assertEqual(t["costo"], f"+ activación {t['act']} + IVA*, pago único")
						self.assertEqual(t["datos"], [f"{t['usuarios']} usuarios · 1 empresa (RUC)",
							f"{t['horas']} h de activación", f"{t['cap']} h de capacitación incluidas"])
						self.assertFalse([l for l in t["texto"].split("\n") if l.startswith("Activación")],
							"Queda una línea que empieza por «Activación»")
						c, d = t["estiloCosto"], t["estiloDato"]
						self.assertTrue(luminancia(c["color"]) < luminancia(d["color"]) or c["peso"] > d["peso"],
							f"La línea de costo no destaca sobre la lista: {c} frente a {d}")
						self.assertEqual([t["lineasCosto"], *t["lineasDatos"]], [1, 1, 1, 1],
							"A 1440 px alguna línea bajo el precio se parte en dos")


class TestFranjaMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	# H-TAR criterio 5
	def test_franja_con_pago_unico_y_ver_plan_como_enlace(self):
		self.abrir("/")
		self.pagina.wait_for_selector(".oferta")
		datos = self.pagina.evaluate("""() => { const u = window.__univia, s = u.PLANES[0], o = document.querySelector('.oferta');
			return {texto: o.innerText.replace(/\\s+/g, ' '), fondo: getComputedStyle(o.querySelector('.oferta-ir')).backgroundColor,
				esperado: ['al mes + IVA · Univia Start, ' + s.usuarios + ' usuarios',
					'Activación ' + u.usd(s.activacion).replace(',00', '') + ' + IVA, pago único', u.usd(s.mensual)]}; }""")
		for frase in datos["esperado"]:
			with self.subTest(texto=frase):
				self.assertIn(frase, datos["texto"])
		self.assertIn(datos["fondo"], ("rgba(0, 0, 0, 0)", "transparent"), "«Ver plan» sigue como botón lleno en móvil")


class TestSaltoAcotadoMovil(PruebaEnNavegador):
	ancho, alto = 375, 812

	# H-TAR criterio 6: lo que empuja #plans al pintarse (alto real − reserva) queda entre 0 y 40 px
	def test_salto_al_cargar(self):
		self.abrir("/planes/")
		self.pagina.wait_for_selector("#plans .plan")
		salto = self.pagina.evaluate("""() => { const w = document.getElementById('plans');
			const fin = Math.max(...[...w.querySelectorAll('.plan')].map(c => c.getBoundingClientRect().bottom));
			return Math.round(fin - w.getBoundingClientRect().top - parseFloat(getComputedStyle(w).minHeight)); }""")
		self.assertGreaterEqual(salto, 0, "Queda hueco bajo las tarjetas")
		self.assertLessEqual(salto, 40, f"El contenido bajo las tarjetas salta {salto} px al cargar")


class TestSaltoAcotadoTableta(TestSaltoAcotadoMovil):
	ancho, alto = 768, 1024


class TestSaltoAcotadoEscritorio(TestSaltoAcotadoMovil):
	ancho, alto = 1440, 900


if __name__ == "__main__":
	unittest.main()
