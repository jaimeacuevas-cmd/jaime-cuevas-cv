#!/usr/bin/env python3
"""Migración de una sola vía: data/CV_Dataset_Maestro_Jaime_Cuevas.xlsx -> db/jaime_cuevas.db.

El .xlsx sigue siendo la interfaz de edición humana (ver DATA_DICTIONARY.md);
este script se reescribe entera la base cada vez que se ejecuta y nunca se
edita `db/jaime_cuevas.db` a mano (por eso está en .gitignore).

Principio rector (heredado de la revisión de coleccion_maturana, ver
AUDITORIA_DATASET_2026-12-21.md): nada se corrige ni se descarta en silencio.
- Una corrección 100% mecánica (desplazamiento de columna, columna gemela,
  grafía no canónica) se aplica y se deja constancia en
  data/reportes/correcciones_automaticas.csv.
- Un dato que no se puede resolver con certeza (ID duplicado, FK que no
  existe, nombre libre sin match, predicado fuera de vocabulario) NO se
  adivina: se excluye de esa tabla/relación puntual y queda documentado en
  el reporte correspondiente, en estado equivalente a lo que
  coleccion_maturana llama "pendiente_revision_humana".

Uso: python3 -I scripts/migrar_xlsx_a_sqlite.py
"""

from __future__ import annotations

import csv
import json
import re
import sqlite3
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.etl.ingestion import ExcelReader  # noqa: E402

XLSX_PATH = ROOT / "data" / "CV_Dataset_Maestro_Jaime_Cuevas.xlsx"
SCHEMA_PATH = ROOT / "db" / "schema.sql"
DB_PATH = ROOT / "db" / "jaime_cuevas.db"
REPORTS_DIR = ROOT / "data" / "reportes"

GEO_COLS = [
    "nodo_origen", "coordenadas_origen", "nodo_destino", "coordenadas_destino",
    "tipo_geometria", "escala_territorial", "concepto_espacial",
]
SENTINELS_VACIO = {"", "[n/a]", "[vacío]", "[vacio]"}
PRECISION_VALUES = {"exact", "centroid", "approximate"}
VALORES_VERDADEROS = {"true", "1", "si", "sí", "yes"}
PREFIJOS_ENTIDAD = ("PER_", "ORG_", "LOC_", "CON_", "EDU_", "CAR_", "PUB_", "EXP_", "PRJ_", "COM_", "DIG_")
RE_ANOTACION = re.compile(r"\s*\([^)]*\)\s*$")

REPORTES_CONOCIDOS = [
    "correcciones_automaticas",
    "ids_duplicados",
    "fk_invalida",
    "relaciones_predicado_rechazado",
    "nombres_libres_sin_resolver",
]


# ---------------------------------------------------------------------------
# Utilidades de texto
# ---------------------------------------------------------------------------

def _norm(v: Any) -> Optional[str]:
    if v is None:
        return None
    if isinstance(v, float):
        # pandas convierte una columna entera con celdas vacías a float
        # (NaN obliga a float64); sin esto, un año como 2025 quedaría
        # guardado como el texto "2025.0" en vez de "2025".
        v = int(v) if v.is_integer() else v
    s = str(v).strip()
    return s if s else None


def _es_vacio(s: Optional[str]) -> bool:
    return s is None or s.lower() in SENTINELS_VACIO


def _num(v: Any) -> Optional[float]:
    return None if v in ("", None) else v


def _bool01(v: Any) -> int:
    s = _norm(v)
    return 1 if s is not None and _sin_acentos(s.lower()) in VALORES_VERDADEROS else 0


def _sin_acentos(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def _tokens(s: str) -> Set[str]:
    return set(re.findall(r"[a-z]+", _sin_acentos(s.lower())))


# ---------------------------------------------------------------------------
# Reportes (nunca en silencio)
# ---------------------------------------------------------------------------

class Reportes:
    def __init__(self) -> None:
        self._filas: Dict[str, List[dict]] = {}

    def agregar(self, reporte: str, fila: dict) -> None:
        self._filas.setdefault(reporte, []).append(fila)

    def guardar(self) -> Dict[str, int]:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        resumen = {}
        for nombre in REPORTES_CONOCIDOS:
            path = REPORTS_DIR / f"{nombre}.csv"
            filas = self._filas.get(nombre, [])
            if not filas:
                if path.exists():
                    path.unlink()
                resumen[nombre] = 0
                continue
            columnas = list(filas[0].keys())
            with path.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=columnas)
                w.writeheader()
                w.writerows(filas)
            resumen[nombre] = len(filas)
        return resumen


