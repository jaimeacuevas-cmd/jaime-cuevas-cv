"""Pruebas de integridad del esquema 3FN v2 (db/schema.sql).

No repiten la auditoría de datos (AUDITORIA_DATASET_2026-12-21.md §9): verifican
que el esquema siga exigiendo lo que ese documento y MODELO_ENTIDAD_RELACION.md
pidieron -- claves foráneas reales, vocabulario cerrado de predicados y de tipos
de actividad, sin IDs duplicados, sin campos '|'-separados sin normalizar --
para que una futura edición de data/csv/*.csv o del esquema no reintroduzca en
silencio los problemas ya corregidos.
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


def test_vocabulario_de_tipos_de_actividad_no_vacio(conn):
    """tipos_actividad reemplaza la separación en 7 tablas físicas
    (MODELO_ENTIDAD_RELACION.md §1); debe seguir viniendo del CSV, no de
    INSERTs embebidos en schema.sql (ver corrección en este mismo build)."""
    n = conn.execute("SELECT COUNT(*) FROM tipos_actividad").fetchone()[0]
    assert n == 7


@pytest.mark.parametrize("tabla,id_col", [
    ("personas", "id_agente"),
    ("organizaciones", "id_organizacion"),
    ("lugares", "id_lugar"),
    ("tesauro_conceptos", "id_concepto"),
    ("actividades", "id_actividad"),
    ("relaciones_grafo_lod", "id_relacion"),
])
def test_sin_ids_duplicados(conn, tabla, id_col):
    filas = conn.execute(
        f"SELECT {id_col}, COUNT(*) FROM {tabla} GROUP BY {id_col} HAVING COUNT(*) > 1"
    ).fetchall()
    assert filas == [], f"IDs duplicados en {tabla}.{id_col}: {filas}"


@pytest.mark.parametrize("tabla,col_libre", [
    ("actividades_agentes", "nombre_libre"),
    ("eventos_geograficos_conceptos", "concepto_libre"),
])
def test_tablas_con_fallback_libre_nunca_vacio(conn, tabla, col_libre):
    """Patrón 'nunca en silencio': cuando id_agente/id_concepto no resuelve,
    la columna libre preserva el texto original y nunca queda vacía."""
    total = conn.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]
    assert total > 0, f"{tabla} no tiene filas"

    vacias = conn.execute(
        f"SELECT COUNT(*) FROM {tabla} WHERE {col_libre} IS NULL OR {col_libre} = ''"
    ).fetchone()[0]
    assert vacias == 0, f"{tabla}.{col_libre} tiene filas vacías"


@pytest.mark.parametrize("tabla", [
    "actividades_formacion", "actividades_publicacion", "actividades_exposicion",
    "actividades_medio", "actividades_portafolio", "actividades_agentes",
    "actividades_palabras_clave", "actividades_lugares",
    "tesauro_conceptos_alt_labels", "personas_identificadores",
    "personas_roles", "personas_nacionalidades",
    "eventos_geograficos_escalas", "eventos_geograficos_conceptos",
])
def test_tablas_de_extension_o_union_tienen_filas(conn, tabla):
    """Fase 1FN/2FN de MODELO_ENTIDAD_RELACION.md: cada tabla nueva de
    extensión o unión debe estar realmente poblada, no solo declarada."""
    total = conn.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]
    assert total > 0, f"{tabla} no tiene filas"


def test_actividades_usa_solo_tipos_conocidos(conn):
    """Reemplaza el antiguo test de tipo_entidad en eventos_geograficos
    (polimórfico, retirado en v2): ahora el vocabulario cerrado vive en
    tipos_actividad y actividades.tipo_actividad lo referencia por FK."""
    filas = conn.execute(
        "SELECT a.id_actividad, a.tipo_actividad FROM actividades a "
        "LEFT JOIN tipos_actividad t ON a.tipo_actividad = t.tipo_actividad "
        "WHERE t.tipo_actividad IS NULL"
    ).fetchall()
    assert filas == [], f"tipo_actividad fuera de vocabulario: {filas}"


def test_eventos_geograficos_apunta_a_actividades_reales(conn):
    """v2: la FK polimórfica (tipo_entidad, id_entidad) de v1 se reemplazó
    por una FK real a actividades(id_actividad) -- ya la garantiza
    PRAGMA foreign_key_check, pero se deja explícito aquí también."""
    filas = conn.execute(
        "SELECT e.id_evento_geo FROM eventos_geograficos e "
        "LEFT JOIN actividades a ON e.id_actividad = a.id_actividad "
        "WHERE a.id_actividad IS NULL"
    ).fetchall()
    assert filas == [], f"eventos_geograficos con id_actividad inexistente: {filas}"


def test_relaciones_grafo_lod_usa_solo_predicados_permitidos(conn):
    """Restablece explícitamente el criterio de éxito #4 de la auditoría,
    aunque la FK ya lo garantice a nivel de esquema."""
    filas = conn.execute(
        "SELECT r.id_relacion, r.predicado_cidoc FROM relaciones_grafo_lod r "
        "LEFT JOIN predicados_permitidos p ON r.predicado_cidoc = p.predicado "
        "WHERE p.predicado IS NULL"
    ).fetchall()
    assert filas == [], f"Predicados fuera de vocabulario: {filas}"


def test_relaciones_grafo_lod_no_contiene_las_derivadas_automaticamente(conn):
    """Auditoría §9 hallazgo E (corregido en §9.1 de 43% a 15%): las
    relaciones P14i_performed/P14_carried_out_by y P7_took_place_at que
    coinciden exactamente con una columna estructural de `actividades` ya no
    se mantienen a mano en esta tabla -- se derivan en scripts/etl/ingestion.py.
    No deben quedar ~324 filas en la tabla residual, sino el subconjunto
    reportado en data/reportes/relaciones_derivadas_automaticamente.csv."""
    total = conn.execute("SELECT COUNT(*) FROM relaciones_grafo_lod").fetchone()[0]
    assert total < 324, (
        f"relaciones_grafo_lod tiene {total} filas; se esperaba que las "
        "relaciones redundantes con columnas estructurales ya estuvieran excluidas"
    )


def test_lugares_no_tiene_columnas_de_autoridad_externa(conn):
    """DIAGNOSTICO_COMPARATIVO_COLECCION_MATURANA.md §5: wikidata_id/geonames_id
    salieron de `lugares` (igual que `organizaciones.wikidata_id` y
    `personas.wikidata_id`/`orcid`) hacia las tablas `*_autoridades`, siguiendo
    el patrón personas_autoridades/organizaciones_autoridades de Colección
    Maturana. `wikidata` (nombre corto, histórico) tampoco debe reaparecer."""
    columnas_lugar = {row[1] for row in conn.execute("PRAGMA table_info(lugares)")}
    assert not (columnas_lugar & {"wikidata_id", "wikidata", "geonames_id"})

    columnas_org = {row[1] for row in conn.execute("PRAGMA table_info(organizaciones)")}
    assert not (columnas_org & {"wikidata_id", "wikidata"})

    columnas_per = {row[1] for row in conn.execute("PRAGMA table_info(personas)")}
    assert not (columnas_per & {"wikidata_id", "wikidata", "orcid"})


def test_tablas_autoridades_tienen_estado_verificacion_valido(conn):
    """Toda fila de *_autoridades debe declarar su estado de verificación
    (verificado/sin_verificar/descartado) — "nunca en silencio": no se
    puede asumir un identificador externo verificado sin decirlo."""
    for tabla in ("personas_autoridades", "organizaciones_autoridades", "lugares_autoridades"):
        estados = {row[0] for row in conn.execute(f"SELECT DISTINCT estado_verificacion FROM {tabla}")}
        assert estados, f"{tabla} no tiene filas"
        assert estados <= {"verificado", "sin_verificar", "descartado"}


def test_tablas_autoridades_no_tienen_duplicados_vigentes(conn):
    """El índice parcial ux_*_autoridades_vigente garantiza como máximo un
    identificador activo (no descartado) por entidad+fuente; se verifica
    aquí también a nivel de datos, no solo de constraint."""
    consultas = {
        "personas_autoridades": "id_agente",
        "organizaciones_autoridades": "id_organizacion",
        "lugares_autoridades": "id_lugar",
    }
    for tabla, id_col in consultas.items():
        filas = conn.execute(
            f"SELECT {id_col}, fuente_autoridad, COUNT(*) FROM {tabla} "
            f"WHERE estado_verificacion <> 'descartado' "
            f"GROUP BY {id_col}, fuente_autoridad HAVING COUNT(*) > 1"
        ).fetchall()
        assert filas == [], f"{tabla} tiene identificadores vigentes duplicados: {filas}"


def test_wikidata_q1138865_fue_descartado_y_reemplazado(conn):
    """Verificado en vivo contra la API de Wikidata (2026-12-21): Q1138865
    es "Cranes" (banda musical), no el Museo Nacional de Bellas Artes.
    Q775376 ("Museo Nacional de Bellas Artes") es el QID correcto, cruzado
    contra organizaciones_autoridades de Colección Maturana (ORG_0000001)."""
    descartado = conn.execute(
        "SELECT estado_verificacion FROM organizaciones_autoridades "
        "WHERE id_organizacion = 'ORG_0002' AND identificador_externo = 'Q1138865'"
    ).fetchone()
    assert descartado == ("descartado",)

    verificado = conn.execute(
        "SELECT estado_verificacion FROM organizaciones_autoridades "
        "WHERE id_organizacion = 'ORG_0002' AND identificador_externo = 'Q775376'"
    ).fetchone()
    assert verificado == ("verificado",)


def test_qids_erroneos_de_la_segunda_ronda_quedan_descartados(conn):
    """AUDITORIA_DATASET_2026-12-21.md §10.1: Q3329153 (museo francés, no el
    MAC) y Q328 (English Wikipedia, no Wikimedia Argentina), más las 3
    reutilizaciones de QIDs ya confirmados como erróneos que el primer
    chequeo de duplicados (solo dentro de `lugares`) no había detectado."""
    filas = conn.execute(
        "SELECT 'organizaciones' AS tabla, id_organizacion AS id_entidad, identificador_externo, estado_verificacion "
        "FROM organizaciones_autoridades WHERE identificador_externo IN ('Q3329153', 'Q328', 'Q232438', 'Q2931448') "
        "UNION ALL "
        "SELECT 'lugares', id_lugar, identificador_externo, estado_verificacion "
        "FROM lugares_autoridades WHERE identificador_externo = 'Q3329153'"
    ).fetchall()
    ids_esperados = {
        ("organizaciones", "ORG_0001", "Q3329153"),
        ("organizaciones", "ORG_0017", "Q328"),
        ("organizaciones", "ORG_0003", "Q232438"),
        ("organizaciones", "ORG_0025", "Q2931448"),
        ("lugares", "LOC_0002", "Q3329153"),
    }
    encontrados = {(f[0], f[1], f[2]) for f in filas}
    assert ids_esperados <= encontrados, f"faltan filas esperadas: {ids_esperados - encontrados}"
    for _, _, _, estado in filas:
        assert estado == "descartado"


def test_relaciones_grafo_lod_no_tiene_columna_ano_duplicada(conn):
    """Auditoría §2: ano/año coexistían en Relaciones_Grafo_LOD."""
    columnas = {row[1] for row in conn.execute("PRAGMA table_info(relaciones_grafo_lod)")}
    assert "anio_edtf" in columnas
    assert "ano" not in columnas
    assert "año" not in columnas


def test_personas_no_tiene_columnas_de_identificadores_repetidas(conn):
    """Auditoría §9 hallazgo B: linkedin_url/academia_edu_url/
    google_scholar_url/arteinformado_url/github_url salieron de `personas`
    hacia personas_identificadores (grupo repetido en columnas, 42/43 filas
    con 2+ pobladas)."""
    columnas = {row[1] for row in conn.execute("PRAGMA table_info(personas)")}
    repetidas = {"linkedin_url", "academia_edu_url", "google_scholar_url",
                 "arteinformado_url", "github_url"}
    assert not (columnas & repetidas), f"columnas repetidas aún presentes: {columnas & repetidas}"


def test_personas_no_tiene_rol_principal_ni_nacionalidad(conn):
    """Revisión del 21/12/2026 (MODELO_ENTIDAD_RELACION.md §9): rol_principal
    (42/43 filas, 98%, con '|') y nacionalidad (8/43, doble nacionalidad)
    salieron a personas_roles/personas_nacionalidades. nacionalidad tenía
    además un defecto RDF real: se exportaba como un único literal compuesto
    en schema:nationality en vez de un triple por nacionalidad."""
    columnas = {row[1] for row in conn.execute("PRAGMA table_info(personas)")}
    assert "rol_principal" not in columnas
    assert "nacionalidad" not in columnas

    n_personas = conn.execute("SELECT COUNT(*) FROM personas").fetchone()[0]
    n_con_rol = conn.execute("SELECT COUNT(DISTINCT id_agente) FROM personas_roles").fetchone()[0]
    n_con_nacionalidad = conn.execute("SELECT COUNT(DISTINCT id_agente) FROM personas_nacionalidades").fetchone()[0]
    assert n_con_rol == n_personas, "toda persona debe tener al menos un rol en personas_roles"
    assert n_con_nacionalidad <= n_personas

    for tabla, col in [("personas_roles", "rol"), ("personas_nacionalidades", "nacionalidad")]:
        con_pipe = conn.execute(f"SELECT COUNT(*) FROM {tabla} WHERE {col} LIKE '%|%'").fetchone()[0]
        assert con_pipe == 0, f"{tabla}.{col} todavía tiene filas con '|' sin partir"


def test_tesauro_conceptos_no_tiene_terminos_alternativos_en_la_tabla_base(conn):
    """Auditoría §9 hallazgo A: terminos_alternativos (skos:altLabel, 21/21
    filas con '|') salió a tesauro_conceptos_alt_labels."""
    columnas = {row[1] for row in conn.execute("PRAGMA table_info(tesauro_conceptos)")}
    assert "terminos_alternativos" not in columnas


def test_tesauro_conceptos_no_tiene_esquema_clasificacion_en_texto_libre(conn):
    """UNE-ISO 25964-1 (§3 ítem 2 de BIBLIOGRAFIA_FUNDAMENTOS.md): la faceta/
    esquema de clasificación salió a tesauro_facetas con FK, dejó de ser
    TEXT libre sin tabla propia (21/21 filas con un valor distinto, mismo
    antipatrón H6 de coleccion_maturana)."""
    columnas = {row[1] for row in conn.execute("PRAGMA table_info(tesauro_conceptos)")}
    assert "esquema_clasificacion" not in columnas
    assert "id_faceta" in columnas

    n_facetas = conn.execute("SELECT COUNT(*) FROM tesauro_facetas").fetchone()[0]
    assert n_facetas == 21


def test_tesauro_conceptos_relaciones_existe_vacia_sin_relaciones_inventadas(conn):
    """UNE-ISO 25964-1: tabla de relaciones jerárquica/asociativa entre
    conceptos, creada lista para poblar pero sin filas -- no hay evidencia
    en el dataset actual de qué conceptos se relacionan entre sí, e
    inventarlo violaría "nunca adivinado" (ver db/schema.sql, comentario
    de la tabla)."""
    columnas = {row[1] for row in conn.execute("PRAGMA table_info(tesauro_conceptos_relaciones)")}
    assert {"id_concepto", "tipo_relacion", "id_concepto_relacionado"} <= columnas

    n = conn.execute("SELECT COUNT(*) FROM tesauro_conceptos_relaciones").fetchone()[0]
    assert n == 0, "no se esperan relaciones inventadas sin evidencia editorial"


def test_periodos_no_usan_guion_crudo_como_separador_de_rango(conn):
    """Auditoría §11 (EDTF): 'YYYY-YYYY'/'YYYY-presente' no es EDTF Level 0/1
    (el separador de intervalo es '/', el final abierto es '..'). Verifica
    que ninguna fila use el formato incorrecto tras la corrección."""
    import re

    patron_rango_crudo = re.compile(r"^\d{4}-\d{4}$|^\d{4}-presente$")

    filas = conn.execute(
        "SELECT id_agente, periodo_actividad FROM personas WHERE periodo_actividad IS NOT NULL"
    ).fetchall()
    malos = [f for f in filas if patron_rango_crudo.match(f[1] or "")]
    assert not malos, f"personas.periodo_actividad con rango no-EDTF: {malos}"

    filas = conn.execute(
        "SELECT id_relacion, anio_edtf FROM relaciones_grafo_lod WHERE anio_edtf IS NOT NULL"
    ).fetchall()
    malos = [f for f in filas if patron_rango_crudo.match(f[1] or "")]
    assert not malos, f"relaciones_grafo_lod.anio_edtf con rango no-EDTF: {malos}"

    filas = conn.execute(
        "SELECT id_actividad, periodo_inicio FROM actividades WHERE periodo_inicio IS NOT NULL"
    ).fetchall()
    malos = [f for f in filas if re.match(r"^\d{4}-\d{4}$", f[1] or "")]
    assert not malos, f"actividades.periodo_inicio con rango sin dividir: {malos}"
