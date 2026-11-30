"""Pruebas del hook bloquear_secretos.py (sin dependencias): python -m unittest discover -s .claude/hooks -p "test_*.py"."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).with_name("bloquear_secretos.py")


def correr(comando: str) -> int:
	entrada = json.dumps({"tool_input": {"command": comando}})
	return subprocess.run([sys.executable, str(HOOK)], input=entrada, text=True, capture_output=True).returncode


class PruebaBloquearSecretos(unittest.TestCase):
	def test_bloquea_env(self):
		self.assertEqual(correr("awk 1 .env"), 2)
		self.assertEqual(correr("python -c \"open('.env.local')\""), 2)

	def test_deja_pasar_lo_normal(self):
		self.assertEqual(correr("python scripts/verificar_sitio.py"), 0)
		self.assertEqual(correr("cat .env.example"), 0)
		self.assertEqual(correr("git status"), 0)


if __name__ == "__main__":
	unittest.main()
