#!/usr/bin/env python3
"""Hook PreToolUse (Bash): bloquea cualquier comando que nombre un archivo con secretos.

El deny de settings.json compara el texto del comando, así que `python3 -c "open(...)"`, `awk` o `sed` lo saltan.
Este hook mira el nombre del archivo, no el programa: site_config.json, common_site_config.json, un .p12 o un .env
(salvo .env.example). Exit 2 bloquea el comando y el mensaje de stderr le dice a Claude por qué.

Casos (mismo script en las 4 apps):
  bloquea: python3 -c "open('sites/a/site_config.json')"   awk 1 .env   openssl pkcs12 -in firma.p12
  pasa:    grep -rn os.environ app/   cat .env.example   bench --site staging.localhost migrate
"""

import json
import re
import sys

PATRON = re.compile(
	r"(common_)?site_config\.json"  # claves del sitio
	r"|\.p12\b"  # certificado de firma del SRI
	r"|(^|[\s/'\"=])\.env(?!\.example)(\.[\w-]+)?(?=$|[\s'\";|&)])"  # .env y .env.x, no .env.example ni os.environ
)


def main() -> int:
	try:
		comando = json.load(sys.stdin).get("tool_input", {}).get("command", "")
	except (ValueError, AttributeError):
		return 0
	if PATRON.search(comando or ""):
		print(
			"Bloqueado por .claude/hooks/bloquear_secretos.py: el comando nombra un archivo con secretos "
			"(site_config.json, .env o .p12). Esos valores no se leen ni se muestran. "
			"Si necesitas saber si una clave existe, pídeselo a Joy.",
			file=sys.stderr,
		)
		return 2
	return 0


if __name__ == "__main__":
	sys.exit(main())
