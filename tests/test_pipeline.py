"""Pruebas del pipeline ETL completo (CSV -> SQLite -> grafo).

Restablecen, de forma automatizada, los criterios de éxito de
AUDITORIA_DATASET_2026-12-21.md: que ninguna relación explícita se pierda
en silencio durante la transformación y que los outputs públicos
(graph_data.json / cartografia.geojson / jaime_knowledge_graph.ttl) se
generen correctamente.
"""

import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from etl.ingestion import SQLiteReader  # noqa: E402
from etl.transformation import DataTransformer  # noqa: E402
from etl.validation import DataValidator  # noqa: E402
from etl.output_generator import OutputGenerator  # noqa: E402


@pytest.fixture(scope="module")
def grafo_completo(base_de_datos_migrada):
    reader = SQLiteReader(base_de_datos_migrada)
    raw_entities = reader.read_all_sheets()
    relations_raw = reader.read_relations()
    transformer = DataTransformer()
    nodes, links = transformer.transform(raw_entities, relations_raw)
    return {
        "db_path": base_de_datos_migrada,
        "relations_raw": relations_raw,
        "nodes": nodes,
        "links": links,
    }


def test_transformacion_no_descarta_relaciones_explicitas(grafo_completo):
    explicitos = [l for l in grafo_completo["links"] if l["_sheet_name"] == "Relaciones_Grafo_LOD"]
    total = len(grafo_completo["relations_raw"])
    assert len(explicitos) == total, (
        f"Se transformaron {len(explicitos)} de {total} relaciones explícitas "
        "(antes de la migración a SQLite se perdía el 29%, ver AUDITORIA_DATASET_2026-12-21.md §1)"
    )


def test_todos_los_predicados_estan_en_el_vocabulario_permitido(grafo_completo):
    conn = sqlite3.connect(str(grafo_completo["db_path"]))
    validos = {r[0] for r in conn.execute("SELECT predicado FROM predicados_permitidos")}
    conn.close()

    fuera_de_vocabulario = {l["predicate"] for l in grafo_completo["links"]} - validos
    assert fuera_de_vocabulario == set(), f"Predicados fuera de vocabulario: {fuera_de_vocabulario}"


def test_pipeline_genera_outputs_no_vacios(grafo_completo):
    validator = DataValidator()
    report = validator.validate(grafo_completo["nodes"], grafo_completo["links"])

    generator = OutputGenerator()
    graph_data = generator.generate_graph_json(grafo_completo["nodes"], grafo_completo["links"], report)
    geo_data = generator.generate_geojson(grafo_completo["nodes"], grafo_completo["links"])
    turtle_data = generator.generate_turtle(grafo_completo["nodes"], grafo_completo["links"])

    assert graph_data["nodes"], "graph_data.json no tiene nodos"
    assert graph_data["links"], "graph_data.json no tiene links"
    assert geo_data["features"], "cartografia.geojson no tiene features"
    assert "@prefix" in turtle_data, "el TTL generado no tiene prefijos válidos"


def test_relaciones_derivadas_no_duplican_las_almacenadas(grafo_completo):
    """Fase 4 (MODELO_ENTIDAD_RELACION.md §4): P14i_performed/P7_took_place_at
    se generan desde actividades/actividades_lugares, no se copian a mano en
    relaciones_grafo_lod.csv. Verifica 0 duplicados de id_relacion entre lo
    derivado y lo almacenado, y que el conteo de cada tipo derivado coincida
    exactamente con su fuente estructural."""
    conn = sqlite3.connect(str(grafo_completo["db_path"]))
    n_actividades = conn.execute("SELECT COUNT(*) FROM actividades").fetchone()[0]
    n_sedes = conn.execute(
        "SELECT COUNT(*) FROM actividades WHERE rol_organizacion = 'sede' AND id_organizacion IS NOT NULL"
    ).fetchone()[0]
    n_lugares = conn.execute("SELECT COUNT(*) FROM actividades_lugares").fetchone()[0]
    conn.close()

    ids_derivados = [r["id_relacion"] for r in grafo_completo["relations_raw"]
                      if r["id_relacion"].startswith("DERIVADA_")]
    assert len(ids_derivados) == len(set(ids_derivados)), "hay ids derivados duplicados"

    agente = [i for i in ids_derivados if i.startswith("DERIVADA_AGENTE_")]
    sede = [i for i in ids_derivados if i.startswith("DERIVADA_SEDE_")]
    lugar = [i for i in ids_derivados if i.startswith("DERIVADA_LUGAR_")]
    assert len(agente) == n_actividades, "una relación DERIVADA_AGENTE por cada actividad"
    assert len(sede) == n_sedes, "una relación DERIVADA_SEDE por cada actividad con rol_organizacion='sede'"
    assert len(lugar) == n_lugares, "una relación DERIVADA_LUGAR por cada fila de actividades_lugares"

    ids_almacenados = {r["id_relacion"] for r in grafo_completo["relations_raw"]
                        if not r["id_relacion"].startswith("DERIVADA_")}
    assert ids_almacenados.isdisjoint(ids_derivados), "ids derivados colisionan con ids almacenados"


