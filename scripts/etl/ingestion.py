"""Ingestion module - lee el dataset maestro desde Excel (histórico) o desde SQLite."""

import logging
import sqlite3
from pathlib import Path
from typing import Dict, List, Any

import pandas as pd
from openpyxl import load_workbook

logger = logging.getLogger(__name__)


class ExcelReader:
    """Lee el .xlsx histórico (data/CV_Dataset_Maestro_Jaime_Cuevas.xlsx).

    Desde CHANGELOG [1.4.0] el .xlsx ya no es la interfaz de edición humana
    (la reemplazan data/csv/*.csv, ver scripts/migrar_csv_a_sqlite.py); esta
    clase se conserva solo como referencia histórica y no la usa el pipeline.
    """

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
        self.excel_path = Path(excel_path)
        if not self.excel_path.exists():
            raise FileNotFoundError(f"Excel file not found: {excel_path}")
        logger.info(f"Initialized ExcelReader for: {self.excel_path}")

    def read_sheet(self, sheet_name: str) -> pd.DataFrame:
        try:
            df = pd.read_excel(self.excel_path, sheet_name=sheet_name)
            logger.info(f"Read sheet '{sheet_name}': {len(df)} rows, {len(df.columns)} columns")
            return df
        except Exception as e:
            logger.error(f"Failed to read sheet '{sheet_name}': {e}")
            raise

    def read_all_sheets(self) -> Dict[str, List[Dict[str, Any]]]:
        result = {}
        for sheet_name, entity_type in self.SHEET_TYPE_MAP.items():
            if entity_type == 'Link':
                continue
            try:
                df = self.read_sheet(sheet_name)
                rows = df.fillna('').to_dict('records')
                rows = [r for r in rows if any(v for v in r.values() if v != '')]
                result.setdefault(entity_type, []).extend(rows)
                logger.info(f"  → {entity_type}: {len(rows)} valid rows")
            except Exception as e:
                logger.warning(f"Error reading sheet '{sheet_name}': {e}")
                continue
        return result

    def read_relations(self) -> List[Dict[str, Any]]:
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
    """Lee db/jaime_cuevas.db (generado por scripts/migrar_csv_a_sqlite.py,
    esquema v2: ver db/schema.sql y MODELO_ENTIDAD_RELACION.md) y reconstruye
    la misma forma de filas que ExcelReader usaba (mismas claves en español,
    mismo bloque geoespacial de 7 columnas, mismos campos '|'-separados como
    coautores_editores/id_co_curadores/id_artistas_involucrados/
    palabras_clave/competencias_y_herramientas/logros_destacados/
    tipo_proyecto) a partir de la tabla única `actividades` + sus extensiones
    y uniones.

    Así DataTransformer no necesita cambiar: lo único que cambia es de dónde
    sale cada columna (antes 7 tablas, ahora una sola con discriminador de
    tipo). read_relations() además agrega las relaciones que CHANGELOG
    [1.4.0] deriva automáticamente desde las columnas estructurales (ver
    MODELO_ENTIDAD_RELACION.md §4) en vez de mantenerlas a mano.
    """

    GEO_COLS = ['nodo_origen', 'coordenadas_origen', 'nodo_destino', 'coordenadas_destino',
                'tipo_geometria', 'escala_territorial', 'concepto_espacial']

    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        if not self.db_path.exists():
            raise FileNotFoundError(
                f"SQLite DB not found: {db_path}. "
                "Run scripts/migrar_csv_a_sqlite.py first to generate it from data/csv/."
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

    def _autoridades(self, tabla: str, id_col: str, fuente: str) -> Dict[str, str]:
        """{id_entidad: identificador_externo} vigente (no descartado) de
        una fuente de autoridad externa, para personas/organizaciones/lugares_autoridades."""
        return {r[0]: r[1] for r in self.conn.execute(
            f"SELECT {id_col}, identificador_externo FROM {tabla} "
            f"WHERE fuente_autoridad = ? AND estado_verificacion <> 'descartado'",
            (fuente,),
        )}

    def _identificadores_por_persona(self, tipo: str) -> Dict[str, str]:
        return {r[0]: r[1] for r in self.conn.execute(
            "SELECT id_agente, valor FROM personas_identificadores WHERE tipo = ?", (tipo,)
        )}

    def _multivaluado_por_persona(self, tabla: str, columna_valor: str) -> Dict[str, List[str]]:
        """{id_agente: [valores en orden]} de personas_roles/personas_nacionalidades
        (mismo patrón que _geo_por_actividad() para escala_territorial/concepto_espacial)."""
        out: Dict[str, List[str]] = {}
        for id_agente, valor in self.conn.execute(
            f"SELECT id_agente, {columna_valor} FROM {tabla} ORDER BY id_agente, orden"
        ):
            out.setdefault(id_agente, []).append(valor)
        return out

    def read_verificaciones_autoridades(self) -> List[Dict[str, Any]]:
        """PROV-O (BIBLIOGRAFIA_FUNDAMENTOS.md §3 ítem 6): filas de
        personas_autoridades/organizaciones_autoridades/lugares_autoridades
        con fecha_consulta_edtf no vacía -- cada una documenta un evento de
        verificación real (prov:Activity) contra una fuente de autoridad
        externa, haya concluido en 'verificado' o en 'descartado' (a
        diferencia de _autoridades(), que descarta las 'descartado': aquí
        interesa la actividad de verificación en sí, no solo su resultado
        vigente)."""
        filas: List[Dict[str, Any]] = []
        for tabla, id_col in (
            ('personas_autoridades', 'id_agente'),
            ('organizaciones_autoridades', 'id_organizacion'),
            ('lugares_autoridades', 'id_lugar'),
        ):
            for r in self.conn.execute(
                f"SELECT {id_col} AS id_entidad, fuente_autoridad, identificador_externo, "
                f"estado_verificacion, fecha_consulta_edtf FROM {tabla} "
                f"WHERE fecha_consulta_edtf IS NOT NULL AND fecha_consulta_edtf <> ''"
            ):
                filas.append(dict(r))
        return filas

    def _conceptos(self) -> List[Dict[str, Any]]:
        """tesauro_conceptos + nombre_faceta (antes esquema_clasificacion, TEXT
        libre -- UNE-ISO 25964-1 §2.1) + terminos_alternativos reconstruido
        desde tesauro_conceptos_alt_labels (antes columna directa; moverlo a
        tabla propia en [1.4.0] rompió en silencio Concept.alt_terms, nunca
        detectado hasta ahora)."""
        alt_labels: Dict[str, List[str]] = {}
        for r in self.conn.execute(
            "SELECT id_concepto, termino_alternativo FROM tesauro_conceptos_alt_labels "
            "ORDER BY id_concepto, termino_alternativo"
        ):
            alt_labels.setdefault(r[0], []).append(r[1])

        filas = self._rows(
            "SELECT tc.*, tf.nombre_faceta FROM tesauro_conceptos tc "
            "LEFT JOIN tesauro_facetas tf ON tf.id_faceta = tc.id_faceta"
        )
        for f in filas:
            f['esquema_clasificacion'] = f.pop('nombre_faceta') or ''
            f['terminos_alternativos'] = ' | '.join(alt_labels.get(f['id_concepto'], []))
        return filas

    # -----------------------------------------------------------------
    # Reconstrucción del bloque geoespacial (antes copiado en 7 hojas,
    # ahora una sola tabla eventos_geograficos con FK real a actividades).
    # -----------------------------------------------------------------
    def _geo_por_actividad(self) -> Dict[str, Dict[str, str]]:
        escalas: Dict[int, List[str]] = {}
        for r in self.conn.execute("SELECT id_evento_geo, escala FROM eventos_geograficos_escalas"):
            escalas.setdefault(r[0], []).append(r[1])
        conceptos: Dict[int, List[str]] = {}
        for r in self.conn.execute("SELECT id_evento_geo, concepto_libre FROM eventos_geograficos_conceptos"):
            conceptos.setdefault(r[0], []).append(r[1])

        geo: Dict[str, Dict[str, str]] = {}
        for r in self._rows("SELECT * FROM eventos_geograficos"):
            geo[r['id_actividad']] = {
                'nodo_origen': r['nodo_origen'],
                'coordenadas_origen': r['coordenadas_origen'],
                'nodo_destino': r['nodo_destino'],
                'coordenadas_destino': r['coordenadas_destino'],
                'tipo_geometria': r['tipo_geometria'],
                'escala_territorial': ' | '.join(escalas.get(r['id_evento_geo'], [])),
                'concepto_espacial': ' | '.join(conceptos.get(r['id_evento_geo'], [])),
            }
        return geo

    def _geo_vacio(self) -> Dict[str, str]:
        return {c: '' for c in self.GEO_COLS}

    def _palabras_por_actividad(self, categoria: str) -> Dict[str, List[str]]:
        agrupado: Dict[str, List[str]] = {}
        for r in self.conn.execute(
            "SELECT id_actividad, palabra FROM actividades_palabras_clave WHERE categoria = ? ORDER BY id_actividad, palabra",
            (categoria,),
        ):
            agrupado.setdefault(r[0], []).append(r[1])
        return agrupado

    def _agentes_por_actividad(self, rol: str) -> Dict[str, List[str]]:
        agrupado: Dict[str, List[str]] = {}
        for r in self.conn.execute(
            "SELECT id_actividad, orden, COALESCE(id_agente, nombre_libre) AS valor "
            "FROM actividades_agentes WHERE rol = ? ORDER BY id_actividad, orden",
            (rol,),
        ):
            agrupado.setdefault(r[0], []).append(r[2])
        return agrupado

    def _lugares_por_actividad(self, rol_lugar: str) -> Dict[str, str]:
        return {r[0]: r[1] for r in self.conn.execute(
            "SELECT id_actividad, id_lugar FROM actividades_lugares WHERE rol_lugar = ?", (rol_lugar,)
        )}

    def _actividades(self, tipo_actividad: str, tabla_extension: str = None) -> List[Dict[str, Any]]:
        """Filas de `actividades` de un tipo dado, con su tabla de extensión
        (si tiene) ya unida."""
        if tabla_extension:
            sql = (f"SELECT a.*, e.* FROM actividades a "
                   f"LEFT JOIN {tabla_extension} e ON e.id_actividad = a.id_actividad "
                   f"WHERE a.tipo_actividad = ?")
        else:
            sql = "SELECT a.* FROM actividades a WHERE a.tipo_actividad = ?"
        return self._rows(sql, (tipo_actividad,))

    def _con_geo(self, filas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        geo = self._geo_por_actividad()
        for f in filas:
            f.update(geo.get(f['id_actividad'], self._geo_vacio()))
        return filas

    def _formacion_academica(self) -> List[Dict[str, Any]]:
        filas = self._con_geo(self._actividades('formacion_academica', 'actividades_formacion'))
        resultado = []
        for f in filas:
            resultado.append({
                **f,
                'id_formacion': f['id_actividad'], 'nombre_programa': f['titulo'],
                'institucion': f['institucion_libre'], 'ano_inicio': f['periodo_inicio'], 'ano_fin': f['periodo_fin'],
                'url_institucional_programa': f['url_principal'],
            })
        return resultado

    def _trayectoria_laboral(self) -> List[Dict[str, Any]]:
        competencias = self._palabras_por_actividad('competencia')
        logros = self._palabras_por_actividad('logro')
        filas = self._con_geo(self._actividades('trayectoria_laboral'))
        resultado = []
        for f in filas:
            resultado.append({
                **f,
                'id_cargo': f['id_actividad'], 'cargo_o_rol': f['titulo'], 'institucion': f['institucion_libre'],
                'url_institucion': f['url_principal'],
                'competencias_y_herramientas': ' | '.join(competencias.get(f['id_actividad'], [])),
                'logros_destacados': ' | '.join(logros.get(f['id_actividad'], [])),
            })
        return resultado

    def _publicaciones(self) -> List[Dict[str, Any]]:
        palabras = self._palabras_por_actividad('tematica')
        autores = self._agentes_por_actividad('autor')
        filas = self._con_geo(self._actividades('publicacion', 'actividades_publicacion'))
        resultado = []
        for f in filas:
            resultado.append({
                **f,
                'id_publicacion': f['id_actividad'], 'titulo_publicacion': f['titulo'],
                'editorial_institucion': f['institucion_libre'], 'id_organizacion_editorial': f['id_organizacion'],
                'ano': f['periodo_inicio'], 'url_publicacion_o_catalogo': f['url_principal'],
                'abstract_resumen': f['descripcion'],
                'palabras_clave': ' | '.join(palabras.get(f['id_actividad'], [])),
                'coautores_editores': ' | '.join(autores.get(f['id_actividad'], [])),
            })
        return resultado

    def _exposiciones(self) -> List[Dict[str, Any]]:
        palabras = self._palabras_por_actividad('tematica')
        cocuradores = self._agentes_por_actividad('cocurador')
        artistas = self._agentes_por_actividad('artista')
        lugar_origen = self._lugares_por_actividad('origen')
        lugar_destino = self._lugares_por_actividad('destino')
        filas = self._con_geo(self._actividades('exposicion_curaduria', 'actividades_exposicion'))
        resultado = []
        for f in filas:
            resultado.append({
                **f,
                'id_exposicion': f['id_actividad'], 'titulo_exposicion': f['titulo'],
                'institucion_lugar': f['institucion_libre'], 'id_organizacion_sede': f['id_organizacion'],
                'ano': f['periodo_inicio'][:4] if f['periodo_inicio'] else '',
                'fecha_inicio': f['periodo_inicio'], 'fecha_fin': f['periodo_fin'],
                'url_cartelera_o_registro': f['url_principal'], 'texto_curatorial_resumen': f['descripcion'],
                'palabras_clave_curatoria': ' | '.join(palabras.get(f['id_actividad'], [])),
                'id_co_curadores': ' | '.join(cocuradores.get(f['id_actividad'], [])),
                'id_artistas_involucrados': ' | '.join(artistas.get(f['id_actividad'], [])),
                'id_lugar_origen': lugar_origen.get(f['id_actividad'], ''),
                'id_lugar_destino': lugar_destino.get(f['id_actividad'], ''),
            })
        return resultado

    def _proyectos_y_fondos(self) -> List[Dict[str, Any]]:
        filas = self._con_geo(self._actividades('proyecto_fondo'))
        resultado = []
        for f in filas:
            resultado.append({
                **f,
                'id_proyecto': f['id_actividad'], 'nombre_proyecto_o_premio': f['titulo'],
                'institucion_agencia_financiamiento': f['institucion_libre'],
                'id_organizacion_financiera': f['id_organizacion'],
                'ano_adjudicacion': f['periodo_inicio'], 'url_proyecto_o_resolucion': f['url_principal'],
            })
        return resultado

    def _medios_y_congresos(self) -> List[Dict[str, Any]]:
        filas = self._con_geo(self._actividades('medio_congreso', 'actividades_medio'))
        resultado = []
        for f in filas:
            resultado.append({
                **f,
                'id_comunicacion': f['id_actividad'], 'tema_titulo': f['titulo'],
                'evento_o_medio': f['institucion_libre'], 'id_organizacion_medio': f['id_organizacion'],
                'ano': f['periodo_inicio'], 'url_medio_o_registro': f['url_principal'],
            })
        return resultado

    def _portafolio_digital(self) -> List[Dict[str, Any]]:
        palabras = self._palabras_por_actividad('tematica')
        filas = self._con_geo(self._actividades('portafolio_digital', 'actividades_portafolio'))
        resultado = []
        for f in filas:
            resultado.append({
                **f,
                'id_digital': f['id_actividad'], 'nombre_proyecto': f['titulo'],
                'institucion_o_url': f['institucion_libre'], 'id_organizacion_asociada': f['id_organizacion'],
                'url_plataforma_web': f['url_principal'], 'impacto_o_descripcion': f['descripcion'],
                'tipo_proyecto': ' | '.join(palabras.get(f['id_actividad'], [])),
            })
        return resultado

    def read_all_sheets(self) -> Dict[str, List[Dict[str, Any]]]:
        """Misma forma de salida que ExcelReader.read_all_sheets()."""
        orcid = self._autoridades('personas_autoridades', 'id_agente', 'orcid')
        wikidata_org = self._autoridades('organizaciones_autoridades', 'id_organizacion', 'wikidata')
        wikidata_loc = self._autoridades('lugares_autoridades', 'id_lugar', 'wikidata')
        geonames_loc = self._autoridades('lugares_autoridades', 'id_lugar', 'geonames')
        linkedin = self._identificadores_por_persona('linkedin')
        academia = self._identificadores_por_persona('academia_edu')
        scholar = self._identificadores_por_persona('google_scholar')
        arteinformado = self._identificadores_por_persona('arteinformado')
        github = self._identificadores_por_persona('github')
        roles = self._multivaluado_por_persona('personas_roles', 'rol')
        nacionalidades = self._multivaluado_por_persona('personas_nacionalidades', 'nacionalidad')

        personas = self._rows("SELECT * FROM personas")
        for p in personas:
            p['orcid'] = orcid.get(p['id_agente'], '')
            p['linkedin_url'] = linkedin.get(p['id_agente'], '')
            p['academia_edu_url'] = academia.get(p['id_agente'], '')
            p['google_scholar_url'] = scholar.get(p['id_agente'], '')
            p['arteinformado_url'] = arteinformado.get(p['id_agente'], '')
            p['github_url'] = github.get(p['id_agente'], '')
            # rol_principal/nacionalidad salen de personas_roles/personas_nacionalidades
            # (antes columnas '|'-separadas, ver db/schema.sql y MODELO_ENTIDAD_RELACION.md
            # §9); se reconstruyen aquí con el mismo patrón ' | '.join() ya usado para
            # escala_territorial/concepto_espacial, así DataTransformer no cambia. El
            # defecto RDF real de 'nacionalidad' (schema:nationality compuesto) se
            # corrige en output_generator.py, no aquí -- lo que se reconstruye aquí es
            # solo la forma de fila 'estilo xlsx', no cómo se exporta a RDF.
            p['rol_principal'] = ' | '.join(roles.get(p['id_agente'], []))
            p['nacionalidad'] = ' | '.join(nacionalidades.get(p['id_agente'], []))

        organizaciones = self._rows("SELECT * FROM organizaciones")
        for o in organizaciones:
            o['wikidata_id'] = wikidata_org.get(o['id_organizacion'], '')

        lugares = self._rows("SELECT * FROM lugares")
        for loc in lugares:
            loc['wikidata_id'] = wikidata_loc.get(loc['id_lugar'], '')
            loc['geonames_id'] = geonames_loc.get(loc['id_lugar'], '')

        return {
            'Agent': personas,
            'Organization': organizaciones,
            'Location': lugares,
            'Concept': self._conceptos(),
            'Education': self._formacion_academica(),
            'Position': self._trayectoria_laboral(),
            'Publication': self._publicaciones(),
            'Exhibition': self._exposiciones(),
            'Project': self._proyectos_y_fondos(),
            'Media': self._medios_y_congresos(),
            'DigitalHeritage': self._portafolio_digital(),
        }

    def _relaciones_derivadas(self) -> List[Dict[str, Any]]:
        """Relaciones que CHANGELOG [1.4.0] ya no mantiene a mano porque se
        desprenden directamente de las columnas estructurales de
        `actividades` (ver MODELO_ENTIDAD_RELACION.md §4): el agente que
        realizó cada actividad (P14i_performed) y el lugar/sede donde
        ocurrió (P7_took_place_at, cuando existe esa columna)."""
        derivadas = []
        for r in self.conn.execute("SELECT id_actividad, id_agente FROM actividades"):
            derivadas.append({
                'id_relacion': f"DERIVADA_AGENTE_{r[0]}", 'id_origen': r[1],
                'predicado_cidoc': 'crm:P14i_performed', 'id_destino': r[0],
                'ano': '', 'descripcion_semantica': '',
            })
        for r in self.conn.execute(
            "SELECT id_actividad, id_organizacion FROM actividades WHERE rol_organizacion = 'sede' AND id_organizacion IS NOT NULL"
        ):
            derivadas.append({
                'id_relacion': f"DERIVADA_SEDE_{r[0]}", 'id_origen': r[0],
                'predicado_cidoc': 'crm:P7_took_place_at', 'id_destino': r[1],
                'ano': '', 'descripcion_semantica': '',
            })
        for r in self.conn.execute("SELECT id_actividad, id_lugar FROM actividades_lugares"):
            derivadas.append({
                'id_relacion': f"DERIVADA_LUGAR_{r[0]}_{r[1]}", 'id_origen': r[0],
                'predicado_cidoc': 'crm:P7_took_place_at', 'id_destino': r[1],
                'ano': '', 'descripcion_semantica': '',
            })
        return derivadas

    def read_relations(self) -> List[Dict[str, Any]]:
        """Misma forma que ExcelReader.read_relations(); anio_edtf ya
        unifica ano/año (auditoría §2) y se expone como 'ano'. Incluye,
        además de lo almacenado en relaciones_grafo_lod (ya solo el 85% no
        derivable, ver MODELO_ENTIDAD_RELACION.md §4), las relaciones
        generadas automáticamente desde actividades/actividades_lugares."""
        almacenadas = self._rows(
            "SELECT id_relacion, id_origen, predicado_cidoc, id_destino, "
            "anio_edtf AS ano, descripcion_semantica FROM relaciones_grafo_lod"
        )
        return almacenadas + self._relaciones_derivadas()
