"""Integridad de data/fuentes_del_proyecto.csv (registro de adopción
bibliográfica del proyecto, no ingerido en la base SQLite).

Regresión: 5 filas tenían una coma sin escapar dentro de
`aplicacion_propuesta_en_jaime_cuevas_cv`, lo que rompía la alineación de
columnas bajo un parser CSV estándar (csv.DictReader) y producía lecturas
erróneas de `estado_ficha_base` para esas filas.
"""

import csv
from pathlib import Path

RUTA_CSV = Path(__file__).resolve().parent.parent / "data" / "fuentes_del_proyecto.csv"


def _filas():
    with open(RUTA_CSV, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def test_todas_las_filas_tienen_el_numero_de_columnas_del_encabezado():
    filas = _filas()
    encabezado = filas[0]
    malas = [
        (i, len(fila)) for i, fila in enumerate(filas[1:], start=2) if len(fila) != len(encabezado)
    ]
    assert not malas, f"filas con número de columnas distinto al encabezado: {malas}"


def test_estado_ficha_base_tiene_valores_esperados():
    with open(RUTA_CSV, newline="", encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    for fila in filas:
        estado = fila["estado_ficha_base"]
        assert estado.startswith("sellada (fichas_base/") or estado.startswith(
            "sin ficha base"
        ), f"estado_ficha_base inesperado en {fila['titulo']!r}: {estado!r}"
