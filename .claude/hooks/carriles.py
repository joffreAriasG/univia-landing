#!/usr/bin/env python3
"""Hook PreToolUse «carriles» del sitio de Univia Tech (estación 6 de 30X, adaptado a un sitio estático).

1. Nadie lee ni escribe `.env*` (salvo `.env.example`) por Read, Write o Edit. Por Bash ya lo frena
   `bloquear_secretos.py`.
2. Cada subagente escribe solo en su carril (por `agent_type`). La sesión principal no tiene carril.
   Un subagente que no está en CARRILES (uno nuevo, o los de Claude Code como general-purpose) se bloquea por
   defecto: no escribe y en Bash solo lee, hasta que se le asigne un carril aquí.
   Los documentos viven en el repo privado `../univia-landing-specs` (ADR 0001): el scrum-master, los diseñadores y el
   redactor escriben allí; el dev escribe en el sitio.
3. El `qa` y el `revisor` no escriben: en Bash solo pasan comandos de lectura y las pruebas del sitio.

Exit 2 bloquea la herramienta y el mensaje de stderr le dice al agente por qué.
Pruebas: `python -m unittest discover -s .claude/hooks -p "test_*.py"`.
"""

import fnmatch
import json
import os
import re
import shlex
import sys

DOCS = "../univia-landing-specs/specs/"

# Patrones (relativos a la raíz del repo del sitio) donde escribe cada subagente. Lista vacía = no escribe.
# Un patrón que termina en «/» es una carpeta; si no, se compara con fnmatch («*.html» = cualquier HTML del sitio).
CARRILES = {
	"scrum-master": [DOCS + "spec/historias/"],
	"disenador": [DOCS + "diseno/"],
	"disenador-grafico": [DOCS + "grafico/"],
	"analista-conversion": [DOCS + "analitica/"],
	"auditor-rendimiento": [DOCS + "auditoria/"],
	"auditor-seo": [DOCS + "seo/"],
	"investigador-mercado": [DOCS + "mercado/"],
	"redactor": [DOCS + "textos/", "blog/"],
	"dev": ["tests/", "assets/", "scripts/", "seguimiento.js", "*.html"],
	"qa": [],
	"revisor": [],
}

ESCRITURA = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
CON_RUTA = ESCRITURA | {"Read"}

SECRETO = re.compile(r"^\.env(?!\.example$)(\..+)?$")

# Bash de solo lectura para los agentes que no escriben.
SOLO_LECTURA = {"grep", "rg", "ls", "cat", "head", "tail", "find", "wc", "pwd", "echo", "cd", "sort", "uniq"}
GIT_LECTURA = {"diff", "log", "show", "status", "blame", "rev-parse", "branch"}
PYTHON = {"python", "python3", "py"}
# Lo único que corre Python para qa y revisor: la revisión del sitio y las pruebas.
PYTHON_PERMITIDO = (["scripts/verificar_sitio.py"], ["-m", "unittest"], ["-m", "pytest"])
REDIRECCION_INOCUA = re.compile(r"\d?>&\d|\d?>\s*/dev/null(?=\s|$|[;&|])")


def bloquear(mensaje: str) -> int:
	print(f"[carriles] {mensaje}", file=sys.stderr)
	return 2


def ruta_relativa(ruta: str, raiz: str) -> str:
	absoluta = os.path.normpath(os.path.join(raiz, ruta))
	try:
		return os.path.relpath(absoluta, raiz).replace(os.sep, "/")
	except ValueError:  # Windows: otra unidad
		return "//otra-unidad/" + absoluta.replace(os.sep, "/")


def en_carril(relativa: str, patrones: list[str]) -> bool:
	for patron in patrones:
		if patron.endswith("/"):
			if relativa.startswith(patron):
				return True
		elif not relativa.startswith("../") and fnmatch.fnmatch(relativa, patron):
			return True
	return False


def python_permitido(resto: list[str]) -> bool:
	argumentos = resto[1:] if resto[:1] == ["-3"] else resto  # py -3 …
	return any(argumentos[: len(p)] == p for p in PYTHON_PERMITIDO)


# git branch solo lista: estas opciones; un nombre suelto solo vale detrás de las que filtran (--list «feat*»…).
BRANCH_LECTURA = {"-a", "-r", "-v", "-vv", "-l", "--all", "--remotes", "--verbose", "--list", "--show-current",
	"--no-color", "--merged", "--no-merged", "--contains", "--no-contains", "--points-at"}
BRANCH_FILTRA = {"-l", "--list", "--merged", "--no-merged", "--contains", "--no-contains", "--points-at"}


def git_branch_de_lectura(argumentos: list[str]) -> bool:
	filtra = False
	for p in argumentos:
		if p.startswith("-"):
			if p not in BRANCH_LECTURA and not p.startswith(("--sort=", "--format=", "--color=")):
				return False
			filtra = filtra or p in BRANCH_FILTRA
		elif not filtra:
			return False  # git branch <nombre> crea una rama
	return True


