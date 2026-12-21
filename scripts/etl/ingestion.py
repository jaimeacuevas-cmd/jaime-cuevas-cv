"""Ingestion module - lee el dataset maestro desde Excel o desde SQLite."""

import logging
import sqlite3
from pathlib import Path
from typing import Dict, List, Any

import pandas as pd
from openpyxl import load_workbook

logger = logging.getLogger(__name__)


class ExcelReader:
    """Reads and parses Excel master file."""

    # Mapping: Sheet name → Entity type
    SHEET_TYPE_MAP = {
        'Agentes_y_Artistas': 'Agent',
        'Organizaciones': 'Organization',
        'Lugares_y_Sedes': 'Location',
        'Tesauro_SKOS': 'Concept',
        'Formacion_Academica': 'Education',
        'Trayectoria_Laboral': 'Position',
        'Publicaciones': 'Publication',
        'Exposiciones_Curadurias': 'Exhibition',
        'Proyectos_y_Fondos': 'Project',
        'Medios_y_Congresos': 'Media',
        'Portafolio_Digital_Web': 'DigitalHeritage',
        'Relaciones_Grafo_LOD': 'Link',
    }

    def __init__(self, excel_path: str):
        """Initialize Excel reader with path to master file."""
        self.excel_path = Path(excel_path)
        if not self.excel_path.exists():
            raise FileNotFoundError(f"Excel file not found: {excel_path}")

        logger.info(f"Initialized ExcelReader for: {self.excel_path}")

    def read_sheet(self, sheet_name: str) -> pd.DataFrame:
        """
        Read single sheet from Excel.
        Returns DataFrame with minimal cleaning.
        """
        try:
            df = pd.read_excel(self.excel_path, sheet_name=sheet_name)
            logger.info(f"Read sheet '{sheet_name}': {len(df)} rows, {len(df.columns)} columns")
            return df
        except Exception as e:
            logger.error(f"Failed to read sheet '{sheet_name}': {e}")
            raise

    def read_all_sheets(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Read all entity sheets (excludes Relaciones_Grafo_LOD for now).
        Returns dict: {'Agent': [...rows...], 'Organization': [...], ...}
        """
        result = {}

        for sheet_name, entity_type in self.SHEET_TYPE_MAP.items():
            if entity_type == 'Link':
                # Handle relations separately
                continue

            try:
                df = self.read_sheet(sheet_name)

                # Convert to list of dicts
                rows = df.fillna('').to_dict('records')

                # Filter out completely empty rows
                rows = [r for r in rows if any(v for v in r.values() if v != '')]

                if entity_type not in result:
                    result[entity_type] = []

                result[entity_type].extend(rows)
                logger.info(f"  → {entity_type}: {len(rows)} valid rows")

            except Exception as e:
                logger.warning(f"Error reading sheet '{sheet_name}': {e}")
                continue

        return result

    def read_relations(self) -> List[Dict[str, Any]]:
        """
        Read Relaciones_Grafo_LOD sheet.
        Returns list of relationship records.
        """
        try:
            df = self.read_sheet('Relaciones_Grafo_LOD')
            rows = df.fillna('').to_dict('records')
            rows = [r for r in rows if any(v for v in r.values() if v != '')]

            logger.info(f"Read relations: {len(rows)} valid records")
            return rows

        except Exception as e:
            logger.warning(f"Error reading Relaciones_Grafo_LOD: {e}")
            return []

    def get_sheet_info(self) -> Dict[str, Any]:
        """
        Get metadata about all sheets in workbook.
        Returns dict with sheet names, row counts, etc.
        """
        try:
            wb = load_workbook(self.excel_path)
            info = {}

            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                info[sheet_name] = {
                    'row_count': ws.max_row,
                    'column_count': ws.max_column,
                    'entity_type': self.SHEET_TYPE_MAP.get(sheet_name, 'Unknown'),
                }

            return info

        except Exception as e:
            logger.warning(f"Error reading workbook info: {e}")
            return {}


class SQLiteReader:
    """Lee db/jaime_cuevas.db (generado por scripts/migrar_xlsx_a_sqlite.py)
    y reconstruye exactamente la misma forma de filas que ExcelReader:
    mismas claves en español, mismo bloque geoespacial denormalizado (7
    columnas) y los mismos campos '|'-separados (coautores_editores,
    id_co_curadores, id_artistas_involucrados).

    Así DataTransformer no necesita cambiar: lo único que cambia es que
    los datos ya llegan validados (sin predicados fuera de vocabulario,
    sin columnas gemelas, sin IDs duplicados -- ver
    AUDITORIA_DATASET_2026-12-21.md) en vez de crudos desde el .xlsx.
    ExcelReader se sigue usando, pero solo como entrada de esa migración.
    """

    GEO_COLS = ['nodo_origen', 'coordenadas_origen', 'nodo_destino', 'coordenadas_destino',
                'tipo_geometria', 'escala_territorial', 'concepto_espacial']

    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        if not self.db_path.exists():
            raise FileNotFoundError(
                f"SQLite DB not found: {db_path}. "
                "Run scripts/migrar_xlsx_a_sqlite.py first to generate it from the .xlsx."
            )
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        logger.info(f"Initialized SQLiteReader for: {self.db_path}")

    def _rows(self, sql: str, params: tuple = ()) -> List[Dict[str, Any]]:
        """SELECT que devuelve dicts con '' en vez de NULL, igual que
        ExcelReader (df.fillna('').to_dict('records'))."""
        filas = []
        for r in self.conn.execute(sql, params).fetchall():
            d = dict(r)
            for k, v in d.items():
                if v is None:
                    d[k] = ''
            filas.append(d)
        return filas

    def _geo_por_entidad(self, tipo_entidad: str) -> Dict[str, Dict[str, str]]:
        geo = {}
        for r in self._rows("SELECT * FROM eventos_geograficos WHERE tipo_entidad = ?", (tipo_entidad,)):
            geo[r['id_entidad']] = {c: r[c] for c in self.GEO_COLS}
        return geo

    def _geo_vacio(self) -> Dict[str, str]:
        return {c: '' for c in self.GEO_COLS}

    def _con_geo(self, tabla: str, id_col: str, tipo_entidad: str) -> List[Dict[str, Any]]:
        geo = self._geo_por_entidad(tipo_entidad)
        filas = self._rows(f"SELECT * FROM {tabla}")
        for f in filas:
            f.update(geo.get(f[id_col], self._geo_vacio()))
        return filas

    def _publicaciones(self) -> List[Dict[str, Any]]:
        autores = self._rows(
            "SELECT id_publicacion, orden, nombre_libre FROM publicaciones_autores ORDER BY id_publicacion, orden"
        )
        por_pub: Dict[str, List[str]] = {}
        for a in autores:
            por_pub.setdefault(a['id_publicacion'], []).append(a['nombre_libre'])
        filas = self._con_geo('publicaciones', 'id_publicacion', 'publicaciones')
        for f in filas:
            f['coautores_editores'] = ' | '.join(por_pub.get(f['id_publicacion'], []))
        return filas

    def _exposiciones(self) -> List[Dict[str, Any]]:
        def agrupar(tabla: str) -> Dict[str, List[str]]:
            filas_union = self._rows(
                f"SELECT id_exposicion, orden, COALESCE(id_agente, valor_libre) AS valor "
                f"FROM {tabla} ORDER BY id_exposicion, orden"
            )
            agrupado: Dict[str, List[str]] = {}
            for u in filas_union:
                agrupado.setdefault(u['id_exposicion'], []).append(u['valor'])
            return agrupado

        por_cocurador = agrupar('exposiciones_cocuradores')
        por_artista = agrupar('exposiciones_artistas')
        filas = self._con_geo('exposiciones_curadurias', 'id_exposicion', 'exposiciones_curadurias')
        for f in filas:
            f['id_co_curadores'] = ' | '.join(por_cocurador.get(f['id_exposicion'], []))
            f['id_artistas_involucrados'] = ' | '.join(por_artista.get(f['id_exposicion'], []))
        return filas

    def read_all_sheets(self) -> Dict[str, List[Dict[str, Any]]]:
        """Misma forma de salida que ExcelReader.read_all_sheets()."""
        return {
            'Agent': self._rows("SELECT * FROM personas"),
            'Organization': self._rows("SELECT * FROM organizaciones"),
            'Location': self._rows("SELECT * FROM lugares"),
            'Concept': self._rows("SELECT * FROM tesauro_conceptos"),
            'Education': self._con_geo('formacion_academica', 'id_formacion', 'formacion_academica'),
            'Position': self._con_geo('trayectoria_laboral', 'id_cargo', 'trayectoria_laboral'),
            'Publication': self._publicaciones(),
            'Exhibition': self._exposiciones(),
            'Project': self._con_geo('proyectos_y_fondos', 'id_proyecto', 'proyectos_y_fondos'),
            'Media': self._con_geo('medios_y_congresos', 'id_comunicacion', 'medios_y_congresos'),
            'DigitalHeritage': self._con_geo('portafolio_digital', 'id_digital', 'portafolio_digital'),
        }

    def read_relations(self) -> List[Dict[str, Any]]:
        """Misma forma que ExcelReader.read_relations(); anio_edtf ya
        unifica ano/año (auditoría §2) y se expone como 'ano' para que
        DataTransformer no necesite cambiar esa clave."""
        return self._rows(
            "SELECT id_relacion, id_origen, predicado_cidoc, id_destino, "
            "anio_edtf AS ano, descripcion_semantica FROM relaciones_grafo_lod"
        )