# ---------------------------------------------------------------------------
# Lectura y chequeos genéricos
# ---------------------------------------------------------------------------

def leer_filas(reader: ExcelReader, hoja: str) -> List[dict]:
    df = reader.read_sheet(hoja)
    filas = df.fillna("").to_dict("records")
    return [r for r in filas if any(v != "" for v in r.values())]


def filtrar_duplicados(filas: List[dict], id_col: str, hoja: str, reportes: Reportes) -> List[dict]:
    """Si un ID aparece más de una vez en su hoja, NINGUNA de sus filas se
    carga (no es seguro elegir una al azar): ambas quedan documentadas en
    ids_duplicados.csv, pendientes de que un humano corrija el .xlsx."""
    conteo = Counter(r[id_col] for r in filas)
    duplicados = {k for k, v in conteo.items() if v > 1}
    if not duplicados:
        return filas
    limpias = []
    for r in filas:
        if r[id_col] in duplicados:
            reportes.agregar("ids_duplicados", {
                "hoja": hoja,
                "id_duplicado": r[id_col],
                "fila_completa_json": json.dumps(r, ensure_ascii=False, default=str),
            })
        else:
            limpias.append(r)
    return limpias


def resolver_fk(valor: Any, universo: Set[str], reportes: Reportes, hoja: str,
                 id_fila: str, columna: str, texto_libre: str = "") -> Optional[str]:
    v = _norm(valor)
    if _es_vacio(v):
        return None
    if v in universo:
        return v
    reportes.agregar("fk_invalida", {
        "hoja": hoja, "id_fila": id_fila, "columna": columna,
        "valor_original": v, "texto_libre_preservado": _norm(texto_libre) or "",
    })
    return None


def _extraer_geo_fila(r: dict) -> Optional[dict]:
    valores = {}
    for c in GEO_COLS:
        v = _norm(r.get(c))
        if v is not None and v.lower() in SENTINELS_VACIO:
            v = None
        valores[c] = v
    if not any(v is not None for v in valores.values()):
        return None
    return valores


def insertar_eventos_geo(cur: sqlite3.Cursor, eventos: List[dict]) -> None:
    cols = ["tipo_entidad", "id_entidad"] + GEO_COLS
    placeholders = ",".join("?" for _ in cols)
    for e in eventos:
        cur.execute(f"INSERT INTO eventos_geograficos ({','.join(cols)}) VALUES ({placeholders})",
                    [e[c] for c in cols])


def cargar_entidad_con_geo(cur: sqlite3.Cursor, reader: ExcelReader, reportes: Reportes,
                            hoja: str, tabla: str, id_col: str, cols: List[str],
                            fk_cols: Dict[str, Tuple[Set[str], Optional[str]]],
                            tipo_entidad_geo: str) -> Tuple[List[dict], List[dict]]:
    """Carga una hoja con bloque geoespacial (auditoría §5) a su tabla y
    extrae ese bloque a eventos_geograficos. fk_cols mapea columna_fk ->
    (universo de IDs válidos, columna con el nombre libre a preservar)."""
    filas = leer_filas(reader, hoja)
    filas = filtrar_duplicados(filas, id_col, hoja, reportes)
    placeholders = ",".join("?" for _ in cols)
    eventos = []
    for r in filas:
        valores = []
        for c in cols:
            if c in fk_cols:
                universo, texto_libre_col = fk_cols[c]
                texto_libre = r.get(texto_libre_col, "") if texto_libre_col else ""
                valores.append(resolver_fk(r.get(c), universo, reportes, hoja, r[id_col], c, texto_libre))
            else:
                valores.append(_norm(r.get(c)))
        cur.execute(f"INSERT INTO {tabla} ({','.join(cols)}) VALUES ({placeholders})", valores)
        geo = _extraer_geo_fila(r)
        if geo:
            eventos.append({"tipo_entidad": tipo_entidad_geo, "id_entidad": r[id_col], **geo})
    return filas, eventos


