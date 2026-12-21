-- Esquema 3FN v2 para el dataset maestro de jaime-cuevas-cv.
-- v1: migración de data/CV_Dataset_Maestro_Jaime_Cuevas.xlsx (CHANGELOG [1.3.0]).
-- v2: modelo entidad-relación formal + unificación de las 7 tablas de "evento
-- biográfico" en `actividades` (E7_Activity de CIDOC-CRM) + normalización de
-- los campos '|'-separados que v1 no había tocado (CHANGELOG [1.4.0]).
-- Ver MODELO_ENTIDAD_RELACION.md para el diagrama, las cardinalidades y el
-- cruce completo con clases/propiedades CIDOC-CRM, y
-- AUDITORIA_DATASET_2026-12-21.md §9 para las cifras que motivaron cada tabla.
--
-- La interfaz de edición humana pasa a ser data/csv/*.csv (un archivo por
-- tabla de este esquema, ver scripts/migrar_csv_a_sqlite.py). Esta base se
-- regenera en cada build y no se versiona en Git (ver .gitignore).

PRAGMA foreign_keys = ON;

-- =====================================================================
-- Vocabularios controlados (E55_Type)
-- =====================================================================
CREATE TABLE predicados_permitidos (
    predicado   TEXT PRIMARY KEY,
    namespace   TEXT NOT NULL,
    descripcion TEXT
);

-- Los valores de este vocabulario viven en data/csv/predicados_permitidos.csv
-- (editable igual que cualquier otra tabla, no se insertan aquí a fuego:
-- scripts/migrar_csv_a_sqlite.py los carga desde el CSV).

-- Vocabulario cerrado de tipos de actividad (reemplaza la separación en 7
-- tablas físicas: ver MODELO_ENTIDAD_RELACION.md §1). Sus valores viven en
-- data/csv/tipos_actividad.csv, por la misma razón que predicados_permitidos.
-- Base teórica (BIBLIOGRAFIA_FUNDAMENTOS.md §3 item 9, Hjørland 2013, cita
-- CB_65b20b73_40403e5f: "A given paradigm reveals itself in the way books
-- of art history are organized ... and in the way art exhibitions are
-- organized"): estas 7 categorías no son universales ni neutras -- son las
-- categorías con que la academia e instituciones museísticas occidentales
-- organizan y valoran una trayectoria profesional (formación, cargo,
-- publicación, curaduría, proyecto/fondo, medio, portafolio digital), y no
-- aplicarían igual a otro tipo de práctica patrimonial (p. ej. oficios
-- tradicionales, transmisión oral). Se heredan deliberadamente del propio
-- dataset maestro de Jaime, sin universalizarlas. Ver
-- MODELO_ENTIDAD_RELACION.md §7.
CREATE TABLE tipos_actividad (
    tipo_actividad TEXT PRIMARY KEY,
    clase_cidoc    TEXT NOT NULL DEFAULT 'E7_Activity',
    descripcion    TEXT
);

-- =====================================================================
-- Entidades núcleo
-- =====================================================================
CREATE TABLE personas (
    id_agente           TEXT PRIMARY KEY,
    nombre_completo      TEXT NOT NULL,
    nombre_corto         TEXT,
    -- rol_principal sale a personas_roles (ver más abajo, tras
    -- personas_identificadores): 42/43 personas (98%) tenían 2-4 roles
    -- concatenados con '|' -- mismo defecto de 1FN que un campo '|' en
    -- cualquier otra tabla (hallazgo de la revisión del 21/12/2026, no
    -- detectado por la auditoría 1FN original de [1.4.0]).
    -- Vocabulario cerrado verificado contra los 9 valores reales del dataset
    -- (no es un binario Persona/Organización; ver auditoría [1.3.0]). Base
    -- teórica (BIBLIOGRAFIA_FUNDAMENTOS.md §3 item 9, Hjørland 2013, ficha
    -- sellada bibliografia_central/fichas_base/65b20b734ff0_..., cita
    -- CB_65b20b73_ec032d86: "a classification tends to reveal the
    -- theoretical outlook of its creator"): esta lista marca el género
    -- gramatical explícitamente en el propio valor (Histórico/Histórica,
    -- Contemporáneo/Contemporánea) en vez de dejarlo implícito o inferido
    -- del nombre -- decisión alineada con la perspectiva de género que
    -- README.md ya declara, no un efecto colateral de cómo se escribió el
    -- Excel original. Ver MODELO_ENTIDAD_RELACION.md §7 para el criterio
    -- completo de esta y las otras dos listas cerradas (fuente_autoridad,
    -- tipos_actividad).
    tipo_agente          TEXT NOT NULL CHECK (tipo_agente IN (
                             'Persona', 'Persona (Colaborador)', 'Persona (Investigador)',
                             'Persona (Artista Contemporáneo)', 'Persona (Artista Contemporánea)',
                             'Artista Histórico', 'Artista Histórica',
                             'Artista Contemporáneo', 'Artista Contemporánea'
                         )),
    -- nacionalidad sale a personas_nacionalidades (ver más abajo): 8/43
    -- personas (19%) tienen doble nacionalidad concatenada con '|', y ese
    -- literal compuesto se exportaba sin dividir a schema:nationality en
    -- el TTL -- defecto RDF real (schema:nationality es una propiedad
    -- repetible: debe ser un triple por nacionalidad, no un literal
    -- compuesto), no solo un problema de 1FN en la base. Ver
    -- MODELO_ENTIDAD_RELACION.md §9 revisión 21/12/2026.
    periodo_actividad    TEXT,
    url_perfil_o_bio     TEXT,
    perfil_profesional   TEXT
);

-- orcid y wikidata_id salen a personas_autoridades (ver más abajo, tras
-- organizaciones/lugares): mismo motivo que personas_identificadores, más
-- un estado de verificación explícito -- dos QIDs de Wikidata resultaron
-- erróneos al verificar contra la API en vivo (AUDITORIA_DATASET_2026-12-21.md
-- §10), y una columna suelta no distingue "nunca comprobado" de "comprobado".

-- Normaliza linkedin_url/academia_edu_url/google_scholar_url/arteinformado_url/
-- github_url (antes 5 columnas en `personas`; 42/43 personas tenían 2+ pobladas:
-- mismo defecto de 1FN que un campo '|', solo que expandido en columnas).
CREATE TABLE personas_identificadores (
    id_agente TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,
    tipo      TEXT NOT NULL CHECK (tipo IN ('linkedin', 'academia_edu', 'google_scholar', 'arteinformado', 'github')),
    valor     TEXT NOT NULL,
    PRIMARY KEY (id_agente, tipo)
);

-- Normaliza rol_principal (antes TEXT '|'-separado, 42/43 filas, 98%).
-- orden preserva el orden original de declaración en el dataset (el
-- primero suele ser el rol más relevante/principal).
CREATE TABLE personas_roles (
    id_agente TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,
    orden     INTEGER NOT NULL,
    rol       TEXT NOT NULL,
    PRIMARY KEY (id_agente, orden)
);

-- Normaliza nacionalidad (antes TEXT '|'-separado, 8/43 filas con doble
-- nacionalidad). A diferencia de personas_roles, este campo sí tenía un
-- defecto RDF real aguas abajo: scripts/etl/output_generator.py exportaba
-- el literal compuesto completo como un único triple schema:nationality,
-- en vez de un triple por nacionalidad (propiedad repetible) -- corregido
-- junto con esta migración. Ver MODELO_ENTIDAD_RELACION.md §9.
CREATE TABLE personas_nacionalidades (
    id_agente    TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,
    orden        INTEGER NOT NULL,
    nacionalidad TEXT NOT NULL,
    PRIMARY KEY (id_agente, orden)
);

CREATE TABLE organizaciones (
    id_organizacion TEXT PRIMARY KEY,
    sigla           TEXT,
    nombre_oficial  TEXT NOT NULL,
    tipo_institucion TEXT,
    -- ciudad/pais se mantienen como atributo descriptivo propio de la
    -- organización, NO como FK a `lugares`: 9/44 organizaciones no tienen
    -- fila propia en `lugares`, forzar la FK perdería ese dato sin beneficio
    -- real medible (decisión explícita, ver MODELO_ENTIDAD_RELACION.md §5).
    ciudad          TEXT,
    pais            TEXT,
    url_oficial     TEXT
    -- wikidata_id sale a organizaciones_autoridades (ver más abajo).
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
    -- geonames_id y wikidata_id salen a lugares_autoridades (ver más abajo).
    parent_org_id   TEXT REFERENCES organizaciones(id_organizacion) ON DELETE RESTRICT,
    is_user_primary INTEGER DEFAULT 0,
    precision_type  TEXT,
    descripcion     TEXT,
    why_relevant    TEXT,
    micro_summary   TEXT,
    is_core         INTEGER DEFAULT 0
);

-- =====================================================================
-- Autoridades externas (Wikidata/ORCID/GeoNames) con estado de
-- verificación -- reemplaza wikidata_id/orcid/geonames_id como columnas
-- sueltas en personas/organizaciones/lugares (AUDITORIA_DATASET_2026-12-21.md
-- §10, a partir del diagnóstico comparativo con coleccion_maturana, que
-- usa el mismo patrón en personas_autoridades/organizaciones_autoridades).
-- Una columna suelta no distingue "nunca comprobado" de "comprobado": dos
-- QIDs de Wikidata (Q5918342 en [1.3.0], Q1138865/Q232438/Q2931448 en
-- [1.5.0]) resultaron erróneos sin que nada en el esquema lo advirtiera.
-- 'descartado' conserva el identificador erróneo como registro histórico
-- (nunca se borra en silencio); el índice único parcial garantiza que solo
-- exista una fila "vigente" (verificado o sin_verificar) por entidad+fuente.
--
-- Base teórica del vocabulario fuente_autoridad y de estado_verificacion
-- (BIBLIOGRAFIA_FUNDAMENTOS.md §3 item 9, Hjørland 2013, cita
-- CB_65b20b73_cc635e4e: "Concepts and semantic relations are not a priori
-- or neutral, but should be examined in relation to their implications
-- for the users they are meant to serve"): cada fuente se restringe al
-- tipo de entidad para el que fue diseñada como estándar de identidad
-- (Wikidata: cobertura general; ORCID: específico de personas
-- investigadoras; GeoNames: específico de lugares) en vez de aceptar
-- cualquier identificador externo como intercambiable. estado_verificacion
-- nunca da por válido un identificador solo porque la consulta a la API
-- respondió sin error -- "nunca en silencio/nunca adivinado", el mismo
-- criterio que llevó a descartar 5 QIDs en AUDITORIA_DATASET_2026-12-21.md
-- §10 -- lo que Hjørland llama examinar las implicaciones de una
-- clasificación, no solo su disponibilidad técnica. Ver
-- MODELO_ENTIDAD_RELACION.md §7.
-- =====================================================================
CREATE TABLE personas_autoridades (
    id_autoridad        INTEGER PRIMARY KEY AUTOINCREMENT,
    id_agente           TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,
    fuente_autoridad    TEXT NOT NULL CHECK (fuente_autoridad IN ('wikidata', 'orcid')),
    identificador_externo TEXT NOT NULL,
    estado_verificacion TEXT NOT NULL CHECK (estado_verificacion IN ('verificado', 'sin_verificar', 'descartado')),
    fecha_consulta_edtf TEXT,
    observaciones       TEXT,
    UNIQUE (id_agente, fuente_autoridad, identificador_externo),
    CHECK (estado_verificacion <> 'verificado' OR fecha_consulta_edtf IS NOT NULL)
);
CREATE UNIQUE INDEX ux_personas_autoridades_vigente
    ON personas_autoridades(id_agente, fuente_autoridad) WHERE estado_verificacion <> 'descartado';

CREATE TABLE organizaciones_autoridades (
    id_autoridad        INTEGER PRIMARY KEY AUTOINCREMENT,
    id_organizacion     TEXT NOT NULL REFERENCES organizaciones(id_organizacion) ON DELETE RESTRICT,
    fuente_autoridad    TEXT NOT NULL CHECK (fuente_autoridad IN ('wikidata')),
    identificador_externo TEXT NOT NULL,
    estado_verificacion TEXT NOT NULL CHECK (estado_verificacion IN ('verificado', 'sin_verificar', 'descartado')),
    fecha_consulta_edtf TEXT,
    observaciones       TEXT,
    UNIQUE (id_organizacion, fuente_autoridad, identificador_externo),
    CHECK (estado_verificacion <> 'verificado' OR fecha_consulta_edtf IS NOT NULL)
);
CREATE UNIQUE INDEX ux_organizaciones_autoridades_vigente
    ON organizaciones_autoridades(id_organizacion, fuente_autoridad) WHERE estado_verificacion <> 'descartado';

CREATE TABLE lugares_autoridades (
    id_autoridad        INTEGER PRIMARY KEY AUTOINCREMENT,
    id_lugar            TEXT NOT NULL REFERENCES lugares(id_lugar) ON DELETE RESTRICT,
    fuente_autoridad    TEXT NOT NULL CHECK (fuente_autoridad IN ('wikidata', 'geonames')),
    identificador_externo TEXT NOT NULL,
    estado_verificacion TEXT NOT NULL CHECK (estado_verificacion IN ('verificado', 'sin_verificar', 'descartado')),
    fecha_consulta_edtf TEXT,
    observaciones       TEXT,
    UNIQUE (id_lugar, fuente_autoridad, identificador_externo),
    CHECK (estado_verificacion <> 'verificado' OR fecha_consulta_edtf IS NOT NULL)
);
CREATE UNIQUE INDEX ux_lugares_autoridades_vigente
    ON lugares_autoridades(id_lugar, fuente_autoridad) WHERE estado_verificacion <> 'descartado';

-- UNE-ISO 25964-1 (tesauros): faceta/esquema de clasificación de un concepto.
-- Antes tesauro_conceptos.esquema_clasificacion era TEXT libre, 21/21 filas
-- con un valor distinto cada una, sin tabla propia ni FK (mismo antipatrón
-- H6 ya resuelto por coleccion_maturana -- ver
-- DIAGNOSTICO_COMPARATIVO_COLECCION_MATURANA.md §3.2).
CREATE TABLE tesauro_facetas (
    id_faceta     TEXT PRIMARY KEY,
    nombre_faceta TEXT NOT NULL UNIQUE
);

CREATE TABLE tesauro_conceptos (
    id_concepto         TEXT PRIMARY KEY,
    termino_preferente   TEXT NOT NULL,   -- skos:prefLabel
    definicion_alcance   TEXT,            -- skos:scopeNote / skos:definition
    uri_aat_getty        TEXT,            -- skos:exactMatch / skos:closeMatch
    id_faceta            TEXT REFERENCES tesauro_facetas(id_faceta) ON DELETE RESTRICT
);

-- Normaliza terminos_alternativos (antes TEXT '|'-separado, 21/21 filas;
-- ahora skos:altLabel real, multivaluado de verdad). En términos de
-- UNE-ISO 25964-1 esta tabla ya cubre la relación de "equivalencia"
-- (términos preferente/alternativo del mismo concepto); ver
-- tesauro_conceptos_relaciones abajo para jerárquica/asociativa.
CREATE TABLE tesauro_conceptos_alt_labels (
    id_concepto         TEXT NOT NULL REFERENCES tesauro_conceptos(id_concepto) ON DELETE RESTRICT,
    termino_alternativo TEXT NOT NULL,
    PRIMARY KEY (id_concepto, termino_alternativo)
);

-- UNE-ISO 25964-1: relaciones jerárquica (broader/narrower) y asociativa
-- entre dos CONCEPTOS DISTINTOS del tesauro (no entre un concepto y su
-- propia faceta, eso es tesauro_facetas arriba; no es "equivalencia",
-- eso ya lo cubre tesauro_conceptos_alt_labels). Se crea vacía a
-- propósito: no hay evidencia en el dataset actual de qué conceptos se
-- relacionan jerárquica o asociativamente entre sí -- inventarlo violaría
-- "nunca adivinado". Queda lista para que Jaime (criterio de historiador
-- del arte, no de esta migración) la pueble cuando corresponda --
-- ver BIBLIOGRAFIA_FUNDAMENTOS.md §3 ítem 2.
CREATE TABLE tesauro_conceptos_relaciones (
    id_concepto             TEXT NOT NULL REFERENCES tesauro_conceptos(id_concepto) ON DELETE RESTRICT,
    tipo_relacion           TEXT NOT NULL CHECK (tipo_relacion IN ('jerarquica', 'asociativa')),
    id_concepto_relacionado TEXT NOT NULL REFERENCES tesauro_conceptos(id_concepto) ON DELETE RESTRICT,
    PRIMARY KEY (id_concepto, tipo_relacion, id_concepto_relacionado),
    CHECK (id_concepto <> id_concepto_relacionado)
);

-- =====================================================================
-- Actividades (E7_Activity unificada) — reemplaza formacion_academica,
-- trayectoria_laboral, publicaciones, exposiciones_curadurias,
-- proyectos_y_fondos, medios_y_congresos y portafolio_digital.
--
-- id_actividad conserva el prefijo histórico de cada entidad original
-- (EDU_/CAR_/PUB_/EXP_/PRJ_/COM_/DIG_) como valor de texto: no se renumera
-- nada, así ningún id_origen/id_destino de relaciones_grafo_lod necesita
-- remapeo. tipo_actividad es el discriminador real, el prefijo es solo
-- legible por convención histórica.
-- =====================================================================
CREATE TABLE actividades (
    id_actividad       TEXT PRIMARY KEY,
    tipo_actividad     TEXT NOT NULL REFERENCES tipos_actividad(tipo_actividad) ON DELETE RESTRICT,
    id_agente          TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,   -- P14_carried_out_by
    titulo             TEXT NOT NULL,                                                      -- P102_has_title
    rol_desempenado    TEXT,                                                               -- P14.1_in_the_role_of
    id_organizacion    TEXT REFERENCES organizaciones(id_organizacion) ON DELETE RESTRICT,
    -- Rol de la organización asociada: antes eran 5 columnas distintas
    -- (id_organizacion_editorial/_sede/_financiera/_medio/_asociada) más
    -- id_organizacion simple en formacion_academica/trayectoria_laboral.
    rol_organizacion   TEXT CHECK (rol_organizacion IN (
                             'formadora', 'empleadora', 'editorial', 'sede', 'financiera', 'medio', 'asociada'
                         )),
    institucion_libre  TEXT,    -- texto libre cuando no hay id_organizacion que resuelva (nunca se descarta)
    periodo_inicio     TEXT,    -- EDTF
    periodo_fin        TEXT,    -- EDTF
    descripcion        TEXT,
    url_principal      TEXT,
    CHECK (id_organizacion IS NULL OR rol_organizacion IS NOT NULL)
);
CREATE INDEX idx_actividades_agente ON actividades(id_agente);
CREATE INDEX idx_actividades_organizacion ON actividades(id_organizacion);
CREATE INDEX idx_actividades_tipo ON actividades(tipo_actividad);

-- Tablas de extensión (patrón "herencia de tablas"): solo columnas que no
-- generalizan a todas las actividades. trayectoria_laboral y
-- proyectos_y_fondos no necesitan extensión (todas sus columnas generalizan).
CREATE TABLE actividades_formacion (
    id_actividad   TEXT PRIMARY KEY REFERENCES actividades(id_actividad) ON DELETE RESTRICT,
    nivel_formativo TEXT,
    distincion      TEXT
);

CREATE TABLE actividades_publicacion (
    id_actividad       TEXT PRIMARY KEY REFERENCES actividades(id_actividad) ON DELETE RESTRICT,
    tipo_publicacion    TEXT,
    isbn_identificador  TEXT,
    indexacion          TEXT,
    drive_pdf_url       TEXT
);

CREATE TABLE actividades_exposicion (
    id_actividad      TEXT PRIMARY KEY REFERENCES actividades(id_actividad) ON DELETE RESTRICT,
    drive_dossier_url TEXT
);

CREATE TABLE actividades_medio (
    id_actividad TEXT PRIMARY KEY REFERENCES actividades(id_actividad) ON DELETE RESTRICT,
    formato      TEXT
);

CREATE TABLE actividades_portafolio (
    id_actividad           TEXT PRIMARY KEY REFERENCES actividades(id_actividad) ON DELETE RESTRICT,
    repo_o_sparql_url      TEXT,
    texto_alternativo_wcag TEXT
);

-- Generaliza publicaciones_autores + exposiciones_cocuradores +
-- exposiciones_artistas con un discriminador de rol. nombre_libre: el texto
-- original cuando no hay un id_agente que lo resuelva (persona externa sin
-- ficha, o anotación tipo "Varios autores"/"[N/A]") — nunca se descarta.
CREATE TABLE actividades_agentes (
    id_actividad TEXT NOT NULL REFERENCES actividades(id_actividad) ON DELETE RESTRICT,
    rol          TEXT NOT NULL CHECK (rol IN ('autor', 'cocurador', 'artista')),
    -- orden es independiente por rol: la misma exposición puede tener un
    -- 'orden 1' de cocurador y un 'orden 1' de artista a la vez (dos listas
    -- distintas antes de unificarlas en esta tabla).
    orden        INTEGER NOT NULL,
    id_agente    TEXT REFERENCES personas(id_agente) ON DELETE RESTRICT,
    nombre_libre TEXT NOT NULL,
    PRIMARY KEY (id_actividad, rol, orden)
);

-- Generaliza palabras_clave, palabras_clave_curatoria, tipo_proyecto
-- (portafolio) -- categoría 'tematica' --, competencias_y_herramientas
-- -- categoría 'competencia' -- y logros_destacados -- categoría 'logro' --
-- de trayectoria_laboral: todos eran campos '|'-separados. `categoria` se
-- conserva (en vez de fundir todo en una sola bolsa sin distinción) para no
-- perder de qué campo original viene cada palabra.
CREATE TABLE actividades_palabras_clave (
    id_actividad TEXT NOT NULL REFERENCES actividades(id_actividad) ON DELETE RESTRICT,
    categoria    TEXT NOT NULL CHECK (categoria IN ('tematica', 'competencia', 'logro')),
    palabra      TEXT NOT NULL,
    PRIMARY KEY (id_actividad, categoria, palabra)
);

-- Generaliza id_lugar_origen/id_lugar_destino (antes solo en
-- exposiciones_curadurias) a cualquier tipo de actividad.
CREATE TABLE actividades_lugares (
    id_actividad TEXT NOT NULL REFERENCES actividades(id_actividad) ON DELETE RESTRICT,
    rol_lugar    TEXT NOT NULL CHECK (rol_lugar IN ('origen', 'destino', 'sede')),
    id_lugar     TEXT NOT NULL REFERENCES lugares(id_lugar) ON DELETE RESTRICT,
    PRIMARY KEY (id_actividad, rol_lugar)
);

-- =====================================================================
-- Bloque geoespacial (cartografía) — ahora con FK real a `actividades` en
-- vez de la FK polimórfica (tipo_entidad, id_entidad) validada solo en
-- Python: al existir una sola tabla de actividades, el discriminador ya no
-- hace falta.
-- =====================================================================
CREATE TABLE eventos_geograficos (
    id_evento_geo       INTEGER PRIMARY KEY AUTOINCREMENT,
    id_actividad         TEXT NOT NULL REFERENCES actividades(id_actividad) ON DELETE RESTRICT,
    nodo_origen          TEXT,
    coordenadas_origen   TEXT,
    nodo_destino         TEXT,
    coordenadas_destino  TEXT,
    tipo_geometria       TEXT CHECK (tipo_geometria IN ('Point', 'LineString'))
);
CREATE INDEX idx_eventos_geograficos_actividad ON eventos_geograficos(id_actividad);

-- Generaliza escala_territorial (16% de las filas con '|').
CREATE TABLE eventos_geograficos_escalas (
    id_evento_geo INTEGER NOT NULL REFERENCES eventos_geograficos(id_evento_geo) ON DELETE RESTRICT,
    escala        TEXT NOT NULL,
    PRIMARY KEY (id_evento_geo, escala)
);

-- Generaliza concepto_espacial (75% de las filas con '|'), intentando
-- resolver contra tesauro_conceptos (SKOS real); cuando no resuelve,
-- concepto_libre preserva el texto original (mismo patrón nombre_libre).
CREATE TABLE eventos_geograficos_conceptos (
    id_evento_geo_concepto INTEGER PRIMARY KEY AUTOINCREMENT,
    id_evento_geo           INTEGER NOT NULL REFERENCES eventos_geograficos(id_evento_geo) ON DELETE RESTRICT,
    id_concepto             TEXT REFERENCES tesauro_conceptos(id_concepto) ON DELETE RESTRICT,
    concepto_libre          TEXT NOT NULL
);

-- =====================================================================
-- Grafo de relaciones LOD — tras la v2, el 15% de las relaciones (47/324:
-- las que coinciden exactamente, fila por fila, con actividades.id_agente o
-- con una actividades_lugares de rol 'sede') se deriva automáticamente al
-- construir el grafo (ver scripts/etl/ingestion.py); esta tabla ya solo
-- contiene el 85% no derivable. La primera estimación (43%, por nombre de
-- predicado) resultó incorrecta al verificar fila por fila -- ver
-- MODELO_ENTIDAD_RELACION.md §4 y AUDITORIA_DATASET_2026-12-21.md §9.1.
-- =====================================================================
CREATE TABLE relaciones_grafo_lod (
    id_relacion         TEXT PRIMARY KEY,
    id_origen           TEXT NOT NULL,   -- FK polimórfica: PER_/ORG_/LOC_/CON_/ACT_
    predicado_cidoc     TEXT NOT NULL REFERENCES predicados_permitidos(predicado) ON DELETE RESTRICT,
    id_destino          TEXT NOT NULL,   -- FK polimórfica
    anio_edtf           TEXT,
    descripcion_semantica TEXT
);
CREATE INDEX idx_relaciones_origen  ON relaciones_grafo_lod(id_origen);
CREATE INDEX idx_relaciones_destino ON relaciones_grafo_lod(id_destino);

-- Nota: los índices idx_personas_orcid/idx_personas_wikidata/
-- idx_organizaciones_wiki/idx_lugares_wikidata de v1-v2 quedaron obsoletos
-- al salir orcid/wikidata_id/geonames_id a las tablas de autoridades de
-- arriba; los validadores de scripts/etl/validation.py operan sobre los
-- dicts ya reconstruidos por SQLiteReader, no sobre SQL directo, así que
-- no hace falta un índice equivalente (las UNIQUE de cada *_autoridades
-- ya indexan id_entidad+fuente_autoridad).
