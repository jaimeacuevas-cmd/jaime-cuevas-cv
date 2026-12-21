-- Esquema 3FN para el dataset maestro de jaime-cuevas-cv.
-- Generado a partir de data/CV_Dataset_Maestro_Jaime_Cuevas.xlsx y de la
-- auditoría AUDITORIA_DATASET_2026-12-21.md. El .xlsx sigue siendo la
-- interfaz de edición humana; esta base se regenera con
-- scripts/migrar_xlsx_a_sqlite.py y no se versiona en Git (ver .gitignore).
--
-- Convenciones:
--   * Todo identificador de entidad es TEXT con el prefijo de su universo
--     (PER_, ORG_, LOC_, CON_, EDU_, CAR_, PUB_, EXP_, PRJ_, COM_, DIG_),
--     igual que en el dataset original (ver DATA_DICTIONARY.md).
--   * Toda FK se declara explícitamente con ON DELETE RESTRICT: nunca se
--     permite borrar una entidad referenciada sin antes limpiar quien la
--     referencia (ver AUDITORIA_DATASET_2026-12-21.md, D1 de coleccion_maturana).
--   * El bloque geoespacial que antes se copiaba en 7 hojas vive en una sola
--     tabla (eventos_geograficos) con FK polimórfica (tipo_entidad, id_entidad).
--   * Las columnas gemelas detectadas en la auditoría (ano/año,
--     wikidata/wikidata_id) se colapsan en una sola columna.

PRAGMA foreign_keys = ON;

-- =====================================================================
-- Vocabulario controlado de predicados RDF (bloquea estructuralmente el
-- bug de las 93 filas con predicado_cidoc corrupto: ver auditoría §1)
-- =====================================================================
CREATE TABLE predicados_permitidos (
    predicado   TEXT PRIMARY KEY,   -- ej. 'crm:P14i_performed'
    namespace   TEXT NOT NULL,      -- 'crm' | 'schema' | 'skos' | 'dcat' | 'rdfs'
    descripcion TEXT
);

INSERT INTO predicados_permitidos (predicado, namespace, descripcion) VALUES
    ('crm:P14i_performed',                         'crm',   'Agente que desempeñó una actividad'),
    ('crm:P108_has_produced',                       'crm',   'Actividad que produjo un objeto/obra'),
    ('crm:P7_took_place_at',                        'crm',   'Evento que tuvo lugar en un sitio'),
    ('crm:P129i_is_subject_of',                     'crm',   'Entidad que es tema de un documento (forma canónica; unifica P129_is_subject_of/P129_subject_of)'),
    ('crm:P9_consists_of',                          'crm',   'Evento compuesto por sub-eventos'),
    ('crm:P14_carried_out_by',                      'crm',   'Actividad llevada a cabo por un agente'),
    ('crm:P67_refers_to',                           'crm',   'Documento que se refiere a una entidad'),
    ('crm:P11_had_participant',                     'crm',   'Evento con participación de un agente'),
    ('crm:P61_occurred_at',                         'crm',   'Evento que ocurrió en un lugar'),
    ('crm:P355_is_area_of',                         'crm',   'Relación de área/ámbito'),
    ('crm:P74_has_current_or_former_residence',     'crm',   'Agente con residencia en un lugar'),
    ('crm:P87_is_identified_by',                    'crm',   'Entidad identificada por un apelativo/código'),
    ('schema:funder',                               'schema','Entidad financiadora'),
    ('dcat:produces',                               'dcat',  'Actividad/proyecto que produce un recurso catalogado'),
    ('rdfs:seeAlso',                                'rdfs',  'Referencia genérica a otra entidad relacionada');

-- =====================================================================
-- Entidades núcleo
-- =====================================================================
CREATE TABLE personas (
    id_agente           TEXT PRIMARY KEY,
    nombre_completo      TEXT NOT NULL,
    nombre_corto         TEXT,
    rol_principal        TEXT,
    -- Categoría descriptiva libre ("Artista Histórico", "Persona (Colaborador)", ...),
    -- no un enum cerrado: el xlsx real usa ~9 variantes distintas, no un binario
    -- Persona/Organización (comprobado contra Agentes_y_Artistas antes de migrar).
    tipo_agente          TEXT NOT NULL,
    nacionalidad         TEXT,
    periodo_actividad    TEXT,
    orcid                TEXT,
    url_perfil_o_bio     TEXT,
    wikidata_id          TEXT,
    linkedin_url         TEXT,
    academia_edu_url     TEXT,
    google_scholar_url   TEXT,
    arteinformado_url    TEXT,
    github_url           TEXT,
    perfil_profesional   TEXT
);

CREATE TABLE organizaciones (
    id_organizacion TEXT PRIMARY KEY,
    sigla           TEXT,
    nombre_oficial  TEXT NOT NULL,
    tipo_institucion TEXT,
    ciudad          TEXT,
    pais            TEXT,
    url_oficial     TEXT,
    wikidata_id     TEXT
);