def sort_escribe(p: str) -> bool:
	"""-o archivo, --output y sus abreviaturas, --compress-program (ejecuta) y --files0-from."""
	if p.startswith("--"):
		return p.startswith(("--o", "--co", "--fil"))
	return p.startswith("-") and "o" in p


def uniq_escribe(argumentos: list[str]) -> bool:
	"""uniq ENTRADA SALIDA escribe SALIDA; -f, -s y -w llevan un número que no es archivo."""
	sueltos, saltar = 0, False
	for p in argumentos:
		if saltar:
			saltar = False
		elif p in {"-f", "-s", "-w"}:
			saltar = True
		elif not p.startswith("-") or p == "-":
			sueltos += 1
	return sueltos > 1


def motivo_bash_no_lectura(comando: str) -> str | None:
	"""Devuelve por qué el comando no es de solo lectura, o None si lo es."""
	if "$(" in comando or "`" in comando:
		return "sustitución de comandos"
	tramos: list[list[str]] = []
	for linea in comando.splitlines():
		lexer = shlex.shlex(REDIRECCION_INOCUA.sub(" ", linea), posix=True, punctuation_chars=True)
		lexer.whitespace_split = True
		try:
			fichas = list(lexer)
		except ValueError:
			return "comando ilegible"
		actual: list[str] = []
		for ficha in fichas:
			if ficha and set(ficha) <= set(";|&<>()"):  # operador fuera de comillas
				if ">" in ficha:
					return "redirección con >"
				tramos.append(actual)
				actual = []
			else:
				actual.append(ficha)
		tramos.append(actual)
	for palabras in tramos:
		if not palabras:
			continue
		programa, resto = palabras[0], palabras[1:]
		if programa == "git":
			if not resto or resto[0] not in GIT_LECTURA:
				return f"git {resto[0] if resto else ''}".strip()
			if any(p.startswith("--o") for p in resto):  # --output y sus abreviaturas (--out=, --outp=)
				return "git --output"
			if resto[0] == "branch" and not git_branch_de_lectura(resto[1:]):
				return "git branch que crea o cambia ramas"
		elif programa == "sort":
			if any(sort_escribe(p) for p in resto):
				return "sort -o"
		elif programa == "uniq":
			if uniq_escribe(resto):
				return "uniq con archivo de salida"
		elif programa == "sed":
			if any(p.startswith("-i") or p == "--in-place" for p in resto):
				return "sed -i"
		elif programa == "find":
			if any(p in {"-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0", "-fprintf", "-fls"} for p in resto):
				return "find con -delete o -exec"
		elif os.path.basename(programa).removesuffix(".exe") in PYTHON:
			if not python_permitido(resto):
				return "python que no es verificar_sitio.py ni las pruebas"
		elif programa not in SOLO_LECTURA:
			return programa
	return None


def revisar(evento: dict) -> int:
	herramienta = evento.get("tool_name") or ""
	entrada = evento.get("tool_input") or {}
	agente = evento.get("agent_type")  # None en la sesión principal
	raiz = os.environ.get("CLAUDE_PROJECT_DIR") or evento.get("cwd") or os.getcwd()

	ruta = entrada.get("file_path") or entrada.get("notebook_path") or ""
	if herramienta in CON_RUTA and ruta and SECRETO.match(os.path.basename(ruta)):
		return bloquear(f"{os.path.basename(ruta)} tiene secretos: no se lee ni se escribe.")

	if not agente:
		return 0
	if agente not in CARRILES:
		if herramienta in ESCRITURA:
			return bloquear(f"{agente} no tiene carril: no escribe. Asígnale uno en CARRILES de carriles.py.")
		if herramienta == "Bash":
			motivo = motivo_bash_no_lectura(str(entrada.get("command") or ""))
			if motivo:
				return bloquear(f"{agente} no tiene carril: en Bash solo lee y corre las pruebas ({motivo}).")
		return 0
	permitidos = CARRILES[agente]

	if herramienta == "Bash" and not permitidos:
		motivo = motivo_bash_no_lectura(str(entrada.get("command") or ""))
		if motivo:
			return bloquear(f"{agente} solo usa Bash para leer y correr las pruebas del sitio ({motivo}).")
		return 0

	if herramienta in ESCRITURA:
		relativa = ruta_relativa(ruta, raiz)
		if not en_carril(relativa, permitidos):
			carril = ", ".join(permitidos) or "ninguna carpeta"
			return bloquear(f"{agente} no escribe en {relativa}. Su carril: {carril}.")
	return 0


def main() -> int:
	try:
		evento = json.load(sys.stdin)
	except ValueError:
		return 0  # entrada ilegible: no frenar el trabajo
	if not isinstance(evento, dict):
		return 0
	return revisar(evento)


if __name__ == "__main__":
	sys.exit(main())
