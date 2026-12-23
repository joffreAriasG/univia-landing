"""Vigila las fechas de modificación de las páginas, que salen en el `sitemap.xml` del lanzamiento (H-152).

Cada página declara su fecha: los artículos en `dateModified` del JSON-LD; las demás en
`<meta property="og:updated_time" content="AAAA-MM-DD">`. `tests/estaticas/h152_fechas.json` guarda la fecha y la huella
del contenido principal (`<main>`; en inicio y planes también `PLANES` y `BOLSAS`) para saber cuándo quedó atrasada.

Si cambias el contenido de una página: actualiza su fecha y corre `python scripts/fechas_paginas.py --actualizar`.
Si la página ya declara la fecha de hoy en Ecuador, no hay que subirla otra vez: basta con `--actualizar`.
Sin argumentos solo comprueba y lista los problemas. `--actualizar` no escribe nada si una página cambió y conserva una
fecha registrada anterior a hoy (en Ecuador), o si le falta una fecha válida.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from tests.estaticas.test_h152_sitemap_lastmod import (  # noqa: E402 (la huella y las reglas viven en la prueba)
	REGISTRO, archivo, fecha_declarada, fecha_valida, hoy_ec, huella, problemas_de_fechas, rutas)


def actualizar(registro: dict) -> int:
	nuevo, problemas = {}, []
	for ruta in rutas():
		fecha, marca, anotada = fecha_declarada(RAIZ, ruta), huella(RAIZ, ruta), registro.get(ruta)
		if not fecha_valida(fecha):
			problemas.append(f"{archivo(ruta)}: no declara una fecha AAAA-MM-DD válida (declara {fecha!r})")
		elif anotada and marca != anotada.get("huella") and fecha == anotada.get("fecha") and fecha != hoy_ec():
			problemas.append(f"{archivo(ruta)}: cambió el contenido principal y la fecha sigue en {fecha}; actualízala en la página")
		nuevo[ruta] = {"fecha": fecha, "huella": marca}
	if problemas:
		print("\n".join(problemas))
		print(f"No se escribió {REGISTRO.as_posix()}.")
		return 1
	(RAIZ / REGISTRO).write_text(json.dumps(nuevo, indent=2) + "\n", encoding="utf-8", newline="\n")
	print(f"{REGISTRO.as_posix()}: {len(nuevo)} páginas al día")
	return 0


def main(argv: list[str] | None = None) -> int:
	opciones = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	opciones.add_argument("--actualizar", action="store_true", help=f"regenera {REGISTRO.as_posix()}")
	args = opciones.parse_args(argv)
	ruta_registro = RAIZ / REGISTRO
	registro = json.loads(ruta_registro.read_text(encoding="utf-8")) if ruta_registro.exists() else {}
	if args.actualizar:
		return actualizar(registro)
	problemas = problemas_de_fechas(RAIZ, registro)
	print("\n".join(problemas) if problemas else "Fechas de las páginas al día")
	return 1 if problemas else 0


if __name__ == "__main__":
	sys.exit(main())
