"""Baja la imagen de Playwright de la CI con tope por intento y reintentos (H-112, univia-landing#112).

`container:` de GitHub Actions no admite tope ni reintento: una capa atascada tenía el PR esperando hasta el tope del
job. Por eso el job `navegador` de `verificar.yml` baja la imagen con este script y, si no puede, corre el respaldo
(Playwright instalado en el runner).

Uso: `python3 scripts/bajar_imagen.py --imagen X --intentos 3 --tope 90`
`--comando-pull CMD ARG...` (siempre al final) reemplaza a `docker pull` en las pruebas; recibe la imagen como último
argumento.

Por cada intento imprime `intento n/N: s.s s -> bien|tope|error`. Al vencer el tope mata al cliente del pull. Si existe
`GITHUB_STEP_SUMMARY`, agrega la vía usada: `imagen (intento n)` o `respaldo`.
H-114: si existe `GITHUB_OUTPUT`, agrega `via=imagen` o `via=respaldo` (cada paso tiene su propio resumen, pero la
salida sí la ven los pasos siguientes).

Sale con 0 si bajó la imagen, con 3 si fallaron todos los intentos y con 2 si los argumentos no sirven. No se publica:
`scripts` está en `FUERA` de `build_produccion.py`.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

SIN_IMAGEN = 3


def intentar(comando: list[str], tope: float) -> str:
	"""Un intento de bajada: `bien`, `tope` (se mató al vencer) o `error`. La salida del pull va directo al log."""
	try:
		codigo = subprocess.run(comando, timeout=tope).returncode
	except subprocess.TimeoutExpired:
		return "tope"
	except OSError as error:  # el comando no existe o no se puede ejecutar
		print(f"no se pudo ejecutar {comando[0]}: {error}", flush=True)
		return "error"
	return "bien" if codigo == 0 else "error"


def bajar(comando: list[str], intentos: int, tope: float) -> int | None:
	"""Devuelve el número del intento que bajó la imagen, o None si ninguno pudo."""
	for n in range(1, intentos + 1):
		inicio = time.monotonic()
		como = intentar(comando, tope)
		print(f"intento {n}/{intentos}: {time.monotonic() - inicio:.1f} s -> {como}", flush=True)
		if como == "bien":
			return n
	return None


def main() -> int:
	opciones = argparse.ArgumentParser(description="Baja una imagen de Docker con tope por intento y reintentos.")
	opciones.add_argument("--imagen", required=True)
	opciones.add_argument("--intentos", type=int, default=3)
	opciones.add_argument("--tope", type=float, default=90, help="segundos por intento")
	opciones.add_argument("--comando-pull", nargs=argparse.REMAINDER, default=["docker", "pull"])
	args = opciones.parse_args()
	if args.intentos < 1 or args.tope <= 0 or not args.imagen or not args.comando_pull:
		opciones.error("--imagen y --comando-pull no pueden ir vacíos; --intentos y --tope deben ser positivos")

	intento = bajar([*args.comando_pull, args.imagen], args.intentos, args.tope)
	via = f"imagen (intento {intento})" if intento else "respaldo"
	print(f"Playwright por la vía: {via}", flush=True)
	if resumen := os.environ.get("GITHUB_STEP_SUMMARY"):
		with open(resumen, "a", encoding="utf-8") as archivo:
			archivo.write(f"Playwright por la vía: {via}\n")
	if salida := os.environ.get("GITHUB_OUTPUT"):
		with open(salida, "a", encoding="utf-8") as archivo:
			archivo.write(f"via={'imagen' if intento else 'respaldo'}\n")
	return 0 if intento else SIN_IMAGEN


if __name__ == "__main__":
	sys.exit(main())