def test_per_0001_jaime_esta_en_el_grafo_y_conectado(grafo_completo):
    nodes, links = grafo_completo["nodes"], grafo_completo["links"]
    assert any(n["id"] == "PER_0001" for n in nodes), "PER_0001 (Jaime) no está en el grafo completo"

    conexiones = [l for l in links if l["source"] == "PER_0001" or l["target"] == "PER_0001"]
    assert conexiones, "PER_0001 (Jaime) no tiene ninguna conexión en el grafo completo"


def test_autoridades_externas_e_identificadores_llegan_al_grafo(grafo_completo):
    """Regresión: al mover orcid/wikidata_id/geonames_id/linkedin_url/etc. a
    personas_autoridades/organizaciones_autoridades/lugares_autoridades/
    personas_identificadores (DIAGNOSTICO_COMPARATIVO_COLECCION_MATURANA.md
    §5), SQLiteReader.read_all_sheets() debía reconstruirlos en el join de
    salida; sin eso, el grafo final perdía estos datos en silencio."""
    nodes = {n["id"]: n for n in grafo_completo["nodes"]}

    jaime = nodes["PER_0001"]
    assert jaime["orcid"] == "0000-0002-2563-6676"
    assert jaime["urls"]["linkedin"] is not None
    assert jaime["urls"]["academia"] is not None

    mnba_org = nodes["ORG_0002"]
    assert mnba_org["wikidata"] == "Q775376", (
        "ORG_0002 debe exponer el QID verificado (Q775376), no el descartado (Q1138865)"
    )

    mnba_loc = nodes["LOC_0001"]
    assert mnba_loc["wikidata"] == "Q775376"


def test_periodo_actividad_edtf_se_parsea_correctamente(grafo_completo):
    """Regresión: personas.periodo_actividad pasó de 'YYYY-YYYY'/'YYYY-presente'
    (no EDTF) a 'YYYY/YYYY'/'YYYY/..' (EDTF Level 0/1). normalize_period()
    debe seguir devolviendo start/end, no None, para estos valores."""
    nodes = {n["id"]: n for n in grafo_completo["nodes"]}

    jaime = nodes["PER_0001"]
    assert jaime["period"] == {"start": 1989, "end": None, "display": "1989/.."}

    monvoisin = nodes["PER_0015"]
    assert monvoisin["period"] == {"start": 1794, "end": 1870, "display": "1794/1870"}


def test_actividades_periodo_dividido_no_queda_como_rango_crudo(grafo_completo):
    """Regresión: PUB_0017/PRJ_0008*/PRJ_0015 tenían el rango 'YYYY-YYYY'
    entero en periodo_inicio con periodo_fin vacío. Tras dividirlo, el año
    de la Publicación debe venir ya limpio desde la fuente."""
    nodes = {n["id"]: n for n in grafo_completo["nodes"]}
    pub_0017 = nodes["PUB_0017"]
    assert pub_0017["year"] == 2014


