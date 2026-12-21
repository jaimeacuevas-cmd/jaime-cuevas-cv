"""Output generation module - creates graph_data.json, cartografia.geojson, and TTL."""

import logging
import json
from typing import Dict, List, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class OutputGenerator:
    """Generates output artifacts in JSON, GeoJSON, and Turtle formats."""

    CIDOC_CRM_PREDICATES = {
        'Agent→Education': 'crm:P14i_performed',  # Person performed education activity
        'Agent→Position': 'crm:P14i_performed',  # Person performed work activity
        'Agent→Exhibition': 'crm:P14i_performed',  # Person curated exhibition
        'Agent→Publication': 'crm:P108_has_produced',  # Person produced publication
        'Agent→Project': 'crm:P14i_performed',  # Person performed project
        'Organization→Agent': 'crm:P14_carried_out_by',  # Org was carried out by person
        'Organization→Location': 'crm:P74_has_current_or_former_residence',  # Org has location
        'Exhibition→Location': 'crm:P7_took_place_at',  # Exhibition took place at location
    }

    RDF_PREFIXES = {
        'crm': 'http://www.cidoc-crm.org/cidoc-crm/',
        'crmgeo': 'http://www.cidoc-crm.org/extensions/crmgeo/',
        'crmdig': 'http://www.cidoc-crm.org/extensions/crmdig/',
        'prov': 'http://www.w3.org/ns/prov#',
        'schema': 'https://schema.org/',
        'dc': 'http://purl.org/dc/elements/1.1/',
        'bibo': 'http://purl.org/ontology/bibo/',
        'geo': 'http://www.w3.org/2003/01/geo/wgs84_pos#',
        'skos': 'http://www.w3.org/2004/02/skos/core#',
        'org': 'http://www.w3.org/ns/org#',
        'rdfs': 'http://www.w3.org/2000/01/rdf-schema#',
        'xsd': 'http://www.w3.org/2001/XMLSchema#',
        'jc': 'https://jaimecuevas.com/resource/',
    }

    # Identificador local de la única instancia de
    # crmgeo:SP4_Spatial_Coordinate_Reference_System que comparten todos los
    # puntos del grafo (todas las coordenadas del dataset son WGS84/EPSG:4326).
    SRS_WGS84_ID = 'SRS_EPSG_4326'

    # Identificador local del único prov:Agent que representa, hoy, la
    # totalidad de las verificaciones de autoridad externa con fecha (ver
    # _verificaciones_autoridades_to_turtle): en los datos actuales, el
    # 100% de las filas con fecha_consulta_edtf documentan una
    # verificación automatizada (observaciones cita "agente IA" en las 18
    # de 18). Si en el futuro se añade una verificación manual con fecha
    # propia, este agente fijo dejará de ser exacto para esa fila y habrá
    # que revisar esta decisión -- no hay hoy ningún dato que lo exija.
    AGENTE_VERIFICACION_ID = 'AgenteVerificacionAutomatizada'

    # Plantilla de IRI pública por fuente de autoridad externa
    # (personas/organizaciones/lugares_autoridades.fuente_autoridad), para
    # construir el sujeto de prov:wasGeneratedBy. 'geonames' no tiene hoy
    # ninguna fila con fecha_consulta_edtf (ver AUDITORIA_DATASET_2026-12-21.md
    # §15), pero se declara igual por si se verifica en el futuro.
    FUENTE_AUTORIDAD_URL_TEMPLATES = {
        'wikidata': 'https://www.wikidata.org/wiki/{}',
        'orcid': 'https://orcid.org/{}',
        'geonames': 'https://www.geonames.org/{}',
    }

    CIDOC_ENTITY_CLASSES = {
        'Agent': 'crm:E21_Person',
        'Organization': 'crm:E74_Group',
        'Location': 'crm:E53_Place',
        'Education': 'crm:E7_Activity',
        'Position': 'crm:E7_Activity',
        'Publication': 'crm:E31_Document',
        'Exhibition': 'crm:E7_Activity',
        'Project': 'crm:E7_Activity',
        'Media': 'crm:E7_Activity',
        'DigitalHeritage': 'crm:E73_Information_Object',
        'Concept': 'skos:Concept',
    }

    def __init__(self):
        """Initialize output generator."""
        pass

    def _con_clase_cidoc(self, node: Dict) -> Dict:
        """BIBLIOGRAFIA_FUNDAMENTOS.md §3 item 8: graph_data.json (a diferencia del
        TTL, que ya nombra crm:Exx desde antes de esta auditoria) solo exponia el
        tipo de nodo propio del proyecto (node['type'] = 'Agent', 'Organization',
        etc.), una ontologia implicita que el frontend usa para su logica visual y
        que no se toca aqui. Se añade 'cidoc_class' con la misma clase CIDOC-CRM/SKOS
        que CIDOC_ENTITY_CLASSES ya usa para el TTL -- una sola fuente de verdad, sin
        duplicar el mapeo -- para que el JSON consumido por otros clientes tambien
        nombre la clase oficial, en vez de solo la etiqueta interna."""
        clean = {k: v for k, v in node.items() if not k.startswith('_')}
        clean['cidoc_class'] = self.CIDOC_ENTITY_CLASSES.get(clean.get('type'), 'rdf:Resource')
        return clean

    def generate_graph_json(self, nodes: List[Dict], links: Optional[List[Dict]], validation_report: Dict) -> Dict:
        """
        Generate graph_data.json for D3.js visualization.
        Filters to only include nodes connected to Jaime + direct connections + locations relevant to Jaime.
        """
        logger.info("Generating graph_data.json...")

        if not links:
            logger.warning("  No links provided, returning all nodes")
            clean_nodes = [self._con_clase_cidoc(n) for n in nodes]
            return {
                'metadata': {
                    'version': '2.0',
                    'source': 'data/csv/*.csv (via db/jaime_cuevas.db)',
                    'node_count': len(clean_nodes),
                    'link_count': 0,
                    'sheet_count': 21,
                },
                'nodes': clean_nodes,
                'links': [],
            }

        # Build reachability graph from Jaime (BFS)
        # Include: Jaime + direct connections + locations connected to Jaime's orgs
        reachable_ids = {'PER_0001'}  # Start with Jaime
        visited = set()
        queue = ['PER_0001']

        # 2-hop BFS: Jaime → Orgs/Activities → Details
        while queue:
            current = queue.pop(0)
            if current in visited:
                continue
            visited.add(current)

            for link in links:
                if link.get('source') == current and link.get('target') not in visited:
                    target = link.get('target')
                    reachable_ids.add(target)
                    queue.append(target)
                elif link.get('target') == current and link.get('source') not in visited:
                    source = link.get('source')
                    reachable_ids.add(source)
                    queue.append(source)

        # Additionally, include locations connected to Jaime's organizations
        jaime_orgs = {n for n in reachable_ids if isinstance(n, str) and n.startswith('ORG_')}
        for link in links:
            if (link.get('source', '').startswith('LOC_') and
                link.get('target') in jaime_orgs):
                reachable_ids.add(link['source'])
            elif (link.get('target', '').startswith('LOC_') and
                  link.get('source') in jaime_orgs):
                reachable_ids.add(link['target'])

        # Filter nodes to only reachable ones
        filtered_nodes = []
        excluded_count = 0
        for node in nodes:
            if node.get('id') not in reachable_ids:
                excluded_count += 1
                continue
            filtered_nodes.append(self._con_clase_cidoc(node))

        # Filter links to only those between reachable nodes
        filtered_links = []
        for link in links:
            if (link.get('source') in reachable_ids and
                link.get('target') in reachable_ids):
                filtered_links.append(link)

        logger.info(f"  Excluded {excluded_count} unreachable nodes")

        output = {
            'metadata': {
                'version': '2.0',
                'source': 'data/csv/*.csv (via db/jaime_cuevas.db)',
                'node_count': len(filtered_nodes),
                'link_count': len(filtered_links),
                'sheet_count': 21,
                'validation_status': validation_report.get('status', 'UNKNOWN'),
                'validation_warnings': validation_report.get('warning_count', 0),
                'filtered_nodes': excluded_count,
            },
            'nodes': filtered_nodes,
            'links': filtered_links,
        }

        logger.info(f"  ✓ Generated graph with {len(filtered_nodes)} nodes and {len(filtered_links)} links")
        return output

    def generate_geojson(self, nodes: List[Dict], links: Optional[List[Dict]] = None) -> Dict:
        """
        Generate cartografia.geojson for Leaflet map visualization.
        Only includes Location nodes with coordinates that are connected to Jaime's activities.

        Filtering strategy: A location appears in cartography if:
        1. It has valid coordinates
        2. It is reachable from PER_0001 (directly in the filtered graph)
        """
        logger.info("Generating cartografia.geojson...")

        # Determine which nodes are reachable from Jaime via BFS
        reachable = set()
        if links:
            # BFS from PER_0001
            queue = ['PER_0001']
            visited = set(['PER_0001'])

            while queue:
                current = queue.pop(0)
                reachable.add(current)

                # Find neighbors
                for link in links:
                    if link.get('source') == current:
                        neighbor = link.get('target')
                        if neighbor and neighbor not in visited:
                            visited.add(neighbor)
                            queue.append(neighbor)
                    elif link.get('target') == current:
                        neighbor = link.get('source')
                        if neighbor and neighbor not in visited:
                            visited.add(neighbor)
                            queue.append(neighbor)

            logger.info(f"  Found {len(reachable)} reachable nodes from Jaime")

        # Generate features, filtering by reachability
        features = []
        excluded_count = 0
        for node in nodes:
            node_type = node.get('type')
            coords = node.get('coordinates')

            # Include Location nodes OR Project nodes with coordinates
            if node_type == 'Location' or (node_type == 'Project' and coords):
                if not coords or len(coords) != 2:
                    continue

                # Skip if not reachable from Jaime
                node_id = node.get('id')
                if reachable and node_id not in reachable:
                    excluded_count += 1
                    continue

                # Build properties based on node type
                if node_type == 'Location':
                    properties = {
                        'id': node.get('id'),
                        'name': node.get('label'),
                        'type': 'Location',
                        'city': node.get('city'),
                        'country': node.get('country'),
                        'wikidata': node.get('wikidata'),
                        'description': node.get('description'),
                        'why_relevant': node.get('why_relevant'),
                        'micro_summary': node.get('micro_summary'),
                        'is_core': node.get('is_core', False),
                        'parent_org_id': node.get('parent_org_id'),
                        'is_user_primary': node.get('is_user_primary', False),
                        'precision_type': node.get('precision_type', 'exact'),
                    }
                elif node_type == 'Project':
                    # Project node: enrich with project-specific details
                    period = node.get('period') or {}
                    properties = {
                        'id': node.get('id'),
                        'name': node.get('label'),
                        'type': 'Project',
                        'funder': node.get('funder'),
                        'role': node.get('role'),
                        'description': node.get('description'),
                        'nodo_origen': node.get('nodo_origen'),
                        'escala_territorial': node.get('escala_territorial'),
                        'concepto_espacial': node.get('concepto_espacial'),
                        'period_start': period.get('start'),
                        'period_end': period.get('end'),
                    }

                feature = {
                    'type': 'Feature',
                    'geometry': {
                        'type': 'Point',
                        'coordinates': coords,
                    },
                    'properties': properties,
                }

                features.append(feature)

        if excluded_count > 0:
            logger.info(f"  Excluded {excluded_count} locations not connected to Jaime's organizations")

        output = {
            'type': 'FeatureCollection',
            'metadata': {
                'projection': 'WGS84',
                'feature_count': len(features),
                'filtered_count': excluded_count,
            },
            'features': features,
        }

        logger.info(f"  ✓ Generated GeoJSON with {len(features)} location features")
        return output

    def generate_turtle(self, nodes: List[Dict], links: Optional[List[Dict]],
                         verificaciones_autoridades: Optional[List[Dict]] = None) -> str:
        """
        Generate jaime_knowledge_graph.ttl in Turtle/RDF format.
        Uses CIDOC-CRM, Schema.org, and SKOS vocabularies.
        """
        logger.info("Generating jaime_knowledge_graph.ttl...")

        ttl_lines = []

        # Prefixes
        ttl_lines.append('# Generated RDF/Turtle Knowledge Graph')
        ttl_lines.append('# Source: data/csv/*.csv (via db/jaime_cuevas.db)')
        ttl_lines.append('')
        ttl_lines.append('@prefix crm:    <http://www.cidoc-crm.org/cidoc-crm/> .')
        ttl_lines.append('@prefix crmgeo: <http://www.cidoc-crm.org/extensions/crmgeo/> .')
        ttl_lines.append('@prefix crmdig: <http://www.cidoc-crm.org/extensions/crmdig/> .')
        ttl_lines.append('@prefix schema: <https://schema.org/> .')
        ttl_lines.append('@prefix dc:     <http://purl.org/dc/elements/1.1/> .')
        ttl_lines.append('@prefix bibo:   <http://purl.org/ontology/bibo/> .')
        ttl_lines.append('@prefix geo:    <http://www.w3.org/2003/01/geo/wgs84_pos#> .')
        ttl_lines.append('@prefix skos:   <http://www.w3.org/2004/02/skos/core#> .')
        ttl_lines.append('@prefix org:    <http://www.w3.org/ns/org#> .')
        ttl_lines.append('@prefix dcat:   <http://www.w3.org/ns/dcat#> .')
        ttl_lines.append('@prefix prov:   <http://www.w3.org/ns/prov#> .')
        ttl_lines.append('@prefix rdfs:   <http://www.w3.org/2000/01/rdf-schema#> .')
        ttl_lines.append('@prefix xsd:    <http://www.w3.org/2001/XMLSchema#> .')
        ttl_lines.append('@prefix jc:     <https://jaimecuevas.com/resource/> .')
        ttl_lines.append('@prefix owl:    <http://www.w3.org/2002/07/owl#> .')
        ttl_lines.append('')

        # Declaración formal de TBox externa (BIBLIOGRAFIA_FUNDAMENTOS.md §3,
        # revisión ABox/TBox del 21/12/2026): este grafo es ABox puro -- no
        # declara ninguna crm:Exx/Pxx ni skos:Concept como clase/propiedad
        # propia (0 owl:Class/owl:ObjectProperty/owl:DatatypeProperty en todo
        # el dataset), solo instancias tipadas con clases y propiedades de
        # ontologías externas. Siguiendo la convención de separar TBox/ABox
        # que enseña la asignatura "Trabajo con Datos: Bases de Datos y Web
        # Semántico" (Miquel Centelles, UB, Màster en Humanitats Digitals),
        # se declara aquí, en RDF (no solo en Markdown como hasta ahora:
        # MODELO_ENTIDAD_RELACION.md §3), qué TBox externa asume cada
        # instancia del grafo, mediante owl:imports -- uno por cada prefijo
        # que el dataset usa realmente como clase/propiedad (se excluye xsd,
        # que es solo tipos de datos, y jc, el propio namespace de instancias).
        ttl_lines.append('jc: a owl:Ontology ;')
        ttl_lines.append('    rdfs:label "Grafo de conocimiento de Jaime Cuevas (ABox)"@es ;')
        ttl_lines.append('    rdfs:comment "Conjunto de instancias (ABox); no declara TBox propia. Reutiliza íntegramente las clases y propiedades de las ontologías importadas."@es ;')
        ttl_lines.append('    owl:imports')
        ttl_lines.append('        <http://www.cidoc-crm.org/cidoc-crm/> ,')
        ttl_lines.append('        <http://www.cidoc-crm.org/extensions/crmgeo/> ,')
        ttl_lines.append('        <http://www.cidoc-crm.org/extensions/crmdig/> ,')
        ttl_lines.append('        <http://www.w3.org/ns/prov#> ,')
        ttl_lines.append('        <http://www.w3.org/2004/02/skos/core#> ,')
        ttl_lines.append('        <https://schema.org/> ,')
        ttl_lines.append('        <http://purl.org/dc/elements/1.1/> ,')
        ttl_lines.append('        <http://purl.org/ontology/bibo/> ,')
        ttl_lines.append('        <http://www.w3.org/ns/org#> ,')
        ttl_lines.append('        <http://www.w3.org/ns/dcat#> ,')
        ttl_lines.append('        <http://www.w3.org/2003/01/geo/wgs84_pos#> .')
        ttl_lines.append('')

        # UNE-ISO 25964-1: esquemas de clasificación (facetas) del tesauro,
        # declarados una sola vez antes de los conceptos que los referencian.
        ttl_lines.extend(self._faceta_schemes_to_turtle(nodes))

        # CRMgeo (BIBLIOGRAFIA_FUNDAMENTOS.md §3 ítem 3): única instancia de
        # SP4_Spatial_Coordinate_Reference_System compartida por todos los
        # puntos, declarada una sola vez antes de las entidades que la
        # referencian (crmgeo:Q9_place_is_expressed_in_terms_of).
        ttl_lines.extend(self._spatial_reference_system_to_turtle(nodes))

        # Entities
        for node in nodes:
            ttl_lines.extend(self._node_to_turtle(node))
            ttl_lines.append('')

        # Links
        if links:
            for link in links:
                ttl_lines.extend(self._link_to_turtle(link))
                ttl_lines.append('')

        # PROV-O (BIBLIOGRAFIA_FUNDAMENTOS.md §3 ítem 6): procedencia real de
        # las verificaciones de identificadores de autoridad externa, antes
        # solo documentada en texto libre (observaciones) en los CSV, nunca
        # como triples en el grafo publicado.
        if verificaciones_autoridades:
            ttl_lines.extend(self._verificaciones_autoridades_to_turtle(verificaciones_autoridades))

        ttl_content = '\n'.join(ttl_lines)
        logger.info(f"  ✓ Generated Turtle with {len(nodes)} entities")

        return ttl_content

    def _node_to_turtle(self, node: Dict) -> List[str]:
        """Convert single node to Turtle triples."""
        lines = []
        node_id = node.get('id', 'UNKNOWN')
        entity_type = node.get('type', 'Unknown')
        jc_uri = f"jc:{node_id}"

        # Type declaration
        cidoc_class = self.CIDOC_ENTITY_CLASSES.get(entity_type, 'rdf:Resource')
        types = [cidoc_class]
        if entity_type == 'Location' and node.get('coordinates'):
            # CRMgeo (ficha sellada CRMgeo v2.0.1, cita CB_132e0b7e_a4458691):
            # "Making wgs84:Point...a subclass of SP6 Declarative Place allows
            # the use of the wgs84 properties 'lat' and 'long'" -- el lugar,
            # cuando tiene coordenadas, es también un lugar declarativo
            # realizado como un punto WGS84.
            types.append('crmgeo:SP6_Declarative_Place')
            types.append('geo:Point')
        if entity_type == 'DigitalHeritage':
            # CRMdig v5.0 (ficha primaria verificada en vivo, cidoc-crm.org/
            # crmdig, Oct. 2025), D1 Digital Object, subclass of E73
            # Information Object: "identifiable immaterial items...does not
            # depend on a specific physical carrier" -- encaja con un
            # proyecto web/repositorio/endpoint SPARQL nacido digital.
            types.append('crmdig:D1_Digital_Object')
        lines.append(f"{jc_uri} a {', '.join(types)} ;")

        # Label
        label = node.get('label', '')
        if label:
            lines.append(f'    rdfs:label "{self._escape_turtle_string(label)}" ;')

        # Type-specific properties
        if entity_type == 'Agent':
            lines.extend(self._agent_to_turtle_properties(node))
        elif entity_type == 'Organization':
            lines.extend(self._org_to_turtle_properties(node))
        elif entity_type == 'Location':
            lines.extend(self._location_to_turtle_properties(node))
        elif entity_type == 'Publication':
            lines.extend(self._publication_to_turtle_properties(node))
        elif entity_type == 'Concept':
            lines.extend(self._concept_to_turtle_properties(node))
        elif entity_type == 'DigitalHeritage':
            lines.extend(self._digitalheritage_to_turtle_properties(node))

        # Common properties
        description = node.get('description')
        if description:
            lines.append(f'    dc:description "{self._escape_turtle_string(description)}" ;')

        # Remove trailing semicolon from last line
        if lines[-1].endswith(' ;'):
            lines[-1] = lines[-1][:-2] + ' .'
        else:
            lines[-1] += ' .'

        return lines

    def _agent_to_turtle_properties(self, node: Dict) -> List[str]:
        """Generate Turtle properties for Agent node."""
        lines = []

        if node.get('orcid'):
            orcid = node.get('orcid')
            lines.append(f'    skos:exactMatch <https://orcid.org/{orcid}> ;')

        if node.get('urls', {}).get('scholar'):
            lines.append(f'    schema:url <{node["urls"]["scholar"]}> ;')

        if node.get('nationality'):
            # schema:nationality es repetible: un triple por nacionalidad, no un
            # único literal compuesto (defecto detectado en la revisión del
            # 21/12/2026 -- ver MODELO_ENTIDAD_RELACION.md §9 y personas_nacionalidades
            # en db/schema.sql. node['nationality'] llega como 'A | B' reconstruido
            # por SQLiteReader desde personas_nacionalidades, igual que otros campos
            # multivaluados; se separa aquí, en el único punto que genera RDF).
            for nacionalidad in node['nationality'].split(' | '):
                lines.append(f'    schema:nationality "{self._escape_turtle_string(nacionalidad)}" ;')

        return lines

    def _org_to_turtle_properties(self, node: Dict) -> List[str]:
        """Generate Turtle properties for Organization node."""
        lines = []

        if node.get('url'):
            lines.append(f'    schema:url <{node["url"]}> ;')

        if node.get('wikidata'):
            wikidata_url = f"https://www.wikidata.org/wiki/{node['wikidata']}"
            lines.append(f'    skos:exactMatch <{wikidata_url}> ;')

        return lines

    def _location_to_turtle_properties(self, node: Dict) -> List[str]:
        """Generate Turtle properties for Location node."""
        lines = []

        coords = node.get('coordinates')
        if coords and len(coords) == 2:
            lines.append(f'    geo:long {coords[0]} ;')
            lines.append(f'    geo:lat {coords[1]} ;')
            # CRMgeo (ficha sellada CRMgeo v2.0.1, crmgeo:Q9_place_is_
            # expressed_in_terms_of, SP6 -> SP4): el punto se expresa en
            # términos del único sistema de referencia WGS84 declarado una
            # vez (ver _spatial_reference_system_to_turtle).
            lines.append(f'    crmgeo:Q9_place_is_expressed_in_terms_of jc:{self.SRS_WGS84_ID} ;')

        if node.get('city'):
            lines.append(f'    schema:areaServed "{node["city"]}" ;')

        if node.get('wikidata'):
            wikidata_url = f"https://www.wikidata.org/wiki/{node['wikidata']}"
            lines.append(f'    skos:exactMatch <{wikidata_url}> ;')

        return lines

    def _publication_to_turtle_properties(self, node: Dict) -> List[str]:
        """Generate Turtle properties for Publication node."""
        lines = []

        if node.get('year'):
            lines.append(f'    dc:issued "{node["year"]}"^^xsd:gYear ;')

        if node.get('url'):
            lines.append(f'    schema:url <{node["url"]}> ;')

        return lines

    def _concept_to_turtle_properties(self, node: Dict) -> List[str]:
        """Generate Turtle properties for Concept node."""
        lines = []

        definition = node.get('skos_definition')
        if definition:
            lines.append(f'    skos:definition "{self._escape_turtle_string(definition)}" ;')

        alt_terms = node.get('alt_terms')
        if alt_terms:
            for term in alt_terms.split('|'):
                term = term.strip()
                if term:
                    lines.append(f'    skos:altLabel "{self._escape_turtle_string(term)}" ;')

        # UNE-ISO 25964-1: faceta/esquema de clasificación del concepto,
        # modelada como skos:ConceptScheme (declarada aparte, ver
        # _faceta_schemes_to_turtle).
        scheme_id = node.get('scheme_id')
        if scheme_id:
            lines.append(f'    skos:inScheme jc:{scheme_id} ;')

        return lines

    def _digitalheritage_to_turtle_properties(self, node: Dict) -> List[str]:
        """Generate Turtle properties for DigitalHeritage (CRMdig D1 Digital
        Object) node. Antes de esto, DigitalHeritage no tenía ninguna rama
        de propiedades propia -- ni siquiera 'url' (que además leía la
        columna equivocada, ver transformation.py) llegaba al TTL."""
        lines = []

        if node.get('url'):
            lines.append(f'    schema:url <{node["url"]}> ;')

        if node.get('repo_url'):
            # rdfs:seeAlso: sin dominio/rango formal -- se prefiere a
            # dcat:accessURL (rdfs:domain dcat:Distribution, verificado
            # contra https://www.w3.org/ns/dcat) porque el nodo no está
            # modelado como una dcat:Distribution propia, y forzar esa
            # clase para un solo triple sería sobre-modelar sin necesidad
            # (mismo criterio de costo/alcance que el resto de CRMdig aquí).
            lines.append(f'    rdfs:seeAlso <{node["repo_url"]}> ;')

        if node.get('accessibility_text'):
            # schema:accessibilitySummary (verificado contra schema.org):
            # "A human-readable summary of specific accessibility features".
            lines.append(f'    schema:accessibilitySummary "{self._escape_turtle_string(node["accessibility_text"])}" ;')

        return lines

    def _faceta_schemes_to_turtle(self, nodes: List[Dict]) -> List[str]:
        """Declara cada faceta de tesauro_facetas referenciada por algún
        Concept como un skos:ConceptScheme propio, para que skos:inScheme
        (arriba) apunte a un recurso real, no solo a un URI sin declarar."""
        vistos: Dict[str, str] = {}
        for node in nodes:
            if node.get('type') != 'Concept':
                continue
            scheme_id = node.get('scheme_id')
            scheme_label = node.get('scheme')
            if scheme_id and scheme_id not in vistos:
                vistos[scheme_id] = scheme_label or scheme_id

        lines = []
        for scheme_id, label in sorted(vistos.items()):
            lines.append(f"jc:{scheme_id} a skos:ConceptScheme ;")
            lines.append(f'    skos:prefLabel "{self._escape_turtle_string(label)}" .')
            lines.append('')
        return lines

    def _spatial_reference_system_to_turtle(self, nodes: List[Dict]) -> List[str]:
        """CRMgeo: declara la única instancia de
        crmgeo:SP4_Spatial_Coordinate_Reference_System (WGS84/EPSG:4326) que
        comparten todos los `Location` con coordenadas, solo si al menos uno
        las tiene -- ver ficha sellada CRMgeo v2.0.1, cita CB_132e0b7e_9fd8caf0
        ("If there is a standardised identifier system available, such as
        EPSG codes, it should be used.").

        Alcance deliberado: no se modela la distinción CRMgeo entre lugar
        fenoménico (SP2) y lugar declarativo (SP6) -- el dataset solo trae un
        único par lat/long por lugar, sin un segundo registro independiente
        del lugar "real" que ese punto aproxime, así que separar ambos
        inventaría una estructura que ningún dato respalda. Tampoco se
        declara un E94_Space_Primitive propio por punto (crmgeo:Q10_place_is_
        defined_by / crm:P168_place_is_defined_by): el propio punto WGS84 ya
        cumple ese rol, por la cita CB_132e0b7e_a4458691 citada en
        _node_to_turtle."""
        tiene_coordenadas = any(
            n.get('type') == 'Location' and n.get('coordinates') for n in nodes
        )
        if not tiene_coordenadas:
            return []

        return [
            f"jc:{self.SRS_WGS84_ID} a crmgeo:SP4_Spatial_Coordinate_Reference_System ;",
            '    rdfs:label "WGS 84 (EPSG:4326)" ;',
            '    dc:identifier "EPSG:4326" .',
            '',
        ]

    def _verificaciones_autoridades_to_turtle(self, verificaciones: List[Dict]) -> List[str]:
        """PROV-O (BIBLIOGRAFIA_FUNDAMENTOS.md §3 ítem 6, verificado contra
        la ficha sellada `bibliografia_central/fichas_base/
        6b96671ab84f_W3C_PROV_O_2013.md` y, para las propiedades/clases sin
        cita literal en esa ficha -- endedAtTime, used, wasAssociatedWith,
        wasGeneratedBy, SoftwareAgent --, contra el vocabulario oficial en
        vivo https://www.w3.org/ns/prov-o#, confirmando dominio/rango exacto
        de cada una antes de usarla.

        Por cada fila con fecha_consulta_edtf: una prov:Activity (la
        verificación en sí, con o sin resultado positivo -- un 'descartado'
        también es una actividad real que ocurrió). Solo cuando el estado es
        'verificado' (el identificador externo sigue vigente y se exporta
        como skos:exactMatch en otra parte del TTL) se declara además ese
        identificador como prov:Entity, con prov:wasGeneratedBy apuntando a
        la actividad -- para un 'descartado' el identificador ya no se
        exporta en ningún otro triple del grafo, así que no hay recurso al
        que generar."""
        lines = [
            f"jc:{self.AGENTE_VERIFICACION_ID} a prov:Agent, prov:SoftwareAgent ;",
            '    rdfs:label "Agente de verificación automatizada de identificadores de autoridad externa" .',
            '',
        ]

        for v in verificaciones:
            id_entidad = v['id_entidad']
            fuente = v['fuente_autoridad']
            fecha = v['fecha_consulta_edtf']
            activity_id = f"VER_{id_entidad}_{fuente}"

            lines.append(f"jc:{activity_id} a prov:Activity ;")
            lines.append(
                f'    rdfs:label "Verificación de identificador de autoridad externa '
                f'({fuente}) para {id_entidad}" ;'
            )
            # prov:endedAtTime exige xsd:dateTime (verificado); la fecha
            # fuente solo tiene granularidad de día, de ahí el relleno
            # T00:00:00 -- no representa una hora real.
            lines.append(f'    prov:endedAtTime "{fecha}T00:00:00"^^xsd:dateTime ;')
            lines.append(f'    prov:used jc:{id_entidad} ;')
            lines.append(f'    prov:wasAssociatedWith jc:{self.AGENTE_VERIFICACION_ID} .')
            lines.append('')

            if v['estado_verificacion'] == 'verificado':
                plantilla = self.FUENTE_AUTORIDAD_URL_TEMPLATES.get(fuente)
                identificador = v.get('identificador_externo')
                if plantilla and identificador:
                    iri = plantilla.format(identificador)
                    lines.append(f"<{iri}> a prov:Entity ;")
                    lines.append(f'    prov:wasGeneratedBy jc:{activity_id} .')
                    lines.append('')

        return lines

    def _link_to_turtle(self, link: Dict) -> List[str]:
        """Convert single link to Turtle triple."""
        source = link.get('source', 'UNKNOWN')
        target = link.get('target', 'UNKNOWN')
        predicate = link.get('predicate', 'rdfs:seeAlso')

        lines = [
            f"jc:{source} {predicate} jc:{target} .",
        ]

        return lines

    def _escape_turtle_string(self, text: str) -> str:
        """Escape special characters in Turtle string literals."""
        if not isinstance(text, str):
            text = str(text)

        # Escape backslash first
        text = text.replace('\\', '\\\\')
        # Escape double quotes
        text = text.replace('"', '\\"')
        # Escape newlines
        text = text.replace('\n', '\\n')
        text = text.replace('\r', '\\r')
        # Escape tabs
        text = text.replace('\t', '\\t')

        return text