# ---------------------------------------------------------------------------
# Resolución de nombres libres a personas (coautores, co-curadores, artistas)
# ---------------------------------------------------------------------------

def construir_indice_personas(filas_personas: List[dict]) -> Tuple[Dict[str, str], List[Tuple[Set[str], str]]]:
    exacto: Dict[str, str] = {}
    por_tokens: List[Tuple[Set[str], str]] = []
    for r in filas_personas:
        pid = r["id_agente"]
        for campo in ("nombre_completo", "nombre_corto"):
            nombre = _norm(r.get(campo))
            if nombre:
                exacto[_sin_acentos(nombre.lower())] = pid
        nombre_completo = _norm(r.get("nombre_completo"))
        if nombre_completo:
            por_tokens.append((_tokens(nombre_completo), pid))
    return exacto, por_tokens


def resolver_persona_libre(nombre_crudo: str, exacto: Dict[str, str],
                            por_tokens: List[Tuple[Set[str], str]]) -> Optional[str]:
    sin_anotacion = RE_ANOTACION.sub("", nombre_crudo).strip()
    clave = _sin_acentos(sin_anotacion.lower())
    if clave in exacto:
        return exacto[clave]
    tokens = _tokens(sin_anotacion)
    if tokens:
        candidatos = {pid for tset, pid in por_tokens if tokens.issubset(tset)}
        if len(candidatos) == 1:
            return next(iter(candidatos))
    return None


def explotar_union(cur: sqlite3.Cursor, tabla: str, col_id_padre: str, col_valor_libre: str,
                    filas: List[dict], campo_origen: str, personas_ids: Set[str],
                    exacto: Dict[str, str], por_tokens: List[Tuple[Set[str], str]],
                    hoja: str, reportes: Reportes) -> None:
    """Normaliza un campo '|'-separado (auditoría §4) a una tabla de unión.
    Nunca se descarta un valor por no tener match: queda en col_valor_libre."""
    for r in filas:
        crudo = r.get(campo_origen)
        if _norm(crudo) is None:
            continue
        orden = 0
        for tok in str(crudo).split("|"):
            tok_norm = _norm(tok)
            if tok_norm is None:
                continue
            if tok_norm.lower() in SENTINELS_VACIO:
                reportes.agregar("nombres_libres_sin_resolver", {
                    "hoja": hoja, "id_fila": r[col_id_padre], "campo": campo_origen,
                    "valor_original": tok_norm,
                    "accion": "omitido: marcador de ausencia, no representa una relación real",
                })
                continue
            orden += 1
            if tok_norm.startswith("PER_"):
                id_agente = tok_norm if tok_norm in personas_ids else None
            else:
                id_agente = resolver_persona_libre(tok_norm, exacto, por_tokens)
            if id_agente is None:
                reportes.agregar("nombres_libres_sin_resolver", {
                    "hoja": hoja, "id_fila": r[col_id_padre], "campo": campo_origen,
                    "valor_original": tok_norm,
                    "accion": "conservado como texto libre (sin id_agente que lo resuelva con certeza)",
                })
            cur.execute(
                f"INSERT INTO {tabla} ({col_id_padre}, orden, id_agente, {col_valor_libre}) VALUES (?,?,?,?)",
                (r[col_id_padre], orden, id_agente, tok_norm),
            )


# ---------------------------------------------------------------------------
# Correcciones puntuales y deterministas (documentadas en correcciones_automaticas)
# ---------------------------------------------------------------------------

def _coalesce_wikidata(r: dict, reportes: Reportes, id_lugar: str) -> Optional[str]:
    """Colapsa wikidata_id/wikidata (auditoría §6); prioriza wikidata_id."""
    wid = _norm(r.get("wikidata_id"))
    wid2 = _norm(r.get("wikidata"))
    if not _es_vacio(wid):
        return wid
    if not _es_vacio(wid2):
        reportes.agregar("correcciones_automaticas", {
            "hoja": "Lugares_y_Sedes", "id_fila": id_lugar, "campo": "wikidata_id",
            "valor_original": f"wikidata_id vacío, wikidata={wid2!r}",
            "valor_corregido": f"wikidata_id={wid2!r} (recuperado de la columna gemela 'wikidata')",
            "motivo": "columnas gemelas wikidata_id/wikidata (auditoría §6)",
        })
        return wid2
    return None


