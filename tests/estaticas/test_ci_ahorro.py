"""Menos minutos en «Verificar sitio» (2026-12-16) sin dejar pasar un PR sin probar.

Borradores y PR de solo docs/, specs/ o *.md saltan las pruebas en navegador; las estáticas corren siempre.
"""
import re
import unittest
from pathlib import Path

FLUJO = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "verificar.yml"


def _job(texto: str, nombre: str) -> str:
	return re.search(rf"(?ms)^  {nombre}:\n(.*?)(?=^  \w[\w-]*:\n|\Z)", texto).group(1)


class TestCIConMenosMinutos(unittest.TestCase):
	def setUp(self):
		self.texto = FLUJO.read_text(encoding="utf-8")

	def test_corre_al_pasar_el_pr_a_listo(self):
		self.assertRegex(self.texto, r"types: \[opened, synchronize, reopened, ready_for_review\]")

	def test_cancela_solo_corridas_viejas_del_mismo_pr_nunca_en_main(self):
		# En main el grupo es la propia corrida: con github.ref, un push intermedio quedaría cancelado.
		self.assertIn("group: verificar-${{ github.event.pull_request.number || github.run_id }}", self.texto)
		self.assertIn("cancel-in-progress: ${{ github.event_name == 'pull_request' }}", self.texto)

	def test_las_estaticas_no_dependen_de_la_decision(self):
		self.assertNotRegex(_job(self.texto, "sitio"), r"(?m)^    (if|needs):")

	def test_navegador_solo_se_salta_por_decision_del_job_sitio(self):
		job = _job(self.texto, "navegador")
		self.assertRegex(job, r"(?m)^    needs: sitio$")
		self.assertRegex(job, r"(?m)^    if: needs\.sitio\.outputs\.pesadas == 'true'$")

	def test_la_decision_salta_solo_borradores_y_pr_de_documentos(self):
		sitio = _job(self.texto, "sitio")
		self.assertIn("set -euo pipefail", sitio, "si la consulta falla, el job falla")
		self.assertIn("pesadas=true;", sitio, "por omisión corre todo")
		self.assertIn("grep -Ev '^(docs|specs)/|\\.md$'", sitio)

	def test_un_renombre_cuenta_tambien_el_nombre_anterior(self):
		self.assertIn(".filename, (.previous_filename // empty)", _job(self.texto, "sitio"))

	def test_si_la_lista_de_archivos_viene_cortada_corre_todo(self):
		sitio = _job(self.texto, "sitio")
		self.assertIn("TOTAL: ${{ github.event.pull_request.changed_files }}", sitio)
		self.assertIn('if [ "$leidos" != "$TOTAL" ]; then', sitio)

	def test_verificar_acepta_el_salto_solo_si_sitio_lo_decidio(self):
		final = _job(self.texto, "verificar")
		self.assertIn('if [ "${{ needs.sitio.outputs.pesadas }}" = false ]; then', final)
		self.assertIn('test "${{ needs.navegador.result }}" = skipped', final)
		self.assertIn('test "${{ needs.navegador.result }}" = success', final)
		self.assertIn('test "${{ needs.sitio.result }}" = success', final)


if __name__ == "__main__":
	unittest.main()