def test_education_exhibition_project_media_exponen_period_real(grafo_completo):
    """Defecto preexistente detectado al revisar hallazgos pendientes de la
    auditoría (21/12/2026): _transform_education/_exhibition/_project leían
    normalize_period(row.get('periodo')), pero esas filas nunca traen esa
    clave -- traen periodo_inicio/periodo_fin por separado (ver
    _transform_position, que ya usaba las columnas correctas). 'period'
    quedaba siempre None y la UI (index.html, campo 'Temporalidad') nunca
    mostraba nada para estos 4 tipos, pese a tener el dato real. Media
    (Medios_y_Congresos) ni siquiera lo intentaba. Corregido con
    normalize_period_range(), que arma el dict a partir de las dos
    columnas en vez de parsear una sola cadena combinada."""
    nodes = {n["id"]: n for n in grafo_completo["nodes"]}

    for node_id in ["EDU_0001", "EXP_0001", "PRJ_0001", "COM_0001"]:
        node = nodes[node_id]
        assert node["period"] is not None, f"{node_id}.period no debe ser None"
        assert node["period"]["start"] is not None


def test_concept_expone_alt_terms_y_faceta_une_iso_25964_1(grafo_completo):
    """Regresión propia, introducida en [1.4.0] y nunca detectada hasta ahora:
    al mover tesauro_conceptos.terminos_alternativos a
    tesauro_conceptos_alt_labels, SQLiteReader nunca se actualizó para
    reconstruirlo -- Concept.alt_terms quedaba siempre None en el grafo.
    Además, UNE-ISO 25964-1: la faceta (antes esquema_clasificacion TEXT
    libre, ahora tesauro_facetas con FK) debe llegar al nodo como 'scheme'."""
    nodes = {n["id"]: n for n in grafo_completo["nodes"]}
    voc_0001 = nodes["VOC_0001"]
    assert voc_0001["alt_terms"] is not None
    assert "Digital Humanities" in voc_0001["alt_terms"]
    assert voc_0001["scheme"] == "Metodología Tecnológica"
    assert voc_0001["scheme_id"] == "FAC_0016"


def test_ttl_exportado_es_turtle_valido_y_sin_nombre_libre_como_nodo(grafo_completo):
    """Regresión: el TTL exportado nunca se había parseado con una librería
    RDF real. Dos defectos preexistentes solo visibles así: (1) 'dcat:' se
    usaba en los links (crm:P108... no, dcat:produces) sin @prefix dcat
    declarado -- Turtle inválido; (2) actividades_agentes.nombre_libre
    (texto libre, p. ej. '[Varios]', cuando no hay id_agente) se usaba
    igual que un id_agente real al generar P14i_performed Artists→Exhibition
    y Co-curators→Exhibition, produciendo un nodo 'jc:[Varios]' no válido
    como PNAME en Turtle. Ambos corregidos; este test evita que se
    reintroduzcan en silencio."""
    import rdflib

    from etl.output_generator import OutputGenerator

    generator = OutputGenerator()
    ttl = generator.generate_turtle(grafo_completo["nodes"], grafo_completo["links"])

    g = rdflib.Graph()
    g.parse(data=ttl, format="turtle")  # no debe lanzar BadSyntax
    assert len(g) > 0

    assert "jc:[Varios]" not in ttl
    assert "@prefix dcat:" in ttl


def test_ttl_formaliza_crmgeo_para_lugares_con_coordenadas(grafo_completo):
    """BIBLIOGRAFIA_FUNDAMENTOS.md §3 ítem 3 (CRMgeo): todo `Location` con
    coordenadas debe exportarse también como crmgeo:SP6_Declarative_Place y
    geo:Point (ficha sellada CRMgeo v2.0.1, cita CB_132e0b7e_a4458691), y
    enlazarse a la única instancia compartida de
    crmgeo:SP4_Spatial_Coordinate_Reference_System vía
    crmgeo:Q9_place_is_expressed_in_terms_of. Un `Location` sin coordenadas
    (p. ej. LOC_0058) no debe ganar ninguno de estos triples -- no hay
    geometría real que formalizar."""
    from etl.output_generator import OutputGenerator

    generator = OutputGenerator()
    ttl = generator.generate_turtle(grafo_completo["nodes"], grafo_completo["links"])

    nodes = {n["id"]: n for n in grafo_completo["nodes"]}
    con_coords = [n["id"] for n in nodes.values() if n.get("type") == "Location" and n.get("coordinates")]
    sin_coords = [n["id"] for n in nodes.values() if n.get("type") == "Location" and not n.get("coordinates")]
    assert con_coords, "no hay ningún Location con coordenadas para probar esto"
    assert sin_coords, "no hay ningún Location sin coordenadas para probar la exclusión"

    assert "jc:SRS_EPSG_4326 a crmgeo:SP4_Spatial_Coordinate_Reference_System ;" in ttl

    for loc_id in con_coords:
        assert f"jc:{loc_id} a crm:E53_Place, crmgeo:SP6_Declarative_Place, geo:Point ;" in ttl
        bloque = ttl[ttl.index(f"jc:{loc_id} a"):]
        bloque = bloque[:bloque.index("\n\n")]
        assert "crmgeo:Q9_place_is_expressed_in_terms_of jc:SRS_EPSG_4326" in bloque

    for loc_id in sin_coords:
        bloque = ttl[ttl.index(f"jc:{loc_id} a"):]
        bloque = bloque[:bloque.index("\n\n")]
        assert "crmgeo:" not in bloque, f"{loc_id} no tiene coordenadas, no debería tener triples CRMgeo"


