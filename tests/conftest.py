"""Fixtures compartidas: regenera db/jaime_cuevas.db desde el .xlsx una sola
vez por sesión de pruebas, para que los tests corran siempre contra el estado
actual del dataset maestro (la fuente de verdad sigue siendo el .xlsx)."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "db" / "jaime_cuevas.db"


@pytest.fixture(scope="session")
def base_de_datos_migrada() -> Path:
    resultado = subprocess.run(
        [sys.executable, "-I", str(ROOT / "scripts" / "migrar_xlsx_a_sqlite.py")],
        cwd=str(ROOT), capture_output=True, text=True,
    )
    assert resultado.returncode == 0, (
        f"La migración xlsx -> SQLite falló:\n{resultado.stdout}\n{resultado.stderr}"
    )
    assert DB_PATH.exists()
    return DB_PATH
