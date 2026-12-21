"""Data transformation module - maps 12 sheets to unified node/link model."""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

from .utils import (
    validate_orcid, validate_wikidata_qid, validate_id_format,
    validate_coordinates, normalize_na_values, normalize_url, normalize_period,
    normalize_period_range
)

logger = logging.getLogger(__name__)


class DataTransformer:
    """Transforms raw Excel rows into unified CIDOC-CRM node/link structure."""

    # Mapping: Entity type → ID column name in Excel
    ID_COLUMN_MAP = {
        'Agent': 'id_agente',
        'Organization': 'id_organizacion',
        'Location': 'id_lugar',
        'Concept': 'id_concepto',
        'Education': 'id_formacion',
        'Position': 'id_cargo',
        'Publication': 'id_publicacion',
        'Exhibition': 'id_exposicion',
        'Project': 'id_proyecto',
        'Media': 'id_comunicacion',
        'DigitalHeritage': 'id_digital',
    }

    def __init__(self):
        """Initialize transformer with empty state."""
        self.nodes = []
        self.links = []
        self.node_ids = set()
        self.errors = []

    def transform(self, raw_entities: Dict[str, List[Dict]], relations_raw: Optional[List[Dict]] = None):
        """
        Main transformation entry point.
        Input: dict of entity type → rows
        Output: (nodes, links)
        """
        # Transform entity sheets
        for entity_type, rows in raw_entities.items():
            transformer_method = getattr(self, f'_transform_{entity_type.lower()}', None)
            if transformer_method:
                logger.info(f"Transforming {entity_type}: {len(rows)} rows")
                try:
                    entities = transformer_method(rows)
                    self.nodes.extend(entities)
                    logger.info(f"  → {len(entities)} nodes created")
                except Exception as e:
                    logger.error(f"Error transforming {entity_type}: {e}")
                    self.errors.append(f"{entity_type}: {e}")

        # Track node IDs for FK validation later
        for node in self.nodes:
            self.node_ids.add(node['id'])

        # Transform links from relations sheet
        if relations_raw:
            relation_links = self._transform_links(relations_raw)
            self.links.extend(relation_links)
            logger.info(f"Transformed relations: {len(relation_links)} links from relations sheet, total: {len(self.links)} links")

        # Generate implicit links: Agent → Education and Agent → Position
        implicit_links = self._generate_implicit_links(raw_entities)
        self.links.extend(implicit_links)
        logger.info(f"Generated implicit links: {len(implicit_links)} (Agent→Education/Position)")

        # Generate derived location links: Activity→Location via Organization→Location
        derived_links = self._generate_derived_location_links()
        self.links.extend(derived_links)
        logger.info(f"Generated derived location links: {len(derived_links)} (Activity→Location via Org)")

        logger.info(f"Total nodes after transformation: {len(self.nodes)}")

        return self.nodes, self.links

    def _create_base_node(self, entity_type: str, row: Dict, row_idx: int) -> Dict[str, Any]:
        """Create base node with common fields. Uses real ID from Excel."""
        # Get ID column name for this entity type
        id_col = self.ID_COLUMN_MAP.get(entity_type)
        node_id = row.get(id_col, '')

        # Fallback to generating ID if not found (shouldn't happen)
        if not node_id:
            node_id = validate_id_format(entity_type, row_idx + 1)
            logger.warning(f"No ID found in column '{id_col}' for {entity_type} row {row_idx + 1}, generated: {node_id}")

        return {
            'id': node_id,
            'type': entity_type,
            'label': str(row.get('label', '')).strip(),
            'short_name': str(row.get('short_name', '')).strip() or None,
            'category': str(row.get('category', '')).strip() or None,
            'description': str(row.get('description', '')).strip() or None,
            'url': normalize_url(row.get('url')),
            'is_core': bool(row.get('is_core', False)),
            'source_sheet': row.get('_sheet_name', ''),
            'row_number': row_idx + 1,
        }

    def _transform_agent(self, rows: List[Dict]) -> List[Dict]:
        """Transform Agentes_y_Artistas → Agent nodes."""
        nodes = []

        for idx, row in enumerate(rows):
            node = self._create_base_node('Agent', row, idx)

            # Agent-specific fields (using snake_case column names from Excel)
            node.update({
                'label': row.get('nombre_completo', '').strip(),
                'short_name': row.get('nombre_corto', '').strip() or None,
                'category': row.get('tipo_agente', '').strip() or None,
                'nationality': normalize_na_values(row.get('nacionalidad')),
                'role': row.get('rol_principal', '').strip() or None,
                'profile': row.get('perfil_profesional', '').strip() or None,
                'period': normalize_period(row.get('periodo_actividad')),
                'orcid': validate_orcid(row.get('orcid')),
                'wikidata': None,  # Persons never have Wikidata QID
                'urls': {
                    'main': normalize_url(row.get('url_perfil_o_bio')),
                    'scholar': normalize_url(row.get('google_scholar_url')),
                    'github': normalize_url(row.get('github_url')),
                    'linkedin': normalize_url(row.get('linkedin_url')),
                    'academia': normalize_url(row.get('academia_edu_url')),
                    'arteinformado': normalize_url(row.get('arteinformado_url')),
                },
                '_sheet_name': 'Agentes_y_Artistas',
            })

            nodes.append(node)

        return nodes

    def _transform_organization(self, rows: List[Dict]) -> List[Dict]:
        """Transform Organizaciones → Organization nodes."""
        nodes = []

        for idx, row in enumerate(rows):
            node = self._create_base_node('Organization', row, idx)

            node.update({
                'label': row.get('nombre_oficial', '').strip(),
                'short_name': row.get('sigla', '').strip() or None,
                'category': row.get('tipo_institucion', '').strip() or None,
                'city': row.get('ciudad', '').strip() or None,
                'url': normalize_url(row.get('url_web')),
                'wikidata': validate_wikidata_qid(row.get('wikidata_id')),
                '_sheet_name': 'Organizaciones',
            })

            nodes.append(node)

        return nodes

    def _transform_location(self, rows: List[Dict]) -> List[Dict]:
        """Transform Lugares_y_Sedes → Location nodes (with coordinates)."""
        nodes = []

        for idx, row in enumerate(rows):
            node = self._create_base_node('Location', row, idx)

            try:
                lon = row.get('longitud')
                lat = row.get('latitud')
                coordinates = validate_coordinates(float(lon) if lon else None, float(lat) if lat else None)
            except Exception as e:
                logger.warning(f"Invalid coordinates for Location {idx}: {e}")
                coordinates = None

            node.update({
                'label': row.get('toponimo', '').strip(),
                'category': row.get('tipo_lugar', '').strip() or None,
                'city': normalize_na_values(row.get('ciudad')),
                'district': normalize_na_values(row.get('comuna_distrito')),
                'coordinates': list(coordinates) if coordinates else None,
                'wikidata': validate_wikidata_qid(row.get('wikidata_id')),
                'description': row.get('descripcion', '').strip() or None,
                'why_relevant': row.get('por_que_relevante', '').strip() or None,
                'micro_summary': row.get('resumen_micro', '').strip() or None,
                'parent_org_id': row.get('parent_org_id') or None,
                'is_user_primary': bool(row.get('is_user_primary', False)),
                'precision_type': row.get('precision_type', 'exact'),
                '_sheet_name': 'Lugares_y_Sedes',
            })

            # Generate ORG→LOC link if parent_org_id is present
            if node['parent_org_id']:
                # Auditoría CIDOC-CRM (BIBLIOGRAFIA_FUNDAMENTOS.md §3 ítem 7): P87 está
                # deprecada en CIDOC-CRM v7.1.3 (Apéndice de propiedades deprecadas: "use
                # P1 is identified by" / "use P168i defines place" en su lugar) y nunca
                # significó "organización tiene sede en un lugar". El predicado correcto
                # es P74_has_current_or_former_residence (dominio E39_Actor, rango
                # E53_Place; E74_Group ⊑ E39_Actor), ya usado con ese mismo sentido en
                # otras filas de relaciones_grafo_lod.
                org_loc_link = {
                    'id': f"REL_ORG_LOC_{idx+1:04d}",
                    'source': node['parent_org_id'],
                    'target': node['id'],
                    'predicate': 'crm:P74_has_current_or_former_residence',
                    'description': f"Organization {node['parent_org_id']} has location {node['id']}",
                    '_sheet_name': 'Lugares_y_Sedes_GENERATED',
                }
                self.links.append(org_loc_link)

            nodes.append(node)

        return nodes

    def _transform_education(self, rows: List[Dict]) -> List[Dict]:
        """Transform Formacion_Academica → Education nodes."""
        nodes = []

        for idx, row in enumerate(rows):
            node = self._create_base_node('Education', row, idx)

            # Extract coordinates if available
            coordinates = None
            coords_str = row.get('coordenadas_origen', '').strip()
            if coords_str and coords_str not in ['[N/A]', 'N/A', '']:
                try:
                    parts = coords_str.split(',')
                    if len(parts) == 2:
                        lat = float(parts[0].strip())
                        lon = float(parts[1].strip())
                        coordinates = validate_coordinates(lon, lat)
                except (ValueError, TypeError) as e:
                    logger.warning(f"Invalid coordinates for Education {idx}: {coords_str}")

            node.update({
                'label': row.get('nombre_programa', '').strip(),
                'category': row.get('nivel_formativo', '').strip() or None,
                'institution': row.get('institucion', '').strip() or None,
                'period': normalize_period_range(row.get('periodo_inicio'), row.get('periodo_fin')),
                'field': row.get('campo_estudio', '').strip() or None,
                'coordinates': list(coordinates) if coordinates else None,
                '_sheet_name': 'Formacion_Academica',
            })

            nodes.append(node)

        return nodes

    def _transform_position(self, rows: List[Dict]) -> List[Dict]:
        """Transform Trayectoria_Laboral → Position nodes."""
        nodes = []

        for idx, row in enumerate(rows):
            node = self._create_base_node('Position', row, idx)

            # Extract start and end years
            start_year = row.get('periodo_inicio')
            end_year = row.get('periodo_fin')

            node.update({
                'label': row.get('cargo_o_rol', '').strip(),
                'organization': row.get('institucion', '').strip() or None,
                'period': normalize_period(row.get('periodo')),
                'start_year': int(start_year) if start_year else None,
                'end_year': int(end_year) if end_year else None,
                'skills': row.get('competencias_y_herramientas', '').strip() or None,
                'achievements': row.get('logros_destacados', '').strip() or None,
                'description': row.get('descripcion', '').strip() or None,
                '_sheet_name': 'Trayectoria_Laboral',
            })

            nodes.append(node)

        return nodes

    def _transform_publication(self, rows: List[Dict]) -> List[Dict]:
        """Transform Publicaciones → Publication nodes."""
        nodes = []

        for idx, row in enumerate(rows):
            node = self._create_base_node('Publication', row, idx)

            # Handle year range (e.g., "2014-2017") by taking start year
            ano_str = str(row.get('ano', '')).strip() if row.get('ano') else ''
            try:
                if '-' in ano_str:
                    # Range format: take first year
                    year_val = int(ano_str.split('-')[0])
                else:
                    year_val = int(ano_str) if ano_str else None
            except (ValueError, IndexError):
                logger.warning(f"Invalid year format in Publication {row.get('id_publicacion', 'UNKNOWN')}: '{ano_str}'")
                year_val = None

            node.update({
                'label': row.get('titulo_publicacion', '').strip(),
                'category': row.get('tipo_publicacion', '').strip() or None,
                'authors': row.get('coautores_editores', '').strip() or None,
                'year': year_val,
                'url': normalize_url(row.get('doi_o_url')),
                'description': row.get('resumen', '').strip() or None,
                '_sheet_name': 'Publicaciones',
            })

            nodes.append(node)

        return nodes

    def _transform_exhibition(self, rows: List[Dict]) -> List[Dict]:
        """Transform Exposiciones_Curadurias → Exhibition nodes."""
        nodes = []

        for idx, row in enumerate(rows):
            node = self._create_base_node('Exhibition', row, idx)

            node.update({
                'label': row.get('titulo_exposicion', '').strip(),
                'location': row.get('lugar', '').strip() or None,
                'period': normalize_period_range(row.get('periodo_inicio'), row.get('periodo_fin')),
                'role': row.get('rol_desempenado', '').strip() or None,
                'description': row.get('descripcion', '').strip() or None,
                '_sheet_name': 'Exposiciones_Curadurias',
            })

            nodes.append(node)

        return nodes

    def _transform_project(self, rows: List[Dict]) -> List[Dict]:
        """Transform Proyectos_y_Fondos → Project nodes."""
        nodes = []

        for idx, row in enumerate(rows):
            node = self._create_base_node('Project', row, idx)

            node.update({
                'label': row.get('nombre_proyecto_o_premio', '').strip(),
                'funder': row.get('institucion_agencia_financiamiento', '').strip() or None,
                'period': normalize_period_range(row.get('periodo_inicio'), row.get('periodo_fin')),
                'role': row.get('rol_desempenado', '').strip() or None,
                'description': row.get('descripcion', '').strip() or None,
                '_sheet_name': 'Proyectos_y_Fondos',
            })

            nodes.append(node)

        return nodes

    def _transform_media(self, rows: List[Dict]) -> List[Dict]:
        """Transform Medios_y_Congresos → Media nodes."""
        nodes = []

        for idx, row in enumerate(rows):
            node = self._create_base_node('Media', row, idx)

            node.update({
                'label': row.get('tema_titulo', '').strip(),
                'category': row.get('formato', '').strip() or None,
                'event_or_media': row.get('evento_o_medio', '').strip() or None,
                'period': normalize_period_range(row.get('periodo_inicio'), row.get('periodo_fin')),
                'description': row.get('descripcion', '').strip() or None,
                '_sheet_name': 'Medios_y_Congresos',
            })

            nodes.append(node)

        return nodes

    def _transform_digitalheritage(self, rows: List[Dict]) -> List[Dict]:
        """Transform Portafolio_Digital_Web → DigitalHeritage nodes."""
        nodes = []

        for idx, row in enumerate(rows):
            node = self._create_base_node('DigitalHeritage', row, idx)

            node.update({
                'label': row.get('nombre_proyecto', '').strip(),
                # Regresión: usaba institucion_o_url (nombre de institución
                # en texto libre, casi siempre vacío), nunca url_plataforma_web
                # (la URL pública real del proyecto) -- 'url' llegaba casi
                # siempre None, y el botón "visitar" de la ficha nunca
                # aparecía para Patrimonio Digital en el sitio publicado.
                'url': normalize_url(row.get('url_plataforma_web')),
                # CRMdig (BIBLIOGRAFIA_FUNDAMENTOS.md §3 ítem 4): locator del
                # D1 Digital Object en sí (repositorio de código o endpoint
                # SPARQL), distinto de la web pública del proyecto ('url'
                # arriba) -- antes nunca se leía de actividades_portafolio.
                'repo_url': normalize_url(row.get('repo_o_sparql_url')),
                'accessibility_text': row.get('texto_alternativo_wcag', '').strip() or None,
                'category': row.get('tipo_proyecto', '').strip() or None,
                'description': row.get('descripcion', '').strip() or None,
                '_sheet_name': 'Portafolio_Digital_Web',
            })

            nodes.append(node)

        return nodes

    def _transform_concept(self, rows: List[Dict]) -> List[Dict]:
        """Transform Tesauro_SKOS → Concept nodes."""
        nodes = []

        for idx, row in enumerate(rows):
            node = self._create_base_node('Concept', row, idx)

            node.update({
                'label': row.get('termino_preferente', '').strip(),
                'category': 'Concepto',
                'alt_terms': row.get('terminos_alternativos', '').strip() or None,
                'skos_definition': row.get('definicion_alcance', '').strip() or None,
                'aat_getty_uri': row.get('uri_aat_getty', '').strip() or None,
                # UNE-ISO 25964-1: faceta/esquema de clasificación (antes
                # tesauro_conceptos.esquema_clasificacion, TEXT libre sin
                # tabla propia; ahora tesauro_facetas con FK).
                'scheme': row.get('esquema_clasificacion', '').strip() or None,
                'scheme_id': row.get('id_faceta', '').strip() or None,
                '_sheet_name': 'Tesauro_SKOS',
            })

            nodes.append(node)

        return nodes

    def _transform_links(self, relations_raw: List[Dict]) -> List[Dict]:
        """Transform Relaciones_Grafo_LOD → link records.

        relations_raw ya viene validado por SQLiteReader/scripts/migrar_csv_a_sqlite.py:
        predicado_cidoc está garantizado por FK contra predicados_permitidos (no puede
        haber desplazamiento de columna ni grafía no canónica, ver AUDITORIA_DATASET_2026-12-21.md
        §1/§3), así que esta función ya no necesita adivinar filas corruptas -- no pueden existir.
        Cada fila rechazada por el migrador queda documentada en
        data/reportes/relaciones_predicado_rechazado.csv, no aquí.
        """
        links = []
        descartadas = 0

        for idx, row in enumerate(relations_raw):
            source = (row.get('id_origen') or '').strip() or None
            target = (row.get('id_destino') or '').strip() or None

            if not source or not target:
                descartadas += 1
                continue

            links.append({
                'id': row.get('id_relacion') or f"REL_{idx+1:04d}",
                'source': source,
                'target': target,
                'predicate': (row.get('predicado_cidoc') or '').strip(),
                'year': row.get('ano') or None,
                'description': (row.get('descripcion_semantica') or '').strip() or None,
                '_sheet_name': 'Relaciones_Grafo_LOD',
            })

        if descartadas:
            logger.warning(f"Discarded {descartadas} links with missing source/target "
                            f"(should be 0 once la migración a SQLite está completa)")

        return links

    def _generate_derived_location_links(self) -> List[Dict]:
        """Generate Activity→Location links derived from Organization→Location associations."""
        links = []
        link_counter = 2000  # Start at different range to avoid collisions

        # Build org → location mapping from existing links
        org_locations = {}
        for link in self.links:
            if link.get('source', '').startswith('ORG_') and link.get('target', '').startswith('LOC_'):
                org_id = link['source']
                loc_id = link['target']
                if org_id not in org_locations:
                    org_locations[org_id] = []
                if loc_id not in org_locations[org_id]:
                    org_locations[org_id].append(loc_id)
            elif link.get('target', '').startswith('ORG_') and link.get('source', '').startswith('LOC_'):
                org_id = link['target']
                loc_id = link['source']
                if org_id not in org_locations:
                    org_locations[org_id] = []
                if loc_id not in org_locations[org_id]:
                    org_locations[org_id].append(loc_id)

        # For each Activity→Organization link, generate Activity→Location links
        for link in self.links:
            activity_id = None
            org_id = None

            # Check if this is an activity linked to an organization
            if (link.get('source', '').startswith(('EDU_', 'POS_', 'EXP_', 'PUB_', 'PRJ_', 'MED_', 'DIG_'))
                and link.get('target', '').startswith('ORG_')):
                activity_id = link['source']
                org_id = link['target']
            elif (link.get('target', '').startswith(('EDU_', 'POS_', 'EXP_', 'PUB_', 'PRJ_', 'MED_', 'DIG_'))
                  and link.get('source', '').startswith('ORG_')):
                activity_id = link['target']
                org_id = link['source']

            # If we found an activity-org link, generate activity-location links
            if activity_id and org_id and org_id in org_locations:
                for loc_id in org_locations[org_id]:
                    # Check if this link already exists to avoid duplicates
                    link_exists = any(
                        (l.get('source') == activity_id and l.get('target') == loc_id) or
                        (l.get('target') == activity_id and l.get('source') == loc_id)
                        for l in self.links
                    )

                    if not link_exists:
                        # Determine the type of activity for better predicate label
                        activity_prefix = activity_id[:3]
                        if activity_prefix == 'EDU_':
                            predicate_label = 'Se cursó en'
                        elif activity_prefix == 'POS_':
                            predicate_label = 'Se desarrolló en'
                        elif activity_prefix == 'EXP_':
                            predicate_label = 'Se realizó en'
                        elif activity_prefix == 'MED_':
                            predicate_label = 'Se realizó en'
                        else:
                            predicate_label = 'Asociado a'

                        derived_link = {
                            'id': f"IMPL_{link_counter:05d}",
                            'source': activity_id,
                            'target': loc_id,
                            'predicate': 'crm:P7_took_place_at',
                            'predicate_label': predicate_label,
                            'description': f"Derived from {org_id} → {loc_id}",
                            '_sheet_name': 'DERIVED',
                            '_derived': True,
                        }
                        links.append(derived_link)
                        link_counter += 1

        logger.info(f"Generated {len(links)} derived location links from org associations")
        return links

    def _generate_implicit_links(self, raw_entities: Dict[str, List[Dict]]) -> List[Dict]:
        """Generate implicit links: Agent → Education, Agent → Position, and Agent → Exhibition."""
        links = []
        link_counter = 1000  # Start high to avoid collision with explicit REL_ IDs

        # Generate links from Formacion_Academica (Agent → Education, Education → Organization, Education → Location)
        educations = raw_entities.get('Education', [])
        for edu_row in educations:
            agent_id = edu_row.get('id_agente', '').strip()
            edu_id = edu_row.get('id_formacion', '').strip()
            org_id = edu_row.get('id_organizacion', '').strip()
            loc_destino_id = edu_row.get('nodo_destino', '').strip()
            loc_origen_id = edu_row.get('nodo_origen', '').strip()

            # Agent → Education
            if agent_id and edu_id:
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': agent_id,
                    'target': edu_id,
                    'predicate': 'crm:P14i_performed',
                    'predicate_label': 'Realizó/Completó',
                    'description': f"Educational formation: {edu_row.get('nombre_programa', '')}",
                    '_sheet_name': 'Formacion_Academica',
                }
                links.append(link)
                link_counter += 1

            # Education → Organization (if organization exists and has valid format)
            if edu_id and org_id and org_id.startswith('ORG_'):
                # Auditoría CIDOC-CRM (BIBLIOGRAFIA_FUNDAMENTOS.md §3 ítem 7): mismo fix
                # que Media→Organization más abajo. P87 está deprecada y nunca significó
                # "actividad ofrecida/impartida por una institución"; P11_had_participant
                # (E5_Event→E39_Actor) sí calza para la institución que participa sin
                # ser el agente principal (ese rol ya lo cubre Agent→Education arriba).
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': edu_id,
                    'target': org_id,
                    'predicate': 'crm:P11_had_participant',
                    'predicate_label': 'Participó en',
                    'description': f"Education at: {edu_row.get('institucion', '')}",
                    '_sheet_name': 'Formacion_Academica',
                }
                links.append(link)
                link_counter += 1

            # Education → Location (destination) - AUTO-GENERATED from nodo_destino
            if edu_id and loc_destino_id and loc_destino_id.startswith('LOC_'):
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': edu_id,
                    'target': loc_destino_id,
                    'predicate': 'crm:P7_took_place_at',
                    'predicate_label': 'Se cursó en',
                    'description': f"Education at location: {loc_destino_id}",
                    '_sheet_name': 'Formacion_Academica',
                }
                links.append(link)
                link_counter += 1

            # Education → Location (origin) if different from destination
            if edu_id and loc_origen_id and loc_origen_id != loc_destino_id and loc_origen_id.startswith('LOC_'):
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': edu_id,
                    'target': loc_origen_id,
                    'predicate': 'crm:P7_took_place_at',
                    'predicate_label': 'Se cursó en',
                    'description': f"Education at location: {loc_origen_id}",
                    '_sheet_name': 'Formacion_Academica',
                }
                links.append(link)
                link_counter += 1

        # Generate links from Trayectoria_Laboral (Agent → Position, Position → Organization, Position → Location)
        positions = raw_entities.get('Position', [])
        for pos_row in positions:
            agent_id = pos_row.get('id_agente', '').strip()
            pos_id = pos_row.get('id_cargo', '').strip()
            org_id = str(pos_row.get('id_organizacion', '')).strip()
            loc_destino_id = pos_row.get('nodo_destino', '').strip()
            loc_origen_id = pos_row.get('nodo_origen', '').strip()

            # Agent → Position
            if agent_id and pos_id:
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': agent_id,
                    'target': pos_id,
                    'predicate': 'crm:P14i_performed',
                    'predicate_label': 'Desempeñó',
                    'description': f"Position: {pos_row.get('cargo_o_rol', '')}",
                    '_sheet_name': 'Trayectoria_Laboral',
                }
                links.append(link)
                link_counter += 1

            # Position → Organization (if organization ID has valid format)
            if pos_id and org_id and org_id.startswith('ORG_'):
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': pos_id,
                    'target': org_id,
                    'predicate': 'crm:P14_carried_out_by',
                    'predicate_label': 'En organización',
                    'description': f"Position at: {pos_row.get('institucion', '')}",
                    '_sheet_name': 'Trayectoria_Laboral',
                }
                links.append(link)
                link_counter += 1

            # Position → Location (destination) - AUTO-GENERATED from nodo_destino
            if pos_id and loc_destino_id and loc_destino_id.startswith('LOC_'):
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': pos_id,
                    'target': loc_destino_id,
                    'predicate': 'crm:P7_took_place_at',
                    'predicate_label': 'Se desarrolló en',
                    'description': f"Position at location: {loc_destino_id}",
                    '_sheet_name': 'Trayectoria_Laboral',
                }
                links.append(link)
                link_counter += 1

            # Position → Location (origin) if different from destination
            if pos_id and loc_origen_id and loc_origen_id != loc_destino_id and loc_origen_id.startswith('LOC_'):
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': pos_id,
                    'target': loc_origen_id,
                    'predicate': 'crm:P7_took_place_at',
                    'predicate_label': 'Se desarrolló en',
                    'description': f"Position at location: {loc_origen_id}",
                    '_sheet_name': 'Trayectoria_Laboral',
                }
                links.append(link)
                link_counter += 1

        # Generate links from Exposiciones_Curadurias (Agent → Exhibition, Exhibition → Location)
        exhibitions = raw_entities.get('Exhibition', [])
        for exp_row in exhibitions:
            exp_id = exp_row.get('id_exposicion', '').strip()
            agent_id = exp_row.get('id_agente', '').strip()
            co_curators_field = exp_row.get('id_co_curadores', '')
            artists_field = exp_row.get('id_artistas_involucrados', '')
            loc_destino_id = exp_row.get('id_lugar_destino', '').strip()
            loc_origen_id = exp_row.get('id_lugar_origen', '').strip()

            # Agent (curator) → Exhibition
            if exp_id and agent_id:
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': agent_id,
                    'target': exp_id,
                    'predicate': 'crm:P14i_performed',
                    'predicate_label': 'Curó',
                    'description': f"Exhibition: {exp_row.get('titulo_exposicion', '')}",
                    '_sheet_name': 'Exposiciones_Curadurias',
                }
                links.append(link)
                link_counter += 1

            # Co-curators → Exhibition
            if exp_id and co_curators_field:
                # id_co_curadores mezcla id_agente real y nombre_libre (texto
                # libre, p. ej. "Varios autores") cuando actividades_agentes
                # no resolvió un agente -- solo el primero es un nodo real
                # del grafo; nombre_libre no es un PNAME válido en TTL.
                co_curator_ids = [
                    cid.strip() for cid in str(co_curators_field).split('|')
                    if cid.strip().startswith('PER_')
                ]
                for co_curator_id in co_curator_ids:
                    link = {
                        'id': f"IMPL_{link_counter:05d}",
                        'source': co_curator_id,
                        'target': exp_id,
                        'predicate': 'crm:P14i_performed',
                        'predicate_label': 'Co-curó',
                        'description': f"Exhibition: {exp_row.get('titulo_exposicion', '')}",
                        '_sheet_name': 'Exposiciones_Curadurias',
                    }
                    links.append(link)
                    link_counter += 1

            # Artists → Exhibition
            if exp_id and artists_field:
                # Parse pipe-delimited artist IDs (e.g., "PER_0031 | PER_0032").
                # id_artistas_involucrados mezcla id_agente real y nombre_libre
                # (texto libre, p. ej. "[Varios]") cuando actividades_agentes
                # no resolvió un agente -- solo lo primero es un nodo real del
                # grafo; nombre_libre no es un PNAME válido en TTL.
                artist_ids = [
                    aid.strip() for aid in str(artists_field).split('|')
                    if aid.strip().startswith('PER_')
                ]

                for artist_id in artist_ids:
                    link = {
                        'id': f"IMPL_{link_counter:05d}",
                        'source': artist_id,
                        'target': exp_id,
                        'predicate': 'crm:P14i_performed',
                        'predicate_label': 'Participó en',
                        'description': f"Exhibition: {exp_row.get('titulo_exposicion', '')}",
                        '_sheet_name': 'Exposiciones_Curadurias',
                    }
                    links.append(link)
                    link_counter += 1

            # Exhibition → Location (destination)
            if exp_id and loc_destino_id:
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': exp_id,
                    'target': loc_destino_id,
                    'predicate': 'crm:P7_took_place_at',
                    'predicate_label': 'Se realizó en',
                    'description': f"Exhibition at: {exp_row.get('nodo_destino', '')}",
                    '_sheet_name': 'Exposiciones_Curadurias',
                }
                links.append(link)
                link_counter += 1

            # Exhibition → Location (origin) if different from destination
            if exp_id and loc_origen_id and loc_origen_id != loc_destino_id:
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': exp_id,
                    'target': loc_origen_id,
                    'predicate': 'crm:P7_took_place_at',
                    'predicate_label': 'Se realizó en',
                    'description': f"Exhibition from: {exp_row.get('nodo_origen', '')}",
                    '_sheet_name': 'Exposiciones_Curadurias',
                }
                links.append(link)
                link_counter += 1

        # Generate links from Medios_y_Congresos (Agent → Media, Media → Organization, Media → Location)
        medias = raw_entities.get('Media', [])
        for media_row in medias:
            agent_id = media_row.get('id_agente', '').strip()
            media_id = media_row.get('id_comunicacion', '').strip()
            org_id = media_row.get('id_organizacion_medio', '').strip()
            loc_destino_id = media_row.get('nodo_destino', '').strip()
            loc_origen_id = media_row.get('nodo_origen', '').strip()

            # Agent → Media
            if agent_id and media_id:
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': agent_id,
                    'target': media_id,
                    'predicate': 'crm:P14i_performed',
                    'predicate_label': 'Participó en',
                    'description': f"Media/Congress: {media_row.get('tema_titulo', '')}",
                    '_sheet_name': 'Medios_y_Congresos',
                }
                links.append(link)
                link_counter += 1

            # Media → Organization (if media has associated organization)
            if media_id and org_id:
                # Auditoría CIDOC-CRM (BIBLIOGRAFIA_FUNDAMENTOS.md §3 ítem 7): P61 no
                # existe en CIDOC-CRM v7.1.3 (ni como propiedad activa ni deprecada); es
                # un código inventado. P11_had_participant (dominio E5_Event, rango
                # E39_Actor) sí calza: Media ⊑ E7_Activity ⊑ E5_Event, Organización ⊑
                # E74_Group ⊑ E39_Actor — mismo criterio que actividades.id_organizacion
                # + rol_organizacion en el modelo unificado (Fase 4).
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': media_id,
                    'target': org_id,
                    'predicate': 'crm:P11_had_participant',
                    'predicate_label': 'Participó en',
                    'description': f"Congress/Media hosted at organization",
                    '_sheet_name': 'Medios_y_Congresos',
                }
                links.append(link)
                link_counter += 1

            # Media → Location (destination) - AUTO-GENERATED from nodo_destino
            if media_id and loc_destino_id and loc_destino_id.startswith('LOC_'):
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': media_id,
                    'target': loc_destino_id,
                    'predicate': 'crm:P7_took_place_at',
                    'predicate_label': 'Se realizó en',
                    'description': f"Media/Congress at location: {loc_destino_id}",
                    '_sheet_name': 'Medios_y_Congresos',
                }
                links.append(link)
                link_counter += 1

            # Media → Location (origin) if different from destination
            if media_id and loc_origen_id and loc_origen_id != loc_destino_id and loc_origen_id.startswith('LOC_'):
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': media_id,
                    'target': loc_origen_id,
                    'predicate': 'crm:P7_took_place_at',
                    'predicate_label': 'Se realizó en',
                    'description': f"Media/Congress at location: {loc_origen_id}",
                    '_sheet_name': 'Medios_y_Congresos',
                }
                links.append(link)
                link_counter += 1

        # Generate links from Publicaciones (Agent → Publication)
        publications = raw_entities.get('Publication', [])
        for pub_row in publications:
            agent_id = pub_row.get('id_agente', '').strip()
            pub_id = pub_row.get('id_publicacion', '').strip()

            if agent_id and pub_id:
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': agent_id,
                    'target': pub_id,
                    'predicate': 'crm:P108_has_produced',
                    'predicate_label': 'Produjo/Publicó',
                    'description': f"Publication: {pub_row.get('titulo_publicacion', '')}",
                    '_sheet_name': 'Publicaciones',
                }
                links.append(link)
                link_counter += 1

        # Generate links from Proyectos_y_Fondos (Agent → Project)
        projects = raw_entities.get('Project', [])
        for prj_row in projects:
            agent_id = prj_row.get('id_agente', '').strip()
            prj_id = prj_row.get('id_proyecto', '').strip()

            if agent_id and prj_id:
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': agent_id,
                    'target': prj_id,
                    'predicate': 'crm:P14i_performed',
                    'predicate_label': 'Realizó/Lidera',
                    'description': f"Project: {prj_row.get('nombre_proyecto_o_premio', '')}",
                    '_sheet_name': 'Proyectos_y_Fondos',
                }
                links.append(link)
                link_counter += 1

        # Generate links from Portafolio_Digital_Web (Agent → DigitalHeritage)
        digital_heritages = raw_entities.get('DigitalHeritage', [])
        for dig_row in digital_heritages:
            agent_id = dig_row.get('id_agente', '').strip()
            dig_id = dig_row.get('id_digital', '').strip()

            if agent_id and dig_id:
                link = {
                    'id': f"IMPL_{link_counter:05d}",
                    'source': agent_id,
                    'target': dig_id,
                    'predicate': 'crm:P14i_performed',
                    'predicate_label': 'Produjo/Desarrolló',
                    'description': f"Digital Heritage: {dig_row.get('nombre_proyecto', '')}",
                    '_sheet_name': 'Portafolio_Digital_Web',
                }
                links.append(link)
                link_counter += 1

        return links