def test_digitalheritage_expone_url_real_y_crmdig(grafo_completo):
    """BIBLIOGRAFIA_FUNDAMENTOS.md §3 ítem 4 (CRMdig): DigitalHeritage debía
    leer 'url' de institucion_o_url (texto libre de institución, casi
    siempre vacío) en vez de url_plataforma_web (la URL pública real) --
    regresión nunca detectada porque _node_to_turtle no tenía ninguna rama
    para DigitalHeritage, así que ni siquiera el campo (mal mapeado) llegaba
    al TTL. También verifica que repo_o_sparql_url/texto_alternativo_wcag
    (únicas columnas propias de actividades_portafolio) lleguen al grafo."""
    nodes = {n["id"]: n for n in grafo_completo["nodes"]}

    dig_0001 = nodes["DIG_0001"]
    assert dig_0001["url"] == "https://quinsac.mnba.gob.cl"
    assert dig_0001["repo_url"] == "https://quinsac.mnba.gob.cl"
    assert "QUINSAC" in dig_0001["accessibility_text"]

    # DIG_0012-0015 tienen '[Por determinar]' como url_principal -- debe
    # normalizarse a None, no a la URL inválida 'https://[Por determinar]'.
    dig_0012 = nodes["DIG_0012"]
    assert dig_0012["url"] is None
    assert dig_0012["repo_url"] is None


def test_ttl_formaliza_crmdig_para_digitalheritage(grafo_completo):
    """El TTL debe tipar cada DigitalHeritage también como
    crmdig:D1_Digital_Object (CRMdig v5.0, oficial, cidoc-crm.org/crmdig,
    verificado en vivo: "D1 Digital Object...does not depend on a specific
    physical carrier"), exponer su URL pública (schema:url), el locator del
    objeto digital en sí (rdfs:seeAlso) y el resumen de accesibilidad WCAG
    (schema:accessibilitySummary) cuando existen -- y nunca una URL
    corrompida a partir del marcador '[Por determinar]'."""
    from etl.output_generator import OutputGenerator

    generator = OutputGenerator()
    ttl = generator.generate_turtle(grafo_completo["nodes"], grafo_completo["links"])

    assert "jc:DIG_0001 a crm:E73_Information_Object, crmdig:D1_Digital_Object ;" in ttl
    assert "schema:url <https://quinsac.mnba.gob.cl>" in ttl
    assert "rdfs:seeAlso <https://quinsac.mnba.gob.cl>" in ttl
    assert "schema:accessibilitySummary" in ttl

    assert "Por determinar" not in ttl
    assert "@prefix crmdig:" in ttl

    import rdflib
    g = rdflib.Graph()
    g.parse(data=ttl, format="turtle")
    assert len(g) > 0