CREATE TABLE lugares (
    id_lugar        TEXT PRIMARY KEY,
    toponimo        TEXT NOT NULL,
    tipo_lugar      TEXT,
    comuna_distrito TEXT,
    ciudad          TEXT,
    pais            TEXT,
    latitud         REAL,
    longitud        REAL,
    geonames_id     TEXT,
    wikidata_id     TEXT,               -- colapsa wikidata_id + wikidata (auditoría §6)
    parent_org_id   TEXT REFERENCES organizaciones(id_organizacion) ON DELETE RESTRICT,
    is_user_primary INTEGER DEFAULT 0,
    precision_type  TEXT,
    descripcion     TEXT,
    why_relevant    TEXT,
    micro_summary   TEXT,
    is_core         INTEGER DEFAULT 0
);

CREATE TABLE tesauro_conceptos (
    id_concepto         TEXT PRIMARY KEY,
    termino_preferente   TEXT NOT NULL,   -- skos:prefLabel
    terminos_alternativos TEXT,           -- skos:altLabel (texto libre hasta normalizar en tabla aparte)
    definicion_alcance   TEXT,            -- skos:scopeNote / skos:definition
    uri_aat_getty        TEXT,            -- skos:exactMatch / skos:closeMatch
    esquema_clasificacion TEXT
);

-- =====================================================================
-- Bloque geoespacial unificado (antes copiado en 7 hojas; auditoría §5)
-- =====================================================================
CREATE TABLE eventos_geograficos (
    id_evento_geo      INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo_entidad        TEXT NOT NULL,   -- 'formacion_academica' | 'trayectoria_laboral' | 'publicaciones' | ...
    id_entidad          TEXT NOT NULL,   -- FK polimórfica (no declarable en SQL puro; validada en Python, ver tests/test_esquema_sqlite.py)
    nodo_origen         TEXT,
    coordenadas_origen  TEXT,
    nodo_destino        TEXT,
    coordenadas_destino TEXT,
    tipo_geometria      TEXT,
    escala_territorial  TEXT,
    concepto_espacial   TEXT
);
CREATE INDEX idx_eventos_geograficos_entidad ON eventos_geograficos(tipo_entidad, id_entidad);

-- =====================================================================
-- Trayectoria biográfico-profesional
-- =====================================================================
CREATE TABLE formacion_academica (
    id_formacion               TEXT PRIMARY KEY,
    id_agente                  TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,
    nivel_formativo             TEXT,
    nombre_programa             TEXT NOT NULL,
    institucion                 TEXT,
    id_organizacion             TEXT REFERENCES organizaciones(id_organizacion) ON DELETE RESTRICT,
    ano_inicio                  TEXT,
    ano_fin                     TEXT,
    distincion                  TEXT,
    url_institucional_programa  TEXT
);

CREATE TABLE trayectoria_laboral (
    id_cargo                 TEXT PRIMARY KEY,
    id_agente                TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,
    cargo_o_rol               TEXT NOT NULL,
    institucion                TEXT,
    id_organizacion            TEXT REFERENCES organizaciones(id_organizacion) ON DELETE RESTRICT,
    periodo_inicio             TEXT,
    periodo_fin                TEXT,
    competencias_y_herramientas TEXT,
    logros_destacados          TEXT,
    url_institucion            TEXT
);

CREATE TABLE publicaciones (
    id_publicacion          TEXT PRIMARY KEY,
    id_agente                TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,
    tipo_publicacion         TEXT,
    titulo_publicacion       TEXT NOT NULL,
    editorial_institucion     TEXT,
    id_organizacion_editorial TEXT REFERENCES organizaciones(id_organizacion) ON DELETE RESTRICT,
    ano                       TEXT,
    isbn_identificador        TEXT,
    indexacion                 TEXT,
    url_publicacion_o_catalogo TEXT,
    abstract_resumen           TEXT,
    palabras_clave             TEXT,
    drive_pdf_url              TEXT
);

-- Normaliza coautores_editores (antes '|'-separado; auditoría §4).
-- nombre_libre: el texto original cuando no hay un id_agente que lo resuelva
-- (persona externa sin ficha en `personas`, o anotación como "Varios autores").
-- Nunca se descarta un coautor por no tener match: queda registrado en
-- nombre_libre y data/reportes/coautores_sin_resolver.csv documenta el caso.
CREATE TABLE publicaciones_autores (
    id_publicacion TEXT NOT NULL REFERENCES publicaciones(id_publicacion) ON DELETE RESTRICT,
    orden          INTEGER NOT NULL,
    id_agente      TEXT REFERENCES personas(id_agente) ON DELETE RESTRICT,
    nombre_libre   TEXT NOT NULL,
    PRIMARY KEY (id_publicacion, orden),
    CHECK (id_agente IS NOT NULL OR nombre_libre IS NOT NULL)
);

