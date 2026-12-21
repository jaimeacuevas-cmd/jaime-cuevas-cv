"""Pruebas de integridad del esquema 3FN (db/schema.sql).

No repiten la auditoría de datos (AUDITORIA_DATASET_2026-12-21.md): verifican
que el esquema siga exigiendo lo que ese documento pidió -- claves foráneas
reales, vocabulario cerrado de predicados, sin IDs duplicados -- para que una
futura edición del .xlsx o del esquema no reintroduzca en silencio los
problemas ya corregidos.
"""

import sqlite3

import pytest


@pytest.fixture
def conn(base_de_datos_migrada):
    c = sqlite3.connect(str(base_de_datos_migrada))
    c.execute("PRAGMA foreign_keys = ON")
    yield c
    c.close()


def test_sin_violaciones_de_integridad_referencial(conn):
    violaciones = list(conn.execute("PRAGMA foreign_key_check"))
    assert violaciones == [], f"Violaciones de FK: {violaciones}"


def test_vocabulario_de_predicados_no_vacio(conn):
    n = conn.execute("SELECT COUNT(*) FROM predicados_permitidos").fetchone()[0]
    assert n > 0


@pytest.mark.parametrize("tabla,id_col", [
    ("personas", "id_agente"),
    ("organizaciones", "id_organizacion"),
    ("lugares", "id_lugar"),
    ("tesauro_conceptos", "id_concepto"),
    ("formacion_academica", "id_formacion"),
    ("trayectoria_laboral", "id_cargo"),
    ("publicaciones", "id_publicacion"),
    ("exposiciones_curadurias", "id_exposicion"),
    ("proyectos_y_fondos", "id_proyecto"),
    ("medios_y_congresos", "id_comunicacion"),
    ("portafolio_digital", "id_digital"),
    ("relaciones_grafo_lod", "id_relacion"),
])
def test_sin_ids_duplicados(conn, tabla, id_col):
    filas = conn.execute(
        f"SELECT {id_col}, COUNT(*) FROM {tabla} GROUP BY {id_col} HAVING COUNT(*) > 1"
    ).fetchall()
    assert filas == [], f"IDs duplicados en {tabla}.{id_col}: {filas}"


@pytest.mark.parametrize("tabla,col_libre", [
    ("publicaciones_autores", "nombre_libre"),
    ("exposiciones_cocuradores", "valor_libre"),
    ("exposiciones_artistas", "valor_libre"),
])
def test_tablas_de_union_pobladas_y_sin_filas_vacias(conn, tabla, col_libre):
    """Normalizan los campos '|'-separados (auditoría §4). El CHECK del
    esquema ya exige id_agente IS NOT NULL OR la columna libre IS NOT NULL;
    aquí se confirma además que esa columna libre nunca quede vacía."""
    total = conn.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]
    assert total > 0, f"{tabla} no tiene filas"

    vacias = conn.execute(
        f"SELECT COUNT(*) FROM {tabla} WHERE {col_libre} IS NULL OR {col_libre} = ''"
    ).fetchone()[0]
    assert vacias == 0, f"{tabla}.{col_libre} tiene filas vacías"


def test_eventos_geograficos_apunta_a_tipos_de_entidad_conocidos(conn):
    """Reemplaza el bloque geoespacial que estaba copiado en 7 hojas
    (auditoría §5) por una sola tabla con FK polimórfica."""
    tipos_validos = {
        "formacion_academica", "trayectoria_laboral", "publicaciones",
        "exposiciones_curadurias", "proyectos_y_fondos", "medios_y_congresos",
        "portafolio_digital",
    }
    filas = conn.execute("SELECT DISTINCT tipo_entidad FROM eventos_geograficos").fetchall()
    encontrados = {f[0] for f in filas}
    assert encontrados <= tipos_validos, f"tipo_entidad inesperado: {encontrados - tipos_validos}"


def test_relaciones_grafo_lod_usa_solo_predicados_permitidos(conn):
    """Restablece explícitamente el criterio de éxito #4 de la auditoría,
    aunque la FK ya lo garantice a nivel de esquema."""
    filas = conn.execute(
        "SELECT r.id_relacion, r.predicado_cidoc FROM relaciones_grafo_lod r "
        "LEFT JOIN predicados_permitidos p ON r.predicado_cidoc = p.predicado "
        "WHERE p.predicado IS NULL"
    ).fetchall()
    assert filas == [], f"Predicados fuera de vocabulario: {filas}"


def test_lugares_no_tiene_columna_wikidata_duplicada(conn):
    """Auditoría §6: wikidata_id y wikidata coexistían sin explicación."""
    columnas = {row[1] for row in conn.execute("PRAGMA table_info(lugares)")}
    assert "wikidata_id" in columnas
    assert "wikidata" not in columnas


def test_relaciones_grafo_lod_no_tiene_columna_ano_duplicada(conn):
    """Auditoría §2: ano/año coexistían en Relaciones_Grafo_LOD."""
    columnas = {row[1] for row in conn.execute("PRAGMA table_info(relaciones_grafo_lod)")}
    assert "anio_edtf" in columnas
    assert "ano" not in columnas
    assert "año" not in columnas