def test_read_verificaciones_autoridades_trae_solo_filas_con_fecha(grafo_completo):
    """BIBLIOGRAFIA_FUNDAMENTOS.md §3 ítem 6 (PROV-O): read_verificaciones_
    autoridades() debe traer las filas de las 3 tablas *_autoridades con
    fecha_consulta_edtf no vacía -- incluidas las 'descartado' (la actividad
    de verificación ocurrió igual, solo cambia su resultado), nunca las
    'sin_verificar' (no hay evento que documentar todavía)."""
    reader = SQLiteReader(grafo_completo["db_path"])
    verificaciones = reader.read_verificaciones_autoridades()

    assert verificaciones, "no se encontró ninguna verificación con fecha"
    assert all(v["fecha_consulta_edtf"] for v in verificaciones)
    assert all(v["estado_verificacion"] != "sin_verificar" for v in verificaciones)
    assert any(v["estado_verificacion"] == "descartado" for v in verificaciones)
    assert any(v["estado_verificacion"] == "verificado" for v in verificaciones)


def test_ttl_formaliza_provo_para_verificaciones_de_autoridad(grafo_completo):
    """Cada verificación con fecha debe generar una prov:Activity (atribuida
    a prov:wasAssociatedWith un prov:Agent, y con prov:used apuntando a la
    entidad local) -- y solo las 'verificado' deben además declarar el
    identificador externo como prov:Entity con prov:wasGeneratedBy, porque
    solo esas siguen exportándose como skos:exactMatch en el resto del TTL;
    un identificador 'descartado' ya no aparece en ningún otro triple, así
    que no hay recurso al que generar."""
    import rdflib

    from etl.output_generator import OutputGenerator

    reader = SQLiteReader(grafo_completo["db_path"])
    verificaciones = reader.read_verificaciones_autoridades()

    generator = OutputGenerator()
    ttl = generator.generate_turtle(grafo_completo["nodes"], grafo_completo["links"], verificaciones)

    assert "@prefix prov:" in ttl
    assert "jc:AgenteVerificacionAutomatizada a prov:Agent, prov:SoftwareAgent ;" in ttl
    assert ttl.count("a prov:Activity") == len(verificaciones)

    n_verificados = sum(1 for v in verificaciones if v["estado_verificacion"] == "verificado")
    assert ttl.count("a prov:Entity") == n_verificados
    assert "<https://www.wikidata.org/wiki/Q775376> a prov:Entity ;" in ttl
    assert "prov:wasGeneratedBy jc:VER_ORG_0002_wikidata" in ttl

    g = rdflib.Graph()
    g.parse(data=ttl, format="turtle")
    assert len(g) > 0


def test_ttl_exportado_conforma_con_shacl_shapes(grafo_completo):
    """BIBLIOGRAFIA_FUNDAMENTOS.md §3 ítem 5 (SHACL para el TTL): el TTL
    exportado debe satisfacer data/shapes.ttl (jcs:EntidadConLabelShape,
    jcs:ConceptoConFacetaShape, jcs:FacetaConPrefLabelShape). Evita que un
    Concept sin skos:inScheme, una faceta sin skos:prefLabel, o una entidad
    CIDOC/SKOS sin rdfs:label lleguen a producción sin que el test falle."""
    import pyshacl
    import rdflib

    from etl.output_generator import OutputGenerator

    generator = OutputGenerator()
    ttl = generator.generate_turtle(grafo_completo["nodes"], grafo_completo["links"])

    data_graph = rdflib.Graph()
    data_graph.parse(data=ttl, format="turtle")

    shapes_graph = rdflib.Graph()
    shapes_graph.parse(str(ROOT / "data" / "shapes.ttl"), format="turtle")

    conforms, _, results_text = pyshacl.validate(
        data_graph, shacl_graph=shapes_graph, inference="none"
    )
    assert conforms, f"El TTL no conforma con data/shapes.ttl:\n{results_text}"


def test_no_usa_predicados_cidoc_inexistentes_o_deprecados(grafo_completo):
    """Auditoría CIDOC-CRM (BIBLIOGRAFIA_FUNDAMENTOS.md §3 item 7, verificada contra
    el texto completo de la especificacion v7.1.3, no solo las citas ya selladas):
    P87_is_identified_by esta deprecada (y nunca significo lo que aqui se usaba para),
    P61_occurred_at y P355_is_area_of no existen en absoluto en CIDOC-CRM. Los tres
    fueron sustituidos por P74_has_current_or_former_residence, P11_had_participant
    y org:subOrganizationOf respectivamente -- este test evita que una regresion
    futura los reintroduzca en silencio."""
    predicados_prohibidos = {
        "crm:P87_is_identified_by",
        "crm:P61_occurred_at",
        "crm:P355_is_area_of",
    }
    usados = {l["predicate"] for l in grafo_completo["links"] if "predicate" in l}
    interseccion = usados & predicados_prohibidos
    assert not interseccion, (
        f"Predicados CIDOC-CRM inexistentes/deprecados en uso: {interseccion}"
    )


