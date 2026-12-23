"""Pruebas del hook carriles.py: python -m unittest discover -s .claude/hooks -p "test_*.py"."""

import json
import os
import subprocess
import sys
import unittest

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "carriles.py")
RAIZ = os.path.abspath(os.path.join(os.sep, "repos", "univia-landing"))
DOCS = os.path.join(os.path.dirname(RAIZ), "univia-landing-specs", "specs")


def correr(herramienta: str, entrada: dict, agente: str | None = None) -> tuple[int, str]:
	evento = {"tool_name": herramienta, "tool_input": entrada, "cwd": RAIZ}
	if agente:
		evento["agent_type"] = agente
	entorno = {**os.environ, "CLAUDE_PROJECT_DIR": RAIZ}
	r = subprocess.run([sys.executable, HOOK], input=json.dumps(evento), capture_output=True, text=True, env=entorno)
	return r.returncode, r.stderr


class TestSecretos(unittest.TestCase):
	def test_bloquea_env_para_todos(self):
		for ruta in (".env", os.path.join(RAIZ, ".env.local")):
			for herramienta in ("Read", "Write", "Edit"):
				with self.subTest(ruta=ruta, herramienta=herramienta):
					codigo, error = correr(herramienta, {"file_path": ruta})
					self.assertEqual(codigo, 2)
					self.assertIn("[carriles]", error)

	def test_deja_env_example_y_archivos_normales(self):
		self.assertEqual(correr("Read", {"file_path": ".env.example"})[0], 0)
		self.assertEqual(correr("Read", {"file_path": "index.html"}, "qa")[0], 0)