CREATE TABLE exposiciones_curadurias (
    id_exposicion             TEXT PRIMARY KEY,
    id_agente                 TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,
    rol_desempenado            TEXT,
    titulo_exposicion          TEXT NOT NULL,
    institucion_lugar          TEXT,
    id_organizacion_sede       TEXT REFERENCES organizaciones(id_organizacion) ON DELETE RESTRICT,
    ano                        TEXT,
    fecha_inicio               TEXT,
    fecha_fin                  TEXT,
    url_cartelera_o_registro   TEXT,
    drive_dossier_url          TEXT,
    id_lugar_origen            TEXT REFERENCES lugares(id_lugar) ON DELETE RESTRICT,
    id_lugar_destino           TEXT REFERENCES lugares(id_lugar) ON DELETE RESTRICT,
    texto_curatorial_resumen   TEXT,
    palabras_clave_curatoria   TEXT
);

-- Normaliza id_co_curadores / id_artistas_involucrados (auditoría §4).
-- Igual que publicaciones_autores: no todo token es un PER_ real (hay
-- anotaciones como "[N/A]", "53 Artistas emergentes UCH", "Colección MUSAC");
-- esos quedan en valor_libre en vez de perderse o inventarse un id_agente.
CREATE TABLE exposiciones_cocuradores (
    id_exposicion TEXT NOT NULL REFERENCES exposiciones_curadurias(id_exposicion) ON DELETE RESTRICT,
    orden         INTEGER NOT NULL,
    id_agente     TEXT REFERENCES personas(id_agente) ON DELETE RESTRICT,
    valor_libre   TEXT NOT NULL,
    PRIMARY KEY (id_exposicion, orden)
);

CREATE TABLE exposiciones_artistas (
    id_exposicion TEXT NOT NULL REFERENCES exposiciones_curadurias(id_exposicion) ON DELETE RESTRICT,
    orden         INTEGER NOT NULL,
    id_agente     TEXT REFERENCES personas(id_agente) ON DELETE RESTRICT,
    valor_libre   TEXT NOT NULL,
    PRIMARY KEY (id_exposicion, orden)
);

CREATE TABLE proyectos_y_fondos (
    id_proyecto                       TEXT PRIMARY KEY,
    id_agente                          TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,
    rol_desempenado                    TEXT,
    nombre_proyecto_o_premio           TEXT NOT NULL,
    institucion_agencia_financiamiento TEXT,
    id_organizacion_financiera         TEXT REFERENCES organizaciones(id_organizacion) ON DELETE RESTRICT,
    ano_adjudicacion                   TEXT,
    url_proyecto_o_resolucion          TEXT
);

CREATE TABLE medios_y_congresos (
    id_comunicacion       TEXT PRIMARY KEY,
    id_agente              TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,
    formato                 TEXT,
    tema_titulo             TEXT NOT NULL,
    evento_o_medio          TEXT,
    id_organizacion_medio   TEXT REFERENCES organizaciones(id_organizacion) ON DELETE RESTRICT,
    ano                     TEXT,
    url_medio_o_registro    TEXT
);

CREATE TABLE portafolio_digital (
    id_digital               TEXT PRIMARY KEY,
    id_agente                 TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,
    tipo_proyecto              TEXT,
    nombre_proyecto            TEXT NOT NULL,
    institucion_o_url          TEXT,
    id_organizacion_asociada   TEXT REFERENCES organizaciones(id_organizacion) ON DELETE RESTRICT,
    url_plataforma_web         TEXT,
    repo_o_sparql_url          TEXT,
    impacto_o_descripcion      TEXT,
    texto_alternativo_wcag     TEXT
);

-- =====================================================================
-- Grafo de relaciones LOD (auditoría §1, §2, §3)
-- =====================================================================
CREATE TABLE relaciones_grafo_lod (
    id_relacion         TEXT PRIMARY KEY,
    id_origen           TEXT NOT NULL,   -- FK polimórfica: puede apuntar a cualquier universo de ID
    predicado_cidoc     TEXT NOT NULL REFERENCES predicados_permitidos(predicado) ON DELETE RESTRICT,
    id_destino          TEXT NOT NULL,   -- FK polimórfica
    anio_edtf           TEXT,            -- unifica ano/año (auditoría §2); formato EDTF (ver BIBLIOGRAFIA_FUNDAMENTOS.md §2.2)
    descripcion_semantica TEXT
);
CREATE INDEX idx_relaciones_origen  ON relaciones_grafo_lod(id_origen);
CREATE INDEX idx_relaciones_destino ON relaciones_grafo_lod(id_destino);

-- =====================================================================
-- Índices de apoyo para los validadores existentes (scripts/etl/validation.py)
-- =====================================================================
CREATE INDEX idx_personas_orcid      ON personas(orcid);
CREATE INDEX idx_personas_wikidata   ON personas(wikidata_id);
CREATE INDEX idx_organizaciones_wiki ON organizaciones(wikidata_id);
CREATE INDEX idx_lugares_wikidata    ON lugares(wikidata_id);