def test_org_loc_usa_p74_residencia(grafo_completo):
    """Organizacion->Lugar debe usar P74 (E39_Actor->E53_Place; E74_Group⊑E39_Actor),
    no la P87 deprecada que antes se usaba aqui con un sentido que nunca tuvo."""
    links_org_loc = [
        l for l in grafo_completo["links"]
        if l.get("_sheet_name") == "Lugares_y_Sedes_GENERATED"
    ]
    assert links_org_loc, "No se generó ningún enlace Organización→Lugar"
    for l in links_org_loc:
        assert l["predicate"] == "crm:P74_has_current_or_former_residence"


def test_media_y_formacion_usan_p11_con_organizacion(grafo_completo):
    """Medio/Congreso->Organizacion y Formacion->Organizacion deben usar
    P11_had_participant (E5_Event->E39_Actor), no el P61 inexistente ni la P87
    deprecada que antes se usaban aqui."""
    links_media_org = [
        l for l in grafo_completo["links"]
        if l.get("_sheet_name") == "Medios_y_Congresos" and l["target"].startswith("ORG_")
    ]
    links_edu_org = [
        l for l in grafo_completo["links"]
        if l.get("_sheet_name") == "Formacion_Academica" and l["target"].startswith("ORG_")
    ]
    assert links_media_org, "No se generó ningún enlace Medio/Congreso→Organización"
    assert links_edu_org, "No se generó ningún enlace Formación→Organización"
    for l in links_media_org + links_edu_org:
        assert l["predicate"] == "crm:P11_had_participant"


def test_ttl_declara_prefijo_org_para_suborganizationof(grafo_completo):
    """relaciones_grafo_lod.csv usa org:subOrganizationOf (W3C Organization Ontology)
    para ORG_0043->ORG_0013 en vez del P355 inexistente; el TTL debe declarar su
    namespace y la relación debe parsear correctamente con rdflib."""
    import rdflib

    from etl.output_generator import OutputGenerator

    generator = OutputGenerator()
    ttl = generator.generate_turtle(grafo_completo["nodes"], grafo_completo["links"])

    assert "@prefix org:" in ttl
    assert "org:subOrganizationOf" in ttl

    data_graph = rdflib.Graph()
    data_graph.parse(data=ttl, format="turtle")
    org_ns = rdflib.Namespace("http://www.w3.org/ns/org#")
    jc = rdflib.Namespace("https://jaimecuevas.com/resource/")
    assert (jc.ORG_0043, org_ns.subOrganizationOf, jc.ORG_0013) in data_graph


def test_graph_json_nombra_clase_cidoc_explicita(grafo_completo):
    """BIBLIOGRAFIA_FUNDAMENTOS.md §3 item 8: a diferencia del TTL (que ya nombra
    crm:Exx desde antes de esta auditoria), graph_data.json solo exponia el tipo de
    nodo propio del proyecto ('Agent', 'Organization', ...), una ontologia implicita.
    Cada nodo debe traer ahora tambien 'cidoc_class' con la misma clase que usa el
    TTL, sin que el campo 'type' que usa el frontend para su logica visual cambie."""
    from etl.output_generator import OutputGenerator
    from etl.validation import DataValidator

    generator = OutputGenerator()
    validator = DataValidator()
    validation_report = validator.validate(grafo_completo["nodes"], grafo_completo["links"])
    graph_json = generator.generate_graph_json(
        grafo_completo["nodes"], grafo_completo["links"], validation_report
    )

    assert graph_json["nodes"], "generate_graph_json no devolvió ningún nodo"
    for node in graph_json["nodes"]:
        assert "cidoc_class" in node, f"Nodo {node.get('id')} sin 'cidoc_class'"
        assert node["cidoc_class"] != "rdf:Resource", (
            f"Nodo {node.get('id')} de tipo {node.get('type')} sin clase CIDOC-CRM/SKOS "
            "mapeada (CIDOC_ENTITY_CLASSES debería cubrir todos los tipos reales)"
        )
        assert "type" in node, "El campo 'type' (usado por el frontend) no debe perderse"

    by_type = {n["type"]: n["cidoc_class"] for n in graph_json["nodes"]}
    assert by_type.get("Agent") == "crm:E21_Person"
    assert by_type.get("Organization") == "crm:E74_Group"
    assert by_type.get("Location") == "crm:E53_Place"