class TestCarriles(unittest.TestCase):
	def test_dev_escribe_en_el_sitio(self):
		for ruta in ("tests/test_precios.py", "assets/js/landing.js", "planes/index.html", "index.html", "seguimiento.js"):
			with self.subTest(ruta=ruta):
				self.assertEqual(correr("Edit", {"file_path": os.path.join(RAIZ, ruta)}, "dev")[0], 0)

	def test_dev_no_escribe_documentos_ni_configuracion(self):
		for ruta in (os.path.join(DOCS, "prd.md"), os.path.join(RAIZ, "CLAUDE.md"), os.path.join(RAIZ, ".claude", "settings.json")):
			with self.subTest(ruta=ruta):
				codigo, error = correr("Write", {"file_path": ruta}, "dev")
				self.assertEqual(codigo, 2)
				self.assertIn("dev no escribe en", error)

	def test_scrum_master_solo_historias_del_repo_privado(self):
		self.assertEqual(correr("Write", {"file_path": os.path.join(DOCS, "spec", "historias", "H-35.md")}, "scrum-master")[0], 0)
		self.assertEqual(correr("Write", {"file_path": os.path.join(DOCS, "prd.md")}, "scrum-master")[0], 2)
		self.assertEqual(correr("Write", {"file_path": os.path.join(RAIZ, "index.html")}, "scrum-master")[0], 2)

	def test_disenador_solo_propone(self):
		self.assertEqual(correr("Write", {"file_path": os.path.join(DOCS, "diseno", "planes.md")}, "disenador")[0], 0)
		self.assertEqual(correr("Edit", {"file_path": os.path.join(RAIZ, "assets", "css", "landing.css")}, "disenador")[0], 2)

	def test_disenador_grafico_solo_propone_piezas(self):
		for ruta in ("propuesta-iconos.md", os.path.join("piezas", "icono-sri.svg"), os.path.join("piezas", "og-inicio.png")):
			with self.subTest(ruta=ruta):
				self.assertEqual(correr("Write", {"file_path": os.path.join(DOCS, "grafico", ruta)}, "disenador-grafico")[0], 0)
		for ruta in (os.path.join(RAIZ, "assets", "css", "landing.css"), os.path.join(RAIZ, "index.html"), os.path.join(DOCS, "marca", "PERFIL_MARCA.md"), os.path.join(DOCS, "diseno", "planes.md")):
			with self.subTest(ruta=ruta):
				codigo, error = correr("Write", {"file_path": ruta}, "disenador-grafico")
				self.assertEqual(codigo, 2)
				self.assertIn("disenador-grafico no escribe en", error)

	def test_analista_auditor_e_investigador_solo_su_carpeta(self):
		for agente, carpeta in (("analista-conversion", "analitica"), ("auditor-rendimiento", "auditoria"),
				("auditor-seo", "seo"), ("investigador-mercado", "mercado")):
			with self.subTest(agente=agente):
				self.assertEqual(correr("Write", {"file_path": os.path.join(DOCS, carpeta, "2026-12-21-informe.md")}, agente)[0], 0)
				for ruta in (os.path.join(RAIZ, "index.html"), os.path.join(RAIZ, "seguimiento.js"), os.path.join(DOCS, "prd.md"),
						os.path.join(RAIZ, "assets", "css", "landing.css"), os.path.join(DOCS, "diseno", "planes.md")):
					self.assertEqual(correr("Write", {"file_path": ruta}, agente)[0], 2)

	def test_redactor_textos_y_blog_pero_no_logica(self):
		self.assertEqual(correr("Write", {"file_path": os.path.join(DOCS, "textos", "one.md")}, "redactor")[0], 0)
		self.assertEqual(correr("Edit", {"file_path": os.path.join(RAIZ, "blog", "que-es-el-ats", "index.html")}, "redactor")[0], 0)
		self.assertEqual(correr("Edit", {"file_path": os.path.join(RAIZ, "assets", "js", "landing.js")}, "redactor")[0], 2)

	def test_salir_del_carril_con_puntos_no_sirve(self):
		ruta = os.path.join(DOCS, "spec", "historias", "..", "..", "prd.md")
		self.assertEqual(correr("Write", {"file_path": ruta}, "scrum-master")[0], 2)

	def test_qa_y_revisor_no_escriben(self):
		for agente in ("qa", "revisor"):
			with self.subTest(agente=agente):
				codigo, error = correr("Write", {"file_path": os.path.join(RAIZ, "index.html")}, agente)
				self.assertEqual(codigo, 2)
				self.assertIn("ninguna carpeta", error)

	def test_agente_sin_carril_no_escribe(self):
		for agente in ("general-purpose", "agente-nuevo"):
			for ruta in (os.path.join(RAIZ, "index.html"), os.path.join(DOCS, "prd.md")):
				with self.subTest(agente=agente, ruta=ruta):
					codigo, error = correr("Write", {"file_path": ruta}, agente)
					self.assertEqual(codigo, 2)
					self.assertIn("no tiene carril", error)
		self.assertEqual(correr("Read", {"file_path": os.path.join(RAIZ, "index.html")}, "agente-nuevo")[0], 0)

	def test_agente_sin_carril_solo_bash_de_lectura(self):
		self.assertEqual(correr("Bash", {"command": "grep -rn IVA assets"}, "Explore")[0], 0)
		codigo, error = correr("Bash", {"command": "rm index.html"}, "Explore")
		self.assertEqual(codigo, 2)
		self.assertIn("no tiene carril", error)

	def test_agente_sin_carril_tampoco_multiedit_ni_notebook(self):
		for herramienta, entrada in (("MultiEdit", {"file_path": os.path.join(RAIZ, "index.html")}), ("NotebookEdit", {"notebook_path": os.path.join(RAIZ, "x.ipynb")})):
			with self.subTest(herramienta=herramienta):
				self.assertEqual(correr(herramienta, entrada, "agente-nuevo")[0], 2)

	def test_bash_de_lectura_no_escribe_encubierto(self):
		for comando in ("sort -o x.txt a", "sort --output=x.txt a", "uniq a x.txt", "find . -fprintf x.txt %p",
				"find . -fls x.txt", "find . -fprint0 x.txt", "git diff --output=x.txt", "git branch nueva",
				"sort --out=x.txt a", "sort --outp=x.txt a", "sort --compress-program=sh a", "git diff --outp=x.txt",
				"git log --out=x.txt", "git branch --set-upstream-to=origin/main", "git branch --unset-upstream",
				"git branch -u origin/main", "git branch -D main",
				"cat a >/dev/null/../x"):
			for agente in ("qa", "agente-nuevo"):
				with self.subTest(comando=comando, agente=agente):
					self.assertEqual(correr("Bash", {"command": comando}, agente)[0], 2)
		for comando in ("sort a", "uniq a", "git branch", "git branch -a", "git diff origin/main", "ls 2>/dev/null",
				"uniq -f 1 a", "uniq -c a", "git branch --list 'feat*'", "git branch --merged main",
				"git branch --contains abc123", "git branch --show-current", "sort -rn a"):
			with self.subTest(comando=comando):
				self.assertEqual(correr("Bash", {"command": comando}, "qa")[0], 0)

	def test_sesion_principal_sin_carril(self):
		self.assertEqual(correr("Write", {"file_path": os.path.join(RAIZ, "CLAUDE.md")})[0], 0)


class TestBashDeSoloLectura(unittest.TestCase):
	def test_qa_corre_lectura_y_pruebas(self):
		for comando in (
			"git diff origin/main...HEAD",
			"python scripts/verificar_sitio.py",
			"py -3 -m unittest discover -s tests",
			"python -m pytest tests -q 2>&1 | tail -5",
			"grep -rn 'IVA' planes/",
		):
			with self.subTest(comando=comando):
				self.assertEqual(correr("Bash", {"command": comando}, "qa")[0], 0)

	def test_qa_no_cambia_nada(self):
		for comando in (
			"git commit -m x",
			"sed -i 's/a/b/' index.html",
			"echo hola > index.html",
			"rm index.html",
			"python -c \"open('index.html','w')\"",
			"python scripts/build_produccion.py",
			"cat $(ls)",
		):
			with self.subTest(comando=comando):
				self.assertEqual(correr("Bash", {"command": comando}, "revisor")[0], 2)

	def test_dev_usa_bash_libre(self):
		self.assertEqual(correr("Bash", {"command": "python scripts/build_produccion.py"}, "dev")[0], 0)


if __name__ == "__main__":
	unittest.main()