def _corregir_lugar_precision(r: dict, reportes: Reportes, id_lugar: str) -> Tuple[int, Optional[str]]:
    """Corrige el desplazamiento de columna detectado en 5 filas (auditoría
    §8): 'is_user_primary' solo admite booleanos; cuando contiene un valor
    del vocabulario de precision_type y esa columna está vacía, el valor
    perteneciente a precision_type se movió una columna a la izquierda."""
    valor = _norm(r.get("is_user_primary"))
    precision = _norm(r.get("precision_type"))
    if valor is not None and valor.lower() in PRECISION_VALUES and precision is None:
        reportes.agregar("correcciones_automaticas", {
            "hoja": "Lugares_y_Sedes", "id_fila": id_lugar, "campo": "is_user_primary/precision_type",
            "valor_original": f"is_user_primary={valor!r}, precision_type=vacío",
            "valor_corregido": f"is_user_primary=0 (valor real no recuperable; se usa el default), precision_type={valor!r}",
            "motivo": "desplazamiento de columna (auditoría §8): el valor pertenece al vocabulario de precision_type",
        })
        return 0, valor
    return _bool01(valor), precision


# ---------------------------------------------------------------------------
# Relaciones_Grafo_LOD
# ---------------------------------------------------------------------------

CANON_PREDICADOS = {
    "crm:P129_is_subject_of": "crm:P129i_is_subject_of",
    "crm:P129_subject_of": "crm:P129i_is_subject_of",
}


def _parece_predicado(s: Optional[str]) -> bool:
    return s is not None and ":" in s and s.split(":", 1)[0] in ("crm", "schema", "dcat", "rdfs", "skos")


def _parece_id_entidad(s: Optional[str]) -> bool:
    return s is not None and s.startswith(PREFIJOS_ENTIDAD)


def cargar_relaciones(cur: sqlite3.Cursor, reader: ExcelReader, reportes: Reportes,
                       predicados_validos: Set[str]) -> Tuple[int, int]:
    filas = leer_filas(reader, "Relaciones_Grafo_LOD")
    insertadas = 0
    for r in filas:
        id_rel = r["id_relacion"]
        id_origen = _norm(r["id_origen"])
        predicado = _norm(r["predicado_cidoc"])
        id_destino = _norm(r["id_destino"])

        # 1) Desplazamiento de columna (auditoría §1).
        if (predicado and not _parece_predicado(predicado) and _parece_id_entidad(predicado)
                and id_destino and _parece_predicado(id_destino)):
            reportes.agregar("correcciones_automaticas", {
                "hoja": "Relaciones_Grafo_LOD", "id_fila": id_rel, "campo": "predicado_cidoc/id_destino",
                "valor_original": f"predicado_cidoc={predicado!r}, id_destino={id_destino!r}",
                "valor_corregido": f"predicado_cidoc={id_destino!r}, id_destino={predicado!r}",
                "motivo": "desplazamiento de columna (auditoría §1): el predicado real estaba en id_destino",
            })
            predicado, id_destino = id_destino, predicado

        # 2) Grafía no canónica (auditoría §3).
        if predicado in CANON_PREDICADOS:
            nuevo = CANON_PREDICADOS[predicado]
            reportes.agregar("correcciones_automaticas", {
                "hoja": "Relaciones_Grafo_LOD", "id_fila": id_rel, "campo": "predicado_cidoc",
                "valor_original": predicado, "valor_corregido": nuevo,
                "motivo": "grafía no canónica (auditoría §3): se unifica a la forma con sufijo 'i'",
            })
            predicado = nuevo

        # 3) Columnas gemelas ano/año (auditoría §2).
        ano = _norm(r.get("ano"))
        anio_alt = _norm(r.get("año"))
        if ano is None and anio_alt is not None:
            reportes.agregar("correcciones_automaticas", {
                "hoja": "Relaciones_Grafo_LOD", "id_fila": id_rel, "campo": "anio_edtf",
                "valor_original": f"ano vacío, año={anio_alt!r}",
                "valor_corregido": f"anio_edtf={anio_alt!r} (recuperado de la columna gemela 'año')",
                "motivo": "columnas gemelas ano/año (auditoría §2)",
            })
            anio_edtf = anio_alt
        elif ano is not None and anio_alt is not None and ano != anio_alt:
            reportes.agregar("correcciones_automaticas", {
                "hoja": "Relaciones_Grafo_LOD", "id_fila": id_rel, "campo": "anio_edtf",
                "valor_original": f"ano={ano!r}, año={anio_alt!r} (conflicto real, no observado en la auditoría original)",
                "valor_corregido": f"anio_edtf={ano!r} (se prioriza 'ano'; revisar manualmente)",
                "motivo": "columnas gemelas ano/año en conflicto",
            })
            anio_edtf = ano
        else:
            anio_edtf = ano

        # 4) Vocabulario cerrado: bloquea estructuralmente el bug de origen.
        if predicado not in predicados_validos:
            reportes.agregar("relaciones_predicado_rechazado", {
                "id_relacion": id_rel, "id_origen": id_origen, "predicado_cidoc": predicado,
                "id_destino": id_destino, "descripcion_semantica": _norm(r.get("descripcion_semantica")),
                "motivo": "predicado fuera del vocabulario controlado tras aplicar las correcciones conocidas",
            })
            continue

        cur.execute(
            "INSERT INTO relaciones_grafo_lod (id_relacion,id_origen,predicado_cidoc,id_destino,anio_edtf,"
            "descripcion_semantica) VALUES (?,?,?,?,?,?)",
            (id_rel, id_origen, predicado, id_destino, anio_edtf, _norm(r.get("descripcion_semantica"))),
        )
        insertadas += 1
    return insertadas, len(filas)