def test_ttl_emite_un_triple_schema_nationality_por_nacionalidad(grafo_completo):
    """Revisión del 21/12/2026 (MODELO_ENTIDAD_RELACION.md §9): nacionalidad
    salió de 'personas' a personas_nacionalidades (8/43 personas con doble
    nacionalidad) porque el TTL exportaba el literal compuesto completo
    ('Española | Chilena') como un único schema:nationality -- defecto RDF
    real, ya que la propiedad es repetible. Debe haber un triple por
    nacionalidad, nunca uno con '|' dentro del literal."""
    import rdflib
    from rdflib.namespace import Namespace

    from etl.output_generator import OutputGenerator

    generator = OutputGenerator()
    ttl = generator.generate_turtle(grafo_completo["nodes"], grafo_completo["links"])

    g = rdflib.Graph()
    g.parse(data=ttl, format="turtle")

    SCHEMA = Namespace("https://schema.org/")
    jc = Namespace("https://jaimecuevas.com/resource/")
    nacionalidades = list(g.objects(jc.PER_0001, SCHEMA.nationality))
    assert {str(n) for n in nacionalidades} == {"Española", "Chilena"}
    assert all("|" not in str(n) for n in g.objects(None, SCHEMA.nationality))


def test_ttl_declara_owl_imports_de_la_tbox_externa(grafo_completo):
    """Revisión ABox/TBox del 21/12/2026 (ver bibliografía de Miquel Centelles,
    UB, sobre separar TBox 'ont:'/ABox 'data:'): el TTL es ABox puro -- 0
    owl:Class/owl:ObjectProperty/owl:DatatypeProperty propias -- pero hasta
    ahora no declaraba en RDF (solo en MODELO_ENTIDAD_RELACION.md §3) qué
    TBox externa asumen sus instancias. jc: debe declararse owl:Ontology con
    un owl:imports por cada ontología externa que el dataset usa de verdad
    como clase/propiedad (no xsd:, que es solo tipos de datos)."""
    import rdflib
    from rdflib.namespace import OWL

    from etl.output_generator import OutputGenerator

    generator = OutputGenerator()
    ttl = generator.generate_turtle(grafo_completo["nodes"], grafo_completo["links"])

    g = rdflib.Graph()
    g.parse(data=ttl, format="turtle")

    jc_ontology = rdflib.URIRef("https://jaimecuevas.com/resource/")
    assert (jc_ontology, rdflib.RDF.type, OWL.Ontology) in g

    imports = set(g.objects(jc_ontology, OWL.imports))
    esperadas = {
        rdflib.URIRef("http://www.cidoc-crm.org/cidoc-crm/"),
        rdflib.URIRef("http://www.cidoc-crm.org/extensions/crmgeo/"),
        rdflib.URIRef("http://www.cidoc-crm.org/extensions/crmdig/"),
        rdflib.URIRef("http://www.w3.org/ns/prov#"),
        rdflib.URIRef("http://www.w3.org/2004/02/skos/core#"),
        rdflib.URIRef("https://schema.org/"),
        rdflib.URIRef("http://purl.org/dc/elements/1.1/"),
        rdflib.URIRef("http://purl.org/ontology/bibo/"),
        rdflib.URIRef("http://www.w3.org/ns/org#"),
        rdflib.URIRef("http://www.w3.org/ns/dcat#"),
        rdflib.URIRef("http://www.w3.org/2003/01/geo/wgs84_pos#"),
    }
    assert imports == esperadas, f"owl:imports no coincide: {imports.symmetric_difference(esperadas)}"
