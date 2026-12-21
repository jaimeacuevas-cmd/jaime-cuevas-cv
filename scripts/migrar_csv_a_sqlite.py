#!/usr/bin/env python3
"""Migración de una sola vía: data/csv/*.csv -> db/jaime_cuevas.db.

Reemplaza scripts/migrar_xlsx_a_sqlite.py (CHANGELOG [1.3.0]): el .xlsx deja
de ser la interfaz de edición humana. Ahora cada tabla de db/schema.sql tiene
su propio CSV en data/csv/ — ya llegan normalizados (1FN/2FN/3FN por
construcción, ver MODELO_ENTIDAD_RELACION.md), así que este loader es mucho
más simple que el anterior: no hay que explotar '|' ni extraer bloques
geoespaciales duplicados, solo cargar cada archivo en su tabla y dejar que
las FK reales de SQLite (PRAGMA foreign_keys = ON) atrapen cualquier
inconsistencia.

Principio rector (heredado de la migración anterior, ver
AUDITORIA_DATASET_2026-12-21.md): nada se corrige ni se descarta en silencio.
Una fila que viola una FK o una PK no se inserta, pero se registra completa
en data/reportes/filas_rechazadas.csv con el motivo exacto — nunca se omite
sin dejar rastro.

Uso: python3 -I scripts/migrar_csv_a_sqlite.py
"""
from __future__ import annotations

import csv
import sqlite3
import sys
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
CSV_DIR = ROOT / "data" / "csv"
SCHEMA_PATH = ROOT / "db" / "schema.sql"
DB_PATH = ROOT / "db" / "jaime_cuevas.db"
REPORTS_DIR = ROOT / "data" / "reportes"

# Orden de carga: cada tabla después de todo aquello a lo que referencia.
ORDEN_CARGA = [
    "predicados_permitidos",
    "tipos_actividad",
    "personas",
    "organizaciones",
    "lugares",
    "tesauro_facetas",
    "tesauro_conceptos",
    "personas_identificadores",
    "personas_roles",
    "personas_nacionalidades",
    "personas_autoridades",
    "organizaciones_autoridades",
    "lugares_autoridades",
    "tesauro_conceptos_alt_labels",
    "tesauro_conceptos_relaciones",
    "actividades",
    "actividades_formacion",
    "actividades_publicacion",
    "actividades_exposicion",
    "actividades_medio",
    "actividades_portafolio",
    "actividades_agentes",
    "actividades_palabras_clave",
    "actividades_lugares",
    "eventos_geograficos",
    "eventos_geograficos_escalas",
    "eventos_geograficos_conceptos",
    "relaciones_grafo_lod",
]

# Columnas INTEGER/REAL que no deben insertarse como texto vacío -> None.
COLUMNAS_NUMERICAS = {
    "eventos_geograficos": {"id_evento_geo"},
    "eventos_geograficos_conceptos": {"id_evento_geo_concepto", "id_evento_geo"},
    "lugares": {"latitud", "longitud", "is_user_primary", "is_core"},
    "actividades_agentes": {"orden"},
    "exposiciones_cocuradores": {"orden"},
    "personas_roles": {"orden"},
    "personas_nacionalidades": {"orden"},
}

# Universos de ID conocidos para validar las FK polimórficas de
# relaciones_grafo_lod (id_origen/id_destino no son FK declarables en SQL).
TABLAS_UNIVERSO_ID = {
    "personas": "id_agente",
    "organizaciones": "id_organizacion",
    "lugares": "id_lugar",
    "tesauro_conceptos": "id_concepto",
    "actividades": "id_actividad",
}


def _valor(v: Optional[str], columna: str, tabla: str):
    if v is None or v == "":
        return None
    if columna in COLUMNAS_NUMERICAS.get(tabla, set()):
        try:
            return int(v)
        except ValueError:
            return float(v)
    return v


class Reportes:
    def __init__(self):
        self.filas: dict[str, list[dict]] = {}

    def agregar(self, nombre: str, fila: dict):
        self.filas.setdefault(nombre, []).append(fila)

    def escribir(self):
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        for nombre in ["filas_rechazadas", "relaciones_lod_invalidas"]:
            ruta = REPORTS_DIR / f"{nombre}.csv"
            filas = self.filas.get(nombre, [])
            if filas:
                columnas = []
                for fila in filas:
                    for c in fila.keys():
                        if c not in columnas:
                            columnas.append(c)
                with open(ruta, "w", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=columnas, restval="")
                    w.writeheader()
                    w.writerows(filas)
            elif ruta.exists():
                ruta.unlink()


def cargar_tabla(conn: sqlite3.Connection, nombre: str, reportes: Reportes, universo_ids: set[str]):
    ruta = CSV_DIR / f"{nombre}.csv"
    if not ruta.exists():
        print(f"  (sin archivo {nombre}.csv, se omite)")
        return 0

    with open(ruta, newline="", encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    if not filas:
        return 0

    columnas = list(filas[0].keys())
    cur = conn.cursor()
    insertadas = 0

    for fila_csv in filas:
        valores = {c: _valor(fila_csv.get(c), c, nombre) for c in columnas}

        if nombre == "relaciones_grafo_lod":
            faltantes = [c for c in ("id_origen", "id_destino") if valores[c] not in universo_ids]
            if faltantes:
                reportes.agregar("relaciones_lod_invalidas", {
                    **fila_csv,
                    "motivo": f"{'/'.join(faltantes)} no existe en ningún universo de ID conocido",
                })
                continue

        placeholders = ", ".join(["?"] * len(columnas))
        sql = f"INSERT INTO {nombre} ({', '.join(columnas)}) VALUES ({placeholders})"
        try:
            cur.execute(sql, [valores[c] for c in columnas])
            insertadas += 1
        except sqlite3.IntegrityError as exc:
            reportes.agregar("filas_rechazadas", {**fila_csv, "tabla": nombre, "motivo": str(exc)})

    conn.commit()
    return insertadas


def main():
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA_PATH.read_text())

    reportes = Reportes()
    universo_ids: set[str] = set()
    conteos = {}

    print(f"Cargando {CSV_DIR} -> {DB_PATH}")
    for nombre in ORDEN_CARGA:
        n = cargar_tabla(conn, nombre, reportes, universo_ids)
        conteos[nombre] = n
        print(f"  {nombre}: {n} filas")
        if nombre in TABLAS_UNIVERSO_ID:
            cur = conn.cursor()
            cur.execute(f"SELECT {TABLAS_UNIVERSO_ID[nombre]} FROM {nombre}")
            universo_ids.update(r[0] for r in cur.fetchall())

    cur = conn.cursor()
    cur.execute("PRAGMA foreign_key_check")
    violaciones = cur.fetchall()
    if violaciones:
        conn.close()
        sys.exit(f"ABORTADO: PRAGMA foreign_key_check encontró {len(violaciones)} violaciones: {violaciones}")

    reportes.escribir()
    conn.close()

    print("\nBase creada sin violaciones de integridad referencial.")
    rechazadas = len(reportes.filas.get("filas_rechazadas", []))
    lod_invalidas = len(reportes.filas.get("relaciones_lod_invalidas", []))
    if rechazadas or lod_invalidas:
        print(f"  filas_rechazadas.csv: {rechazadas} filas")
        print(f"  relaciones_lod_invalidas.csv: {lod_invalidas} filas")


if __name__ == "__main__":
    main()