# ---------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------

def main() -> None:
    reportes = Reportes()
    reader = ExcelReader(str(XLSX_PATH))

    if DB_PATH.exists():
        DB_PATH.unlink()
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    cur = conn.cursor()

    predicados_validos = {row[0] for row in cur.execute("SELECT predicado FROM predicados_permitidos")}

    # --- personas ---
    filas_personas = leer_filas(reader, "Agentes_y_Artistas")
    filas_personas = filtrar_duplicados(filas_personas, "id_agente", "Agentes_y_Artistas", reportes)
    cols_personas = ["id_agente", "nombre_completo", "nombre_corto", "rol_principal", "tipo_agente",
                      "nacionalidad", "periodo_actividad", "orcid", "url_perfil_o_bio", "wikidata_id",
                      "linkedin_url", "academia_edu_url", "google_scholar_url", "arteinformado_url",
                      "github_url", "perfil_profesional"]
    for r in filas_personas:
        cur.execute(
            f"INSERT INTO personas ({','.join(cols_personas)}) VALUES ({','.join('?' * len(cols_personas))})",
            [_norm(r.get(c)) for c in cols_personas],
        )
    personas_ids = {r["id_agente"] for r in filas_personas}
    exacto, por_tokens = construir_indice_personas(filas_personas)

    # --- organizaciones ---
    filas_orgs = leer_filas(reader, "Organizaciones")
    filas_orgs = filtrar_duplicados(filas_orgs, "id_organizacion", "Organizaciones", reportes)
    cols_orgs = ["id_organizacion", "sigla", "nombre_oficial", "tipo_institucion", "ciudad", "pais",
                 "url_oficial", "wikidata_id"]
    for r in filas_orgs:
        cur.execute(
            f"INSERT INTO organizaciones ({','.join(cols_orgs)}) VALUES ({','.join('?' * len(cols_orgs))})",
            [_norm(r.get(c)) for c in cols_orgs],
        )
    orgs_ids = {r["id_organizacion"] for r in filas_orgs}

    # --- lugares (coalesce wikidata, corrige desplazamiento is_user_primary/precision_type) ---
    filas_lugares = leer_filas(reader, "Lugares_y_Sedes")
    filas_lugares = filtrar_duplicados(filas_lugares, "id_lugar", "Lugares_y_Sedes", reportes)
    for r in filas_lugares:
        id_lugar = r["id_lugar"]
        wikidata_id = _coalesce_wikidata(r, reportes, id_lugar)
        is_user_primary, precision_type = _corregir_lugar_precision(r, reportes, id_lugar)
        parent_org_id = resolver_fk(r.get("parent_org_id"), orgs_ids, reportes, "Lugares_y_Sedes",
                                     id_lugar, "parent_org_id")
        cur.execute(
            "INSERT INTO lugares (id_lugar,toponimo,tipo_lugar,comuna_distrito,ciudad,pais,latitud,longitud,"
            "geonames_id,wikidata_id,parent_org_id,is_user_primary,precision_type,descripcion,why_relevant,"
            "micro_summary,is_core) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (id_lugar, _norm(r.get("toponimo")), _norm(r.get("tipo_lugar")), _norm(r.get("comuna_distrito")),
             _norm(r.get("ciudad")), _norm(r.get("pais")), _num(r.get("latitud")), _num(r.get("longitud")),
             _norm(r.get("geonames_id")), wikidata_id, parent_org_id, is_user_primary, precision_type,
             _norm(r.get("descripcion")), _norm(r.get("why_relevant")), _norm(r.get("micro_summary")),
             _bool01(r.get("is_core"))),
        )
    lugares_ids = {r["id_lugar"] for r in filas_lugares}

    # --- tesauro_conceptos ---
    filas_conceptos = leer_filas(reader, "Tesauro_SKOS")
    filas_conceptos = filtrar_duplicados(filas_conceptos, "id_concepto", "Tesauro_SKOS", reportes)
    cols_conceptos = ["id_concepto", "termino_preferente", "terminos_alternativos", "definicion_alcance",
                       "uri_aat_getty", "esquema_clasificacion"]
    for r in filas_conceptos:
        cur.execute(
            f"INSERT INTO tesauro_conceptos ({','.join(cols_conceptos)}) VALUES ({','.join('?' * len(cols_conceptos))})",
            [_norm(r.get(c)) for c in cols_conceptos],
        )

    # --- entidades con bloque geoespacial (auditoría §5) ---
    eventos_geo: List[dict] = []

    _, geo = cargar_entidad_con_geo(
        cur, reader, reportes, "Formacion_Academica", "formacion_academica", "id_formacion",
        ["id_formacion", "id_agente", "nivel_formativo", "nombre_programa", "institucion", "id_organizacion",
         "ano_inicio", "ano_fin", "distincion", "url_institucional_programa"],
        {"id_organizacion": (orgs_ids, "institucion")}, "formacion_academica",
    )
    eventos_geo += geo

    _, geo = cargar_entidad_con_geo(
        cur, reader, reportes, "Trayectoria_Laboral", "trayectoria_laboral", "id_cargo",
        ["id_cargo", "id_agente", "cargo_o_rol", "institucion", "id_organizacion", "periodo_inicio",
         "periodo_fin", "competencias_y_herramientas", "logros_destacados", "url_institucion"],
        {"id_organizacion": (orgs_ids, "institucion")}, "trayectoria_laboral",
    )
    eventos_geo += geo

    filas_publicaciones, geo = cargar_entidad_con_geo(
        cur, reader, reportes, "Publicaciones", "publicaciones", "id_publicacion",
        ["id_publicacion", "id_agente", "tipo_publicacion", "titulo_publicacion", "editorial_institucion",
         "id_organizacion_editorial", "ano", "isbn_identificador", "indexacion", "url_publicacion_o_catalogo",
         "abstract_resumen", "palabras_clave", "drive_pdf_url"],
        {"id_organizacion_editorial": (orgs_ids, "editorial_institucion")}, "publicaciones",
    )
    eventos_geo += geo
    explotar_union(cur, "publicaciones_autores", "id_publicacion", "nombre_libre", filas_publicaciones,
                    "coautores_editores", personas_ids, exacto, por_tokens, "Publicaciones", reportes)

    filas_exposiciones, geo = cargar_entidad_con_geo(
        cur, reader, reportes, "Exposiciones_Curadurias", "exposiciones_curadurias", "id_exposicion",
        ["id_exposicion", "id_agente", "rol_desempenado", "titulo_exposicion", "institucion_lugar",
         "id_organizacion_sede", "ano", "fecha_inicio", "fecha_fin", "url_cartelera_o_registro",
         "drive_dossier_url", "id_lugar_origen", "id_lugar_destino", "texto_curatorial_resumen",
         "palabras_clave_curatoria"],
        {
            "id_organizacion_sede": (orgs_ids, "institucion_lugar"),
            "id_lugar_origen": (lugares_ids, "nodo_origen"),
            "id_lugar_destino": (lugares_ids, "nodo_destino"),
        },
        "exposiciones_curadurias",
    )
    eventos_geo += geo
    explotar_union(cur, "exposiciones_cocuradores", "id_exposicion", "valor_libre", filas_exposiciones,
                    "id_co_curadores", personas_ids, exacto, por_tokens, "Exposiciones_Curadurias", reportes)
    explotar_union(cur, "exposiciones_artistas", "id_exposicion", "valor_libre", filas_exposiciones,
                    "id_artistas_involucrados", personas_ids, exacto, por_tokens, "Exposiciones_Curadurias", reportes)

    _, geo = cargar_entidad_con_geo(
        cur, reader, reportes, "Proyectos_y_Fondos", "proyectos_y_fondos", "id_proyecto",
        ["id_proyecto", "id_agente", "rol_desempenado", "nombre_proyecto_o_premio",
         "institucion_agencia_financiamiento", "id_organizacion_financiera", "ano_adjudicacion",
         "url_proyecto_o_resolucion"],
        {"id_organizacion_financiera": (orgs_ids, "institucion_agencia_financiamiento")}, "proyectos_y_fondos",
    )
    eventos_geo += geo

    _, geo = cargar_entidad_con_geo(
        cur, reader, reportes, "Medios_y_Congresos", "medios_y_congresos", "id_comunicacion",
        ["id_comunicacion", "id_agente", "formato", "tema_titulo", "evento_o_medio", "id_organizacion_medio",
         "ano", "url_medio_o_registro"],
        {"id_organizacion_medio": (orgs_ids, "evento_o_medio")}, "medios_y_congresos",
    )
    eventos_geo += geo

    _, geo = cargar_entidad_con_geo(
        cur, reader, reportes, "Portafolio_Digital_Web", "portafolio_digital", "id_digital",
        ["id_digital", "id_agente", "tipo_proyecto", "nombre_proyecto", "institucion_o_url",
         "id_organizacion_asociada", "url_plataforma_web", "repo_o_sparql_url", "impacto_o_descripcion",
         "texto_alternativo_wcag"],
        {"id_organizacion_asociada": (orgs_ids, "institucion_o_url")}, "portafolio_digital",
    )
    eventos_geo += geo

    insertar_eventos_geo(cur, eventos_geo)

    # --- relaciones_grafo_lod ---
    insertadas, total_relaciones = cargar_relaciones(cur, reader, reportes, predicados_validos)

    conn.commit()

    # Auto-verificación: ninguna FK real debe quedar rota (ver plan, paso de verificación).
    violaciones = list(cur.execute("PRAGMA foreign_key_check"))
    if violaciones:
        for v in violaciones:
            print(f"  ¡FK rota! {v}", file=sys.stderr)
        conn.close()
        sys.exit(f"ABORTADO: {len(violaciones)} violaciones de integridad referencial — ver arriba.")

    resumen_reportes = reportes.guardar()
    conn.close()

    print(f"Base creada en {DB_PATH.relative_to(ROOT)}")
    print(f"  personas: {len(personas_ids)}  organizaciones: {len(orgs_ids)}  lugares: {len(lugares_ids)}")
    print(f"  relaciones_grafo_lod: {insertadas}/{total_relaciones} "
          f"({total_relaciones - insertadas} rechazadas, ver reporte)")
    print(f"  eventos_geograficos: {len(eventos_geo)}")
    print("Reportes en data/reportes/ (0 filas = archivo eliminado si existía de una corrida anterior):")
    for nombre, n in resumen_reportes.items():
        print(f"  {nombre}.csv: {n} filas")


if __name__ == "__main__":
    main()
