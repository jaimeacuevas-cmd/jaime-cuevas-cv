# Changelog

Todos los cambios notables en este proyecto serán documentados en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/), y el versionado respeta [Semantic Versioning](https://semver.org/lang/es/).

---

## [1.20.0] - 2026-12-22

### Changed
- **Confirmado por el usuario, resto de las decisiones pendientes del contraste con su CV** (`CONTRASTE_CV_VS_BASE_DATOS.md`):
  - `EDU_0012`/`EDU_0013`: se quita el ID de lugar erróneo que quedaba en `distincion` (el CV no da el dato real para estos 2; quedan vacíos hasta que el usuario lo provea).
  - `CAR_0012` (PUDU. Cultural Data Lab): confirmado correcto por el usuario — el CV subido simplemente está desactualizado y no incluye su cargo más reciente. Sin cambios en la base.
  - **4 proyectos/exposiciones digitales enriquecidos con las cifras exactas del CV**, antes ausentes: `EXP_0001` (Episodio Monvoisin) gana "6 regiones de Chile" y la póliza de seguro ($1.273 millones CLP); `DIG_0009` (Callejera Madrid) gana 3.197 entidades lógicas, 1.170 enlaces Wikidata vía `skos:exactMatch`, la separación `P14_carried_out_by`/`P62_depicts` y la licencia CC BY 4.0; `DIG_0010` (Art Déco Santiago) gana Apache Jena Fuseki, WebAR y el detalle de las capas de accesibilidad (audiodescripción, paisajes sonoros, lectura fácil); `DIG_0011` (Mármoles y Bronces) gana el número de proyecto FONDECYT y la nota metodológica ("los datos son eventos de presencia y no rutas absolutas").
  - **`personas_roles.PER_0001` actualizado** al subtítulo del CV nuevo: "Historiador del Arte | Investigador en Humanidades Digitales | Gestor de Colecciones y Proyectos Patrimoniales" (reemplaza "Innovación Patrimonial & Arquitectura de datos | Historiador del Arte | Curador de Colecciones").
  - **`personas.perfil_profesional` (PER_0001) reemplazado** por los 2 primeros párrafos del perfil del CV nuevo (más extenso: menciona SPARQL, Apache Jena Fuseki, Omeka S, auditoría de sesgos coloniales/de género), en vez del resumen de 2 frases que tenía antes.

### Verified
- 67/67 tests, `scripts/build.py` con SHACL conforms + `ALL VALIDATIONS PASSED`. Visor SQLite regenerado.

---

## [1.19.0] - 2026-12-22

### Fixed
- **`EXP_0014` ("Desacatos: Serie de obras de Laura Rodig") era una exposición inventada**, confirmado por el propio usuario al contrastar la base contra su CV subido (`CONTRASTE_CV_VS_BASE_DATOS.md`, punto 2): nunca existió en el MAC en 2018 con Laura Rodig como artista destacada. Reemplazada por la exposición real: **"Desacatos. Prácticas artísticas femeninas (1835-1938)"** (MNBA, 2017, curada por Gloria Cortés Aliaga), en la que Jaime participó como Asistente de Investigación Curatorial y para la cual escribió el comentario de obra "La negra" (`PUB_0018`, ya existente). Se reutiliza el mismo ID (`EXP_0014`) para que `REL_287` (`PUB_0018 --P108_has_produced--> EXP_0014`) quede correcta sin tocarla. Se eliminó la fila de `actividades_agentes` que vinculaba a Laura Rodig (`PER_0038`) como artista de la exposición inventada.
- **`REL_314` corregida**: apuntaba a `EXP_DESACATOS`, un ID que nunca existió en ningún universo conocido (excluida en `data/reportes/relaciones_lod_invalidas.csv` desde `AUDITORIA_DATASET_2026-12-21.md §9.1`). Ahora apunta al `EXP_0014` corregido arriba; `relaciones_lod_invalidas.csv` queda vacío.
- **4 filas de `actividades_formacion.distincion` tenían guardado por error un ID de lugar (`LOC_00XX`) en vez de texto de distinción/mención** (bug encontrado al contrastar con el CV, punto 3 del documento de contraste). Corregidas 2 de las 4 con el dato real que el CV sí entrega: `EDU_0004` (Licenciatura en Artes, U. de Chile) → "Tesis evaluada con distinciones máximas (comisión integrada por Gloria Cortés Aliaga)"; `EDU_0006` (Diplomado Estudios Internacionales) → "216 horas cronológicas (8 créditos). Calificación final: 6,6". Las otras 2 (`EDU_0012`, `EDU_0013`) quedan pendientes: el CV subido no da ese dato.

### Changed
- **`PRJ_0015` dividida en 3 filas** (`PRJ_0015`, `PRJ_0015_N01`, `PRJ_0015_N02`, mismo patrón de sufijo `_N0X` ya usado en `PRJ_0008`): el título compuesto "Becas de Excelencia Académica (Beca Bicentenario | Equidad | PAE)" se separa en Beca Bicentenario (2008-2011), Beca de Equidad (2010) y Beca de Mantención PAE (2011), con años exactos tomados del CV del usuario.
- **`EDU_0015` dividida en 3 filas** (`EDU_0015`, `EDU_0015_N01`, `EDU_0015_N02`): el título compuesto "Patrimonio Cultural | Enfoque de Género | IDE Patrimonio" (SERPAT/BiblioRedes) se separa en los 3 cursos reales que el CV detalla por separado, cada uno con sus horas y calificación: *Introducción al Patrimonio Cultural* (30 hrs, 6,5), *Introducción al Enfoque de Género. Cátedra Indígena (SERPAT) v2* (16 hrs, 6,71), *Introducción a la IDE Patrimonio* (sin calificación registrada, e-learning).

### Verified
- 67/67 tests, `scripts/build.py` con SHACL conforms + `ALL VALIDATIONS PASSED`, `relaciones_lod_invalidas.csv` vacío, 0 violaciones de integridad referencial. Visor SQLite regenerado (28 tablas, 2404 filas, antes 2398).

---

## [1.18.0] - 2026-12-21

### Fixed
- **`period` siempre `None` en Education/Exhibition/Project (y nunca intentado en Media)**: defecto preexistente, ya documentado como tal en `AUDITORIA_DATASET_2026-12-21.md §11` desde la corrección de EDTF en `[1.6.0]`, pero recién evaluado a fondo ahora a pedido explícito del usuario ("revisa el defecto preexistente que indicas"). `_transform_education`/`_transform_exhibition`/`_transform_project` llamaban `normalize_period(row.get('periodo'))`, pero esas filas nunca traen la clave `'periodo'` — traen `periodo_inicio`/`periodo_fin` por separado (a diferencia de `_transform_position`, que sí usaba las columnas correctas desde el inicio). Resultado real, no solo teórico: **las 16 Education + 30 Exhibition + 21 Project del grafo mostraban "Temporalidad" vacía en la ficha de `index.html`**, pese a tener la fecha en la base. `_transform_media` directamente nunca intentaba extraer ningún dato temporal (27 filas también sin fecha visible).
- `scripts/etl/utils.py`: nueva función `normalize_period_range(inicio, fin)` — arma el dict `{'start','end','display'}` a partir de dos columnas EDTF ya separadas (distinto de `normalize_period()`, que sigue parseando una sola cadena combinada `'YYYY/YYYY'`, uso correcto para `personas.periodo_actividad`). Si `inicio`/`fin` son el mismo año, `end` se deja en `None` (evita mostrar `"2025/2025"` en vez de `"2025"`).
- `scripts/etl/transformation.py`: los 4 `_transform_*` afectados pasan a usar `normalize_period_range(row.get('periodo_inicio'), row.get('periodo_fin'))` (las columnas originales siguen disponibles en la fila reconstruida por `SQLiteReader`, vía el `**f` que ya incluye `periodo_inicio`/`periodo_fin` sin alias).
- `index.html`: `data.period` pasó de ser un string (nunca lo fue realmente, por el bug anterior) a ser siempre el dict `{start,end,display}` — la línea de "Temporalidad" en la ficha ahora lee `data.period.display`, no el objeto completo (que habría renderizado `[object Object]`).
- `tests/test_pipeline.py::test_education_exhibition_project_media_exponen_period_real` (regresión): confirma `period` no-`None` para un nodo de cada uno de los 4 tipos.

### Verified
- 67/67 tests, `scripts/build.py` con SHACL conforms + `ALL VALIDATIONS PASSED`. Confirmado en `data/graph_data.json`: 16/16 Education, 30/30 Exhibition, 21/21 Project y 27/27 Media ahora exponen `period` con `start` real.

---

## [1.17.0] - 2026-12-21

### Added
- **`tesauro_conceptos`: 36 nuevos `skos:Concept`** (`VOC_0022`-`VOC_0057`), promovidos de `eventos_geograficos_conceptos.concepto_libre` (238/248 filas, 96%, sin resolver contra el tesauro de 21 conceptos) por frecuencia (≥2 ocurrencias: `Descentralización` ×10, `Geografía digital` ×6, `Subalternidad` ×5...). `definicion_alcance`/`uri_aat_getty` se dejan vacíos a propósito (nunca inventados) hasta revisión de Jaime; la faceta asignada a cada uno es un juicio heurístico, no verificado. 98/238 filas de `eventos_geograficos_conceptos` quedan resueltas contra estos nuevos conceptos.
- `tests/test_esquema_sqlite.py::test_personas_no_tiene_rol_principal_ni_nacionalidad`, `tests/test_pipeline.py::test_ttl_emite_un_triple_schema_nationality_por_nacionalidad`.

### Changed
- **`personas_roles(id_agente, orden, rol)`** (nueva tabla): normaliza `rol_principal` (42/43 personas, 98%, con 2-4 roles concatenados con `|` -- defecto de 1FN no detectado por la auditoría original de `[1.4.0]`). `scripts/etl/ingestion.py::SQLiteReader` lo reconstruye con `' | '.join()` (mismo patrón que `escala_territorial`/`concepto_espacial`): `graph_data.json.role` no cambia de forma.
- **`personas_nacionalidades(id_agente, orden, nacionalidad)`** (nueva tabla): normaliza `nacionalidad` (8/43 personas, 19%, con doble nacionalidad), que además tenía un **defecto RDF real**: `scripts/etl/output_generator.py` exportaba el literal compuesto completo como un único triple `schema:nationality` (propiedad repetible en schema.org). Corregido: ahora un triple por nacionalidad.
- `db/schema.sql`: `personas` pierde las columnas `rol_principal` y `nacionalidad`.
- `data/csv/personas.csv`: pierde esas dos columnas; nuevos `data/csv/personas_roles.csv` (94 filas) y `data/csv/personas_nacionalidades.csv` (51 filas).
- `scripts/migrar_csv_a_sqlite.py`: añade las 4 tablas nuevas a `ORDEN_CARGA`/`COLUMNAS_NUMERICAS`.
- `scripts/generar_visor_db.py`/`productos/visor_base_jaime_cuevas.html`: regenerado para reflejar el esquema nuevo (roles y nacionalidades como badges separados en la ficha de Personas, en vez de un único campo con `|`).

Hallazgo de una revisión pedida explícitamente ("evalúa si quedan datos que sean necesarios de depurar, atomizar, enriquecer") tras completar el visor HTML -- ver `MODELO_ENTIDAD_RELACION.md §9` y `AUDITORIA_DATASET_2026-12-21.md §19` para el detalle completo, incluyendo qué se evaluó y se decidió no tocar todavía.

---

## [1.16.0] - 2026-12-21

### Added
- **`scripts/generar_visor_db.py` y `productos/visor_base_jaime_cuevas.html`**: explorador HTML autocontenido de `db/jaime_cuevas.db`, adaptado del mismo patrón ya usado en el proyecto hermano `coleccion_maturana` (`scripts/generar_visor_db.py`). Es offline (sin servidor ni dependencias, abre con doble clic), de solo lectura, con 4 pestañas: (1) Resumen con 8 KPIs y 4 paneles de cobertura/distribución (actividades, estado de verificación de autoridades externas, personas por `tipo_agente`, actividades por `tipo_actividad`); (2) Fichas relacionales navegables para Personas, Organizaciones, Lugares y Actividades, con joins resueltos (FK→etiqueta legible, botones de salto cruzado) y bloque de extensión específica por tipo de actividad (`actividades_formacion`/`_publicacion`/`_exposicion`/`_medio`/`_portafolio`); (3) Explorador SQLite genérico tabla-por-tabla (orden, filtro, búsqueda), organizado en los 5 bloques temáticos del esquema; (4) 8 consultas analíticas predefinidas (autoridades sin verificar/descartadas, actividades sin organización/sin lugar, lugares sin coordenadas, organizaciones sin lugar propio -- reproduce en vivo el 9/44 de `MODELO_ENTIDAD_RELACION.md §5` --, conceptos del tesauro sin alt_labels, relaciones LOD por predicado).
- `cargar_db()` es genérica (introspección PRAGMA `table_info`/`foreign_key_list`, sin asumir nombres de tabla) y se reutilizó casi sin cambios del script de Maturana; el resto (bloques, entidades con ficha, badges, KPIs, consultas) se reescribió para el esquema propio de este proyecto, que no tiene vistas SQL ni disparadores (a diferencia de Maturana).
- No se integra en `scripts/build.py`: es una herramienta de revisión paralela, de ejecución manual (`python3 -I scripts/generar_visor_db.py`), sin efecto sobre el pipeline, el TTL ni `graph_data.json`.

---

## [1.15.0] - 2026-12-21

### Added
- **Declaración formal de TBox externa en el TTL** (`scripts/etl/output_generator.py::generate_turtle`): a raíz de revisar si el dataset tiene ABox/TBox "como en la bibliografía de la UB de Miquel Centelles" (curso "Trabajo con Datos: Bases de Datos y Web Semántico", Màster en Humanitats Digitals), se confirmó que `jaime_knowledge_graph.ttl` es ABox puro — 0 `owl:Class`/`owl:ObjectProperty`/`owl:DatatypeProperty` propios, todo instancias tipadas con clases/propiedades de ontologías externas — pero no declaraba en RDF, solo en `MODELO_ENTIDAD_RELACION.md §3`, cuáles. Se añade `jc: a owl:Ontology` con un `owl:imports` por cada ontología externa realmente usada como clase/propiedad en el dataset (CIDOC-CRM, CRMgeo, CRMdig, PROV-O, SKOS, schema.org, dc, bibo, org, dcat, geo/wgs84 — se excluye `xsd:`, solo tipos de datos). No se crea ninguna clase o propiedad propia del proyecto: es, deliberadamente, solo la lista de qué TBox se importa, no una TBox nueva.
- `tests/test_pipeline.py::test_ttl_declara_owl_imports_de_la_tbox_externa`.
- Nota sobre fuentes: el material de Centelles consultado (`TAD_2526_OWL_1`, `TAD_2526_OWL_2_1`, `TAD_2526_reglesVinculacio-Part1`, en `bibliografia_central`) está hoy catalogado con estado `sin_ficha` (texto extraído, sin citas verificadas por locus de página) y **no está declarado** en `data/fuentes_del_proyecto.csv` de este proyecto — por el protocolo transversal de la biblioteca, no se cita formalmente en `BIBLIOGRAFIA_FUNDAMENTOS.md` hasta que se declare localmente. Esta entrada documenta solo el cambio en el TTL, que no depende de esa cita formal.

---

## [1.14.0] - 2026-12-21

### Fixed
- **Grafo interactivo descentrado al cargar la página** (`index.html::resetToCoreGraph`): el anillo de los 8 nodos de categoría (Posiciones, Organizaciones, Formación, etc.) se fijaba (`fx`/`fy`) en coordenadas relativas al origen `(0,0)` del sistema de D3 en vez del centro real del viewport — como estos nodos van fijos, `d3.forceCenter(width/2, height/2)` (que solo mueve nodos libres) no podía compensarlo, y el usuario veía el grafo desplazado hacia la esquina superior-izquierda, con la mayoría del lienzo vacío. Corregido sumando `centerX`/`centerY` (calculados del contenedor, mismo patrón ya usado en `setGraphLayout('radial')`) a cada posición del anillo, y fijando también `PER_0001` en el centro desde el primer render. Verificado con Playwright antes/después: nodos en rango `x: -141..3547` (muy fuera del viewport 802×597) pasaron a `x: 201..601`, perfectamente centrados en torno a `(401, 298.5)`.
- **Falso positivo en `scripts/validate_data_sync.py::extract_bundled_data_from_html`**: el chequeo `[0b]` de `build.py` reportaba `❌ Error parsing bundled data from HTML` en todo build, aunque el HTML servido era JavaScript válido y el navegador lo ejecutaba sin error. Causa: el parser trataba `window.BUNDLED_DATA = { graph: <JSON>, geo: <JSON>, ttl: \`...\` }` como un único bloque JSON con una regex que convierte `clave:` en `"clave":` — pero el campo `ttl` es un *template literal* de JavaScript (no JSON) que contiene el texto Turtle completo, con `:` en casi cada línea (`crm: <http://...>`), lo que corrompía el resultado. Reescrito para parsear cada campo según su formato real: `graph`/`geo` con `json.JSONDecoder().raw_decode()` (ignora lo que venga después del objeto JSON), y `ttl` con un escaneo izquierda-a-derecha que invierte el escape exacto que aplica `build.py` (`\\`→`\`, `` \` ``→`` ` ``, `\${`→`${`). Verificado que el TTL extraído coincide byte a byte con `dist/data/jaime_knowledge_graph.ttl`.

---

## [1.13.0] - 2026-12-21

### Documented
- **Base teórica de los vocabularios `CHECK` cerrados** (`BIBLIOGRAFIA_FUNDAMENTOS.md §3` ítem 9), siguiendo a Hjørland (2013) (`bibliografia_central/fichas_base/65b20b734ff0_...`, ficha sellada, 18 citas verificadas): "a classification tends to reveal the theoretical outlook of its creator". Sin cambio de esquema ni de datos — es documentación, no comportamiento. Nueva sección `MODELO_ENTIDAD_RELACION.md §7` con el criterio real de `tipo_agente` (marca el género gramatical explícitamente en el propio valor, alineado con la perspectiva de género que `README.md` declara), `fuente_autoridad`/`estado_verificacion` (nunca da por válido un identificador sin verificación activa — "nunca en silencio") y `tipos_actividad` (hereda las categorías del paradigma académico-museístico occidental, sin universalizarlas). Comentarios equivalentes añadidos junto a cada `CHECK` en `db/schema.sql`.

---

## [1.12.0] - 2026-12-21

### Added
- **`cidoc_class` en cada nodo de `data/graph_data.json`** (`BIBLIOGRAFIA_FUNDAMENTOS.md §3` ítem 8). Revisado tras el ítem 7, se constató que `jaime_knowledge_graph.ttl` ya nombraba las clases CIDOC-CRM desde antes de esta sesión (`CIDOC_ENTITY_CLASSES`); la brecha real estaba en `graph_data.json`, que solo exponía el tipo de nodo propio del proyecto (`"type": "Agent"`, etc.) sin la clase CIDOC-CRM/SKOS oficial. `scripts/etl/output_generator.py::_con_clase_cidoc` añade ahora `cidoc_class` a cada nodo reutilizando el mismo `CIDOC_ENTITY_CLASSES` ya usado por el TTL, sin tocar `type` (usado extensamente por el frontend para su lógica visual).
- `tests/test_pipeline.py::test_graph_json_nombra_clase_cidoc_explicita` (regresión: ningún nodo real cae en el fallback `rdf:Resource`).

---

## [1.11.0] - 2026-12-21

### Fixed — Auditoría completa del cruce CIDOC-CRM contra la especificación primaria (`BIBLIOGRAFIA_FUNDAMENTOS.md §3` ítem 7)
Se descargó el PDF oficial de CIDOC-CRM v7.1.3 (hash SHA-256 idéntico al ya sellado en `bibliografia_central/fichas_base/412af0e76420_cidoc_crm_version_7_1_3.md`), se extrajo su texto completo (234 páginas) y se verificó, mediante un extractor propio de bloques de definición (240 encontrados), cada clase/propiedad del cruce de `MODELO_ENTIDAD_RELACION.md §3`, no solo las 14 citas ya selladas. Se encontraron y corrigieron tres usos reales de predicados inexistentes o deprecados, **activos en el pipeline** (generaban triples reales en el TTL publicado, no solo en la tabla documental):
- **`crm:P87_is_identified_by`** (dos usos: `Organización→Lugar` en `_transform_location`, y `Formación/Medio→Organización` en `_generate_implicit_links`): P87 está **deprecada** desde una versión anterior de CIDOC-CRM (el Apéndice de propiedades deprecadas de la propia especificación indica "use `P1 is identified by`" / "use `P168i defines place`" en su lugar) y nunca significó lo que aquí se usaba para expresar. Corregido a `crm:P74_has_current_or_former_residence` (`Organización→Lugar`) y a `crm:P11_had_participant` (`Formación/Medio→Organización`).
- **`crm:P61_occurred_at`** (`Medio/Congreso→Organización`): **no existe en absoluto** en CIDOC-CRM v7.1.3, ni activa ni deprecada. Corregido a `crm:P11_had_participant`.
- **`crm:P355_is_area_of`** (1 fila de `relaciones_grafo_lod`, `ORG_0043→ORG_0013`): tampoco existe en CIDOC-CRM, que no modela jerarquías internas de una organización. Corregido a `org:subOrganizationOf` (W3C Organization Ontology, dominio/rango `org:Organization`, verificado en vivo contra `https://www.w3.org/ns/org#`), nuevo namespace `org:` añadido al TTL.
- `data/csv/predicados_permitidos.csv`: P87/P61/P355 retirados del vocabulario cerrado; `org:subOrganizationOf` añadido.
- `scripts/etl/output_generator.py`: nuevo prefijo `org: http://www.w3.org/ns/org#`.
- `tests/test_pipeline.py`: 4 tests nuevos de regresión (`test_no_usa_predicados_cidoc_inexistentes_o_deprecados`, `test_org_loc_usa_p74_residencia`, `test_media_y_formacion_usan_p11_con_organizacion`, `test_ttl_declara_prefijo_org_para_suborganizationof`).

### Documented (sin corrección de datos — ver nota en `MODELO_ENTIDAD_RELACION.md §3`)
- `actividades.titulo → P102_has_title` (fila del crosswalk, nunca implementado en el TTL): P102 tiene dominio real `E71_Human-Made_Thing`; `actividades` es `E7_Activity`, rama jerárquica distinta. Corregida la nota del crosswalk; no hay hoy una propiedad CIDOC-CRM de una sola pieza para "título de una actividad" que la reemplace limpiamente.
- `P108_has_produced` (43 filas, dominio/rango real `E12_Production`→`E24_Physical_Human-Made_Thing`, hallazgo de una versión anterior): se mantiene sin corregir, documentado por qué (sin alternativa de una sola propiedad CRM para "actividad produjo actividad/obra" en general).
- Confirmados sin discrepancia contra el texto completo de la especificación: `P1_is_identified_by`, `P2_has_type`, `P4_has_time-span` (dominio real `E2_Temporal_Entity`, heredado por `E7_Activity`), `P7_took_place_at`, `P9_consists_of`, `P11_had_participant`, `P14_carried_out_by`/`P14i_performed`, `P67_refers_to`, `P129_is_about`/`P129i`, `P74_has_current_or_former_residence`.

---

## [1.10.0] - 2026-12-21

### Added
- **PROV-O como triples RDF reales en el TTL exportado** (`BIBLIOGRAFIA_FUNDAMENTOS.md §3` ítem 6), verificado contra la ficha sellada `bibliografia_central/fichas_base/6b96671ab84f_W3C_PROV_O_2013.md` (8 citas) y, para las propiedades sin cita literal (`endedAtTime`, `used`, `wasAssociatedWith`, `wasGeneratedBy`, `SoftwareAgent`), contra el vocabulario oficial en vivo `https://www.w3.org/ns/prov-o#`, confirmando dominio/rango exacto antes de usarlas. Por cada fila de `personas_autoridades`/`organizaciones_autoridades`/`lugares_autoridades` con `fecha_consulta_edtf` (18 hoy) se exporta una `prov:Activity` (`prov:endedAtTime`, `prov:used` → entidad local, `prov:wasAssociatedWith` → `jc:AgenteVerificacionAutomatizada`, único `prov:Agent`/`prov:SoftwareAgent` declarado). Solo las filas `verificado` (2/18) declaran además el identificador externo como `prov:Entity` con `prov:wasGeneratedBy` apuntando a esa actividad — las `descartado` (16/18) solo generan la actividad, ya que su identificador no se exporta en ningún otro triple del grafo.
- `scripts/etl/ingestion.py::SQLiteReader.read_verificaciones_autoridades()` (nuevo método público, UNION de las 3 tablas de autoridades filtrando por `fecha_consulta_edtf` no vacía, incluidas las `descartado` a diferencia de `_autoridades()`).
- `scripts/etl/output_generator.py::_verificaciones_autoridades_to_turtle` (nuevo método) y nuevo parámetro opcional `verificaciones_autoridades` en `generate_turtle()`; `scripts/build.py` pasa `reader.read_verificaciones_autoridades()` en la llamada.
- `tests/test_pipeline.py::test_read_verificaciones_autoridades_trae_solo_filas_con_fecha` y `::test_ttl_formaliza_provo_para_verificaciones_de_autoridad` (regresión).

### Known issues (documentadas, no resueltas en esta versión)
- **`geonames_id` nunca llega al nodo `Location` ni al TTL** — a diferencia de `wikidata`, `_transform_location` nunca lo lee de `lugares_autoridades`. No bloqueó este trabajo (ninguna fila de fuente `geonames` tiene `fecha_consulta_edtf` todavía, así que no habría generado ningún triple PROV-O de todos modos), pero queda anotado para una futura pasada.
- **El `prov:Agent` usado para toda verificación es uno solo, fijo** (`jc:AgenteVerificacionAutomatizada`): correcto hoy porque el 100% de las 18 filas con fecha citan "agente IA" en `observaciones`, pero dejará de serlo si en el futuro se registra una verificación manual con su propia fecha — no hay hoy ningún dato que lo exija, documentado en el código.

---

## [1.9.0] - 2026-12-21

### Added
- **CRMdig para `DigitalHeritage`/`actividades_portafolio`** (`BIBLIOGRAFIA_FUNDAMENTOS.md §3` ítem 4), verificado contra la especificación primaria oficial vigente (CRMdig v5.0, octubre 2025, aprobada por CIDOC CRM-SIG, `cidoc-crm.org/crmdig`) descargada y leída directamente, ya que no existía ficha sellada en `bibliografia_central` ni extracción mecánica en `coleccion_maturana` para esta extensión (a diferencia de CRMgeo). Cada `DigitalHeritage` se tipa ahora también como `crmdig:D1_Digital_Object`. Alcance deliberadamente mínimo: solo se nombra la clase, no se modela la cadena de producción/digitalización (`D2_Digitization_Process`, `D7_Digital_Machine_Event`) — esos eventos son para digitalizar un objeto físico preexistente, no aplican a un portafolio nacido digital, y el costo de modelarlos ya se había descartado como desproporcionado en la propia propuesta.

### Fixed (hallazgo incidental, no pedido, descubierto al implementar CRMdig)
- **`DigitalHeritage` no tenía ninguna rama de propiedades propia en el TTL** (`scripts/etl/output_generator.py`): ni siquiera `url` llegaba a exportarse. Añadida `_digitalheritage_to_turtle_properties`.
- **`url` de `DigitalHeritage` leía la columna equivocada**: `institucion_o_url` (texto libre de institución, casi siempre vacío) en vez de `url_plataforma_web` (la URL pública real del proyecto) — el botón "visitar" nunca aparecía para ninguna ficha de Patrimonio Digital en el sitio publicado. Corregido en `scripts/etl/transformation.py::_transform_digitalheritage`.
- **Las dos columnas propias de `actividades_portafolio` (`repo_o_sparql_url`, `texto_alternativo_wcag`) nunca llegaban al grafo**, pese a estar correctamente disponibles desde la ingesta (el `LEFT JOIN` con la tabla de extensión ya las traía) — `_transform_digitalheritage` simplemente no las leía. Ahora se exponen como `repo_url`/`accessibility_text` en el nodo y como `rdfs:seeAlso`/`schema:accessibilitySummary` en el TTL (ambas propiedades verificadas contra su especificación primaria: RDFS para `seeAlso`, sin dominio/rango que restrinja su uso; schema.org para `accessibilitySummary`). Se prefirió `rdfs:seeAlso` a `dcat:accessURL` para el repositorio/endpoint porque `dcat:accessURL` tiene `rdfs:domain dcat:Distribution` (verificado contra `https://www.w3.org/ns/dcat`) y el nodo no está modelado como una `dcat:Distribution` propia.
- **`normalize_url()` corrompía el marcador `'[Por determinar]'`** (4 filas de `actividades_portafolio`) en la URL inválida `https://[Por determinar]` — añadido a la misma lista de marcadores de pendiente que ya trataba `'[N/A]'`.
- `tests/test_pipeline.py::test_digitalheritage_expone_url_real_y_crmdig` y `::test_ttl_formaliza_crmdig_para_digitalheritage` (regresión).

---

## [1.8.0] - 2026-12-21

### Added
- **CRMgeo para `Location`/`lugares`** (`BIBLIOGRAFIA_FUNDAMENTOS.md §3` ítem 3), verificado contra la ficha sellada de CRMgeo v2.0.1 (`bibliografia_central/fichas_base/132e0b7ed904_CRMgeo_v2_0_1.md`), no solo mencionado de forma genérica: cada `Location` con coordenadas se exporta ahora también como `crmgeo:SP6_Declarative_Place` y `geo:Point` (cita `CB_132e0b7e_a4458691`), enlazada a una única instancia compartida `jc:SRS_EPSG_4326 a crmgeo:SP4_Spatial_Coordinate_Reference_System` vía `crmgeo:Q9_place_is_expressed_in_terms_of`. El `Location` que no tiene coordenadas (1/65, `LOC_0058`) no gana ningún triple CRMgeo. Deliberadamente fuera de alcance: no se modela la distinción CRMgeo entre lugar fenoménico (`SP2`) y lugar declarativo (`SP6`) como dos nodos separados — el dataset solo trae un único par lat/long por lugar, sin un segundo registro independiente que justifique separarlos; `cartografia.geojson` no se tocó, la formalización se hizo en el TTL.
- `scripts/etl/output_generator.py::_spatial_reference_system_to_turtle` (nuevo método) y `tests/test_pipeline.py::test_ttl_formaliza_crmgeo_para_lugares_con_coordenadas` (regresión: cada `Location` con coordenadas tiene los triples CRMgeo esperados, ninguno sin coordenadas los tiene).

---

## [1.7.0] - 2026-12-21

A partir de la evaluación propuesta en `[1.6.0]`, se empieza a implementar: UNE-ISO 25964-1 para el tesauro y SHACL para el TTL exportado (`BIBLIOGRAFIA_FUNDAMENTOS.md §3`, ítems 2 y 5). Se añade además un ítem nuevo a la propuesta (auditoría detallada del cruce CIDOC-CRM) y se documentan dos bugs preexistentes, no pedidos, hallados como efecto colateral de validar el TTL por primera vez con una librería RDF real.

### Added
- **UNE-ISO 25964-1 para `tesauro_conceptos`** (`BIBLIOGRAFIA_FUNDAMENTOS.md §3` ítem 2, implementado parcialmente): `tesauro_conceptos.esquema_clasificacion` (TEXT libre, sin tabla propia — el mismo antipatrón "columna libre sin FK" ya corregido antes para otros campos) se reemplaza por `tesauro_facetas` (21 facetas, `data/csv/tesauro_facetas.csv`) con FK `tesauro_conceptos.id_faceta`. Se añade `tesauro_conceptos_relaciones(id_concepto, tipo_relacion CHECK IN ('jerarquica','asociativa'), id_concepto_relacionado)` — tabla creada lista para usarse pero **deliberadamente vacía** (0 filas): no hay en el dataset ninguna indicación de qué conceptos se relacionan jerárquica o asociativamente entre sí, y poblarla sería inventar datos ("nunca adivinado"). La relación de equivalencia de UNE-ISO 25964-1 ya estaba cubierta por `tesauro_conceptos_alt_labels` (skos:altLabel). En el TTL: cada faceta se declara como `skos:ConceptScheme` con `skos:prefLabel`, cada `Concept` gana `skos:inScheme` y `skos:altLabel`.
- **`data/shapes.ttl`** (nuevo): shapes SHACL (`jcs:EntidadConLabelShape`, `jcs:ConceptoConFacetaShape`, `jcs:FacetaConPrefLabelShape`) que validan que toda entidad CIDOC/SKOS tenga `rdfs:label`, que todo `skos:Concept` tenga exactamente un `skos:inScheme` de clase `skos:ConceptScheme`, y que toda faceta tenga `skos:prefLabel`. Deja fuera de alcance, explícitamente, la validación del vocabulario de predicados y de coordenadas geográficas ("queda para una pasada posterior").
- **`scripts/build.py` STAGE 6b**: nueva etapa automatizada que parsea el TTL recién generado con `rdflib` (válido como Turtle) y lo valida contra `data/shapes.ttl` con `pyshacl.validate(inference='none')`; si no conforma, el build falla. `data/shapes.ttl` se copia también a `dist/data/`.
- **`tests/test_pipeline.py::test_ttl_exportado_conforma_con_shacl_shapes`**: regresión de la validación SHACL (más allá de "es Turtle válido" — exige conformidad estructural real).
- `requirements.txt`: `pyshacl>=0.25.0` (junto a `rdflib>=6.0.0`, que ya estaba declarado pero nunca se había instalado ni usado hasta esta versión).
- **`BIBLIOGRAFIA_FUNDAMENTOS.md §3` ítem nuevo (auditar el cruce CIDOC-CRM en detalle)**: a pedido explícito del usuario ("no lo hemos revisado en detalle"), se añade a la propuesta un ítem para verificar `MODELO_ENTIDAD_RELACION.md §3` contra la especificación primaria de CIDOC-CRM, no solo contra conocimiento general. No se ejecuta la auditoría completa en esta versión (solo UNE-ISO 25964-1 y SHACL se empezaron a implementar), pero el primer spot-check ya encontró un hallazgo real (ver Known issues).

### Fixed (regresiones preexistentes, no pedidas, descubiertas al validar el TTL)
- **`Concept.alt_terms` siempre `None` desde `[1.4.0]`**: al mover `tesauro_conceptos.terminos_alternativos` a su propia tabla (`tesauro_conceptos_alt_labels`), `SQLiteReader` nunca se actualizó para reconstruirlo en el join de salida — mismo patrón de bug que el de `*_autoridades` corregido antes, pero esta instancia nunca se había detectado. `scripts/etl/ingestion.py::SQLiteReader._conceptos()` (nuevo método) lo reconstruye.
- **Prefijo `dcat:` nunca declarado en el TTL exportado**: `predicados_permitidos.csv` incluye `dcat:produces` (1 link: `PRJ_0008 dcat:produces DIG_0016`), pero `scripts/etl/output_generator.py::generate_turtle()` nunca emitía `@prefix dcat:` — Turtle inválido, nunca detectado porque nada había parseado el TTL con una librería RDF real antes de esta sesión.
- **`nombre_libre` de `actividades_agentes` usado como si fuera un `id_agente` real al generar enlaces implícitos Artistas/Co-curadores→Exposición**: cuando no hay FK (valores de respaldo en texto libre como `"[Varios]"`, `"53 Artistas emergentes UCH"`), el código trataba cada token separado por `|` como un ID de nodo, generando un link con `source: "[Varios]"` — que en el TTL se exporta como `jc:[Varios]`, **sintaxis Turtle inválida** (los corchetes no son válidos en un PNAME), rompiendo el parseo del archivo completo. Corregido filtrando a tokens que empiezan con `'PER_'` (mismo criterio ya usado para `loc_origen_id.startswith('LOC_')`). Afectaba exactamente 3 filas (`EXP_0004`, `EXP_0008`, `EXP_0012`); el conteo de links del grafo completo bajó de 878 a 875, verificado que coincide exactamente.

### Known issues (documentadas, no resueltas en esta versión)
- **`crm:P108_has_produced` usado más ampliamente de lo que define la especificación primaria**: 43 filas de `relaciones_grafo_lod` usan este predicado para `actividad→actividad` genérica (p. ej. `PRJ_0008→PUB_0001`), pero la ficha sellada de CIDOC-CRM v7.1.3 (`fichas_base/412af0e76420_cidoc_crm_version_7_1_3.md`, cita `CB_412af0e7_b27ad5cf`) define su dominio/rango como `E12_Production → E24_Physical_Human-Made_Thing`, más estrecho. No corregido: la ficha sellada solo cubre 14 citas verificadas, no la especificación completa (234 páginas), así que una auditoría completa del resto del cruce necesita una ficha ampliada o una lectura general explícitamente marcada como no verificada. Documentado en `MODELO_ENTIDAD_RELACION.md §3` y `BIBLIOGRAFIA_FUNDAMENTOS.md §3`.

---

## [1.6.0] - 2026-12-21

### Fixed
- **Incumplimiento de EDTF en campos de periodo** (`AUDITORIA_DATASET_2026-12-21.md §11`, hallazgo al revisar qué más indicaba la bibliografía ya adoptada — ficha sellada LOC EDTF 2019, `fichas_base/37411c18f3fd_LOC_EDTF_2019.md`): `personas.periodo_actividad` (28/43 filas) y `relaciones_grafo_lod.anio_edtf` (17/115 valores distintos) usaban un guion simple como separador de rango (`'1794-1870'`, `'2017-2025'`), que no es sintaxis EDTF — se convirtieron a notación EDTF Level 0/1 real: `/` como separador de intervalo (`'1794/1870'`) y `..` como extremo abierto (`'1989/..'`, reemplazando `'1989-presente'`). `scripts/etl/utils.py::normalize_period()` se actualizó para parsear `/`/`..` en vez de `-`/`presente`.
- **7 filas de `actividades.csv` con un rango de años completo cargado en `periodo_inicio` y `periodo_fin` vacío** (`PUB_0017`, `PRJ_0008`, `PRJ_0008_N01`–`_N04`, `PRJ_0015`): se dividieron en las dos columnas que el esquema ya provee para esto (p. ej. `PUB_0017`: `periodo_inicio='2014'`, `periodo_fin='2017'`), en vez de solo reformatear el separador — confirmado sin efecto visible en el grafo exportado (`_transform_publication` ya dividía `ano` defensivamente por `-`, que pasa a ser un no-op; `_transform_project` nunca lee `ano_adjudicacion`).
- **5 filas de `data/fuentes_del_proyecto.csv` con una coma sin entrecomillar** dentro de `aplicacion_propuesta_en_jaime_cuevas_cv` (PROV-O, Linked Art "Objects - Aboutness", Centelles & Ferran 2024, Hjørland 2013, "El modelo relacional"), que rompían la alineación de columnas bajo `csv.DictReader` — entrecomilladas (y escapada la comilla interna de una de ellas, que citaba literalmente `"palabras_clave"`).
- **`estado_ficha_base` desactualizado para la fila de EDTF** en el mismo archivo: decía `sin ficha base (solo catalogado)` pese a que su ficha ya existe y está sellada (verificado contra `bibliografia_central/fichas_base/` por hash SHA-256, no contra el CSV, que es el dato derivado) — corregido a `sellada (fichas_base/37411c18f3fd_LOC_EDTF_2019.md)`.

### Added
- 5 tests de regresión: `tests/test_esquema_sqlite.py::test_periodos_no_usan_guion_crudo_como_separador_de_rango` (sin guiones crudos en `personas`/`relaciones_grafo_lod`/`actividades`), `tests/test_pipeline.py::test_periodo_actividad_edtf_se_parsea_correctamente` y `::test_actividades_periodo_dividido_no_queda_como_rango_crudo` (extremo a extremo, grafo final), `tests/test_fuentes_del_proyecto.py` (nuevo archivo: alineación de columnas y valores válidos de `estado_ficha_base` — sin cobertura previa, ya que este CSV no se ingiere en SQLite).

### Known issues (documentadas, no resueltas en esta versión)
- **`normalize_period(row.get('periodo'))` en `_transform_education`/`_transform_position`/`_transform_exhibition`/`_transform_project` siempre devuelve `None`**: esas filas traen `periodo_inicio`/`periodo_fin` por separado, nunca una clave `'periodo'`. Defecto preexistente, independiente del formato EDTF — fuera del alcance de "corrige el EDTF", no corregido aquí.

### Evaluación (sin implementar)
- **`BIBLIOGRAFIA_FUNDAMENTOS.md §3` reescrita** con una evaluación priorizada y razonada ("por qué", no solo "qué") de qué integrar a continuación en la estructura de la base, a partir de la bibliografía ya revisada: UNE-ISO 25964-1 para `tesauro_conceptos.esquema_clasificacion` (reemplaza la recomendación anterior, más vaga, de "SKOS real"), formalización de CRMgeo para `lugares`/`cartografia.geojson` (clases concretas: `wgs84:Point`/`SP6_Declarative_Place`/`SP4`), CRMdig para `actividades_portafolio` (candidato nuevo, no mencionado antes), SHACL para validar el TTL exportado (hueco nuevo: la validación actual solo cubre los diccionarios Python previos a exportar), PROV-O como triples RDF reales (no solo terminología relacional), CIDOC-CRM nombrado explícitamente en el TTL, y documentar la base teórica de los vocabularios `CHECK` cerrados (Hjørland 2013). Ningún ítem de esta lista se implementó en esta versión: es una propuesta para decidir con el usuario cuál abordar primero.

---

## [1.5.0] - 2026-12-21

### Added
- **Tablas de autoridades externas** `personas_autoridades`, `organizaciones_autoridades`, `lugares_autoridades` (`db/schema.sql`), adaptando el patrón `*_autoridades` de `coleccion_maturana` (ver `DIAGNOSTICO_COMPARATIVO_COLECCION_MATURANA.md`). Reemplazan las columnas directas `personas.wikidata_id`/`orcid`, `organizaciones.wikidata_id`, `lugares.wikidata_id`/`geonames_id`. Cada fila declara un `estado_verificacion` (`verificado`/`sin_verificar`/`descartado`) — nunca se asume verificado por omisión. Un índice único parcial (`ux_*_autoridades_vigente`, `WHERE estado_verificacion <> 'descartado'`) garantiza como máximo un identificador *vigente* por entidad+fuente, mientras permite conservar identificadores *descartados* como registro histórico (nunca se borran, siguiendo el principio ya establecido "nunca en silencio").
- `scripts/etl/ingestion.py::SQLiteReader`: helpers `_autoridades()` e `_identificadores_por_persona()` reconstruyen `orcid`/`wikidata_id`/`geonames_id` (excluyendo filas `descartado`) y los 5 campos de `personas_identificadores` (`linkedin_url`/`academia_edu_url`/`google_scholar_url`/`arteinformado_url`/`github_url`) en `read_all_sheets()`, para que el grafo final siga mostrándolos sin que el pipeline conozca el detalle de las nuevas tablas. `arteinformado_url` se expone además, por primera vez, en `scripts/etl/transformation.py::_transform_agent` (`urls.arteinformado`) — nunca se había conectado desde la normalización `personas_identificadores` de `[1.4.0]`.
- 5 tests nuevos (`tests/test_esquema_sqlite.py`, `tests/test_pipeline.py`): ausencia de las columnas migradas, vocabulario válido y ausencia de duplicados vigentes en las tablas de autoridades, el reemplazo `Q1138865`→`Q775376` a nivel de esquema, y un test de regresión de extremo a extremo (`test_autoridades_externas_e_identificadores_llegan_al_grafo`) que confirma que `orcid`/`wikidata`/URLs de `PER_0001` y el wikidata corregido de `ORG_0002`/`LOC_0001` llegan al grafo final.
- `AUDITORIA_DATASET_2026-12-21.md §10`/`§10.1`: documenta el hallazgo completo (ver "Fixed" abajo) y la limitación de la verificación por *rate limiting* de la API de Wikidata.
- **`scripts/verificar_autoridades_wikidata.py`** (segunda ronda, misma tarde): descarga en lotes pequeños (6 QID/ejecución, una sola petición HTTP por lote vía `wbgetentities`) la evidencia de Wikidata (label/descripción/P31) para cada fila `sin_verificar`, a un reporte (`data/reportes/wikidata_evidencia_pendientes.csv`) — nunca decide por sí solo si un QID es correcto ("nunca adivinado"). Una tarea programada cada 2 horas lo ejecuta y aplica los casos con evidencia clara, siguiendo la práctica de "control de calidad iterativo, consultas repetidas tras cada lote" de Centelles & Ferran-Ferrer (2025) — ver `BIBLIOGRAFIA_FUNDAMENTOS.md §2.4` y `MODELO_ENTIDAD_RELACION.md §6.2`.
- **Contraste metodológico con la bibliografía ya adoptada por el proyecto** (`MODELO_ENTIDAD_RELACION.md §6.1`, señalado por el usuario): `estado_verificacion` se valida contra el modelo de `rank` nativo de Wikidata (preferred/normal/deprecated, Centelles & Ferran-Ferrer 2025) y contra W3C PROV-O (`prov:Entity`/`prov:Activity`/`prov:Agent`, ficha sellada en `bibliografia_central`); `observaciones` ahora nombra explícitamente el agente verificador (IA, no humano) en cada fila `verificado`/`descartado`, cerrando ese hueco de PROV-O. Se decide explícitamente no usar CRMinf aquí (modela atribución de obras, no control de autoridad de identificadores externos — son preguntas distintas).

### Fixed
- **Wikidata QID corregido, verificado en vivo contra la API pública** (mismo tratamiento que `Q5918342` en `[1.3.0]` §8.1): `ORG_0002` (Museo Nacional de Bellas Artes) y `LOC_0001` (su sede) tenían `wikidata_id = Q1138865`, que resultó ser "Cranes", una banda musical — sin relación con la institución. Reemplazado por `Q775376` ("Museo Nacional de Bellas Artes"), verificado en vivo y cruzado contra el registro ya verificado de la misma institución en `coleccion_maturana/data/3fn/organizaciones_autoridades.csv` (`ORG_0000001`).
- **2 pares de QIDs duplicados en `lugares.wikidata_id`, detectados al auditar duplicados antes de migrar a la nueva tabla**, también verificados en vivo y también erróneos, sin reemplazo verificable: `Q232438` (`LOC_0003`/`LOC_0048`) es "unión gap" (término de biología celular); `Q2931448` (`LOC_0022`/`LOC_0030`) es "CHMP-FM" (estación de radio de Montreal). Descartados, marcados `pendiente de revisión humana` — no se inventó un reemplazo sin evidencia.
- **Regresión propia, introducida y corregida dentro de esta misma versión**: al quitar las columnas `wikidata_id`/`orcid`/`geonames_id` del esquema, `SQLiteReader.read_all_sheets()` no se había actualizado para reconstruirlas — el grafo final habría perdido estos campos en silencio. Detectado antes de cerrar la tarea (no llegó a publicarse) y corregido en el mismo cambio; ver el test de regresión arriba.
- **2 QID más, erróneos, encontrados en una segunda ronda la misma tarde** (ver `AUDITORIA_DATASET_2026-12-21.md §10.1`): `Q3329153` en `ORG_0001`/`LOC_0002` (Museo de Arte Contemporáneo y su sede) es en realidad un museo francés en Lectoure; `Q328` en `ORG_0017` (Wikimedia Argentina) es la English Wikipedia. Ambos descartados sin reemplazo verificado todavía.
- **3 reutilizaciones de QIDs ya confirmados como erróneos, no detectadas por el primer chequeo de duplicados** (que solo comparó dentro de `lugares`, nunca contra `organizaciones`): `Q232438` también en `ORG_0003`; `Q2931448` también en `ORG_0025`; `Q3329153` también en `LOC_0002`. Descartadas sin nueva consulta a la API (el QID ya estaba confirmado erróneo en otra fila).

### Known issues (documentadas, no resueltas en esta versión)
- **Verificación en vivo solo cubrió 8 QID distintos del dataset, de un total de 100 filas `sin_verificar`** (cifra corregida: la estimación original de "~78" no contaba que `personas_autoridades` sí tiene 21 QIDs de Wikidata poblados). La API de Wikidata sigue bloqueando (`403`/`429`) tras pocas peticiones seguidas, incluso con esperas de 45-60s. `scripts/verificar_autoridades_wikidata.py` y la tarea programada cada 2 horas continúan esta verificación en el tiempo; el resto de los identificadores quedan `estado_verificacion='sin_verificar'` — honesto, no "verificado" por omisión.
- **Tasa de error encontrada en la segunda ronda**: de los QID verificados en vivo sin duplicado aparente (es decir, no disparados por el chequeo de duplicados), 2 de 2 resultaron erróneos. No hay base para asumir que el resto del dataset tiene una tasa de error menor solo por no estar duplicado; motiva verificar sistemáticamente, no solo lo que un chequeo de duplicados señale.
- **`lugares.geonames_id` reutiliza el mismo ID a nivel de ciudad en 30 filas** (p. ej. `3871336`, Santiago) para sedes específicas dentro de esa ciudad — una imprecisión real, no corregida aquí: requeriría geocodificación específica por edificio, fuera del alcance de esta versión.
- **PROV-O sigue sin exportarse como triples RDF propios en `jaime_knowledge_graph.ttl`**: esta versión solo alinea la terminología relacional (`estado_verificacion`, `fecha_consulta_edtf`, agente verificador en `observaciones`) con los conceptos de PROV-O, no genera `prov:Entity`/`prov:Activity`/`prov:Agent` en el grafo exportado — la prioridad #2 de `BIBLIOGRAFIA_FUNDAMENTOS.md §3` sigue pendiente en ese sentido más completo.

---

## [1.4.0] - 2026-12-21

### Added
- **Modelo entidad-relación formal** (`MODELO_ENTIDAD_RELACION.md`, nuevo): diagrama ER (Mermaid `erDiagram`) de todo `db/schema.sql` v2 con cardinalidad explícita en cada relación, tabla de cruce completa CIDOC-CRM (clase/propiedad por cada tabla/columna), y la sección de qué parte de `relaciones_grafo_lod` se deriva automáticamente vs. qué parte sigue editable.
- **Esquema v2 (`db/schema.sql`, reescrito)**: unifica las 7 tablas de "evento biográfico" (`formacion_academica`, `trayectoria_laboral`, `publicaciones`, `exposiciones_curadurias`, `proyectos_y_fondos`, `medios_y_congresos`, `portafolio_digital` — todas instancias de `E7_Activity` de CIDOC-CRM) en una sola tabla `actividades`, con tablas de extensión por tipo (`actividades_formacion`, `actividades_publicacion`, `actividades_exposicion`, `actividades_medio`, `actividades_portafolio`). `id_actividad` conserva el prefijo histórico (`EDU_/CAR_/PUB_/EXP_/PRJ_/COM_/DIG_`): no se renumeró nada, así ningún `id_origen`/`id_destino` de `relaciones_grafo_lod` necesitó remapeo. Decisión explícita del usuario, eligiendo la opción "profunda" sobre la conservadora que se le recomendó por defecto.
- **1FN completada** (auditoría §9, hallazgos A y B — campos que la migración `[1.3.0]` no había tocado): `personas_identificadores` (reemplaza 5 columnas de `personas` repetidas, `linkedin_url`/`academia_edu_url`/`google_scholar_url`/`arteinformado_url`/`github_url`, un grupo repetido disfrazado de columnas: 42/43 personas tenían 2+ pobladas), `tesauro_conceptos_alt_labels` (100% de `terminos_alternativos`), `actividades_agentes` (fusiona `publicaciones_autores` + `exposiciones_cocuradores` + `exposiciones_artistas` con discriminador `rol`), `actividades_palabras_clave` (fusiona `palabras_clave`, `palabras_clave_curatoria`, `competencias_y_herramientas`, `logros_destacados`, `tipo_proyecto` con discriminador `categoria`, para no perder de qué campo original viene cada palabra), `actividades_lugares`, `eventos_geograficos_escalas`, `eventos_geograficos_conceptos`.
- **`eventos_geograficos` con FK real**: reemplaza la FK polimórfica (`tipo_entidad`, `id_entidad`) de v1, validada solo en Python, por una FK real a `actividades(id_actividad)`.
- **`data/csv/*.csv` como nueva interfaz de edición humana**, un archivo por tabla del esquema v2 (incluidas extensión y unión) — reemplaza al `.xlsx`, que queda archivado como fuente histórica. `scripts/exportar_sqlite_a_csv.py` (uso único) generó los CSV iniciales desde la base ya corregida; `scripts/migrar_csv_a_sqlite.py` reemplaza a `scripts/migrar_xlsx_a_sqlite.py` como loader de cada build.
- **Derivación automática de relaciones estructurales** (`scripts/etl/ingestion.py::SQLiteReader._relaciones_derivadas()`): las relaciones `crm:P14i_performed`/`crm:P14_carried_out_by` (persona↔actividad) y `crm:P7_took_place_at` (actividad↔sede/lugar) que coinciden exactamente con una columna estructural de `actividades`/`actividades_lugares` ya no se mantienen a mano en `relaciones_grafo_lod.csv`: se generan en cada build. A diferencia de los datos retroactivos, esta derivación es ahora **completa hacia adelante**: toda actividad futura con agente y sede queda automáticamente conectada en el grafo, no solo las que alguien recordó anotar a mano.
- Suite de pruebas ampliada a 36 (`tests/test_esquema_sqlite.py`, `tests/test_pipeline.py`): nuevos tests de vocabulario de `tipos_actividad`, de que cada tabla de extensión/unión esté realmente poblada, de que `eventos_geograficos` apunte a actividades reales, de que las columnas repetidas/campos `|`-separados corregidos no reaparezcan, y de que las relaciones derivadas no dupliquen ni colisionen con las almacenadas.
- Sección «Esquema SQLite 3FN v2» en `DATA_DICTIONARY.md` (reemplaza la de `[1.3.0]`), con enlace a `MODELO_ENTIDAD_RELACION.md` como referencia normativa. `BIBLIOGRAFIA_FUNDAMENTOS.md §2.6` actualizado: el ítem "CSV normalizados por tabla" que había quedado pendiente en `[1.3.0]` queda marcado como aplicado.

### Fixed
- **Corrección metodológica propia, documentada en vez de corregida en silencio** (`AUDITORIA_DATASET_2026-12-21.md §9.1`): la primera estimación de qué parte de `relaciones_grafo_lod` era redundante con columnas estructurales se hizo por *nombre de predicado* y dio 43% (139/324). Verificada fila por fila contra los valores reales de `actividades`/`actividades_lugares`, resultó incorrecta: solo **47/324 (15%)** coinciden exactamente; el 85% restante (277/324, de las cuales 276 sin contar el hallazgo de abajo) expresa hechos genuinamente no estructurales (colaboraciones persona↔persona, actividad↔actividad, etc.) y sigue editable en `relaciones_grafo_lod.csv`.

### Known issues (documentadas, no resueltas en esta versión)
- **`REL_314`** (`CAR_0017 --crm:P14i_performed--> EXP_DESACATOS`) referencia un ID de exposición que no existe. Un candidato plausible (`EXP_0014`, sede Museo de Arte Contemporáneo) **no coincide** con la institución mencionada en el propio texto de `CAR_0017` (Museo Nacional de Bellas Artes) — no se auto-corrigió por falta de evidencia suficiente. Excluida y reportada en `data/reportes/relaciones_lod_invalidas.csv`, pendiente de revisión humana (mismo tratamiento que recibieron `ORG_0038`/`DIG_0006` antes de su corrección).
- **Costo de ergonomía documentado explícitamente**: unificar las 7 tablas de evento en `actividades` implica que agregar, por ejemplo, una formación académica ahora requiere escribir una fila en `actividades.csv` y otra en `actividades_formacion.csv` (y posiblemente `actividades_agentes.csv`/`actividades_lugares.csv`), en vez de un solo archivo con nombres de columna familiares. No se construyó una vista denormalizada de conveniencia por tipo (p. ej. `vista_formacion.csv`) porque nadie la ha pedido todavía; queda anotada como mejora futura si la ergonomía resulta un problema real en el uso.

---

## [1.3.0] - 2026-12-21

### Added
- **Migración del dataset maestro a SQLite 3FN** (`scripts/migrar_xlsx_a_sqlite.py`, `db/schema.sql`), a partir del diagnóstico de `AUDITORIA_DATASET_2026-12-21.md` y de la revisión bibliográfica de `BIBLIOGRAFIA_FUNDAMENTOS.md §2.6`. El `.xlsx` sigue siendo la interfaz de edición humana; `scripts/build.py` lo migra en cada ejecución a `db/jaime_cuevas.db` (no versionado) antes de construir el grafo.
  - Claves foráneas reales con `ON DELETE RESTRICT` en vez de convención de nombres.
  - Vocabulario cerrado de predicados RDF (`predicados_permitidos`) con FK desde `relaciones_grafo_lod`.
  - Tablas de unión `publicaciones_autores`, `exposiciones_cocuradores`, `exposiciones_artistas` (1FN), con texto libre obligatorio cuando no hay `id_agente` que resuelva el nombre (ej.: coautores externos sin ficha propia).
  - Tabla `eventos_geograficos` con FK polimórfica, reemplazando el bloque de 7 columnas geoespaciales copiado idéntico en 7 hojas.
  - `data/reportes/*.csv`: evidencia de cada corrección automática, FK inválida, ID duplicado o nombre libre sin resolver — nada se descarta en silencio.
- `scripts/etl/ingestion.py::SQLiteReader` y adaptación de `scripts/build.py`, `scripts/etl/transformation.py` (se simplifica `_transform_links`), `scripts/etl/validation.py` (`_check_predicate_vocabulary`, `_check_duplicate_columns`) y `scripts/etl/audit_checklist.py` (`_check_link_loss`).
- Suite mínima de pruebas automatizadas (`tests/`, pytest) ejecutada en CI antes del pipeline ETL: 25 pruebas sobre el esquema 3FN y el pipeline completo.
- Sección «Esquema SQLite (3FN)» en `DATA_DICTIONARY.md`.

### Fixed
- **93/324 relaciones (29%) de `Relaciones_Grafo_LOD` que se descartaban en silencio** por un desplazamiento de columna entre `predicado_cidoc` e `id_destino` → ahora 324/324 (0% de pérdida), corregido de forma 100% mecánica y verificada fila por fila.
- **5 filas que perdían su año** por la columna gemela `ano`/`año` (226 filas adicionales tenían la duplicación sin pérdida real) → unificadas en `anio_edtf`.
- **29 filas con grafía no canónica** del predicado (`crm:P129_is_subject_of` / `crm:P129_subject_of`) → unificadas a `crm:P129i_is_subject_of`.
- **1 ubicación (`LOC_0065`) sin Wikidata detectado** porque el pipeline solo leía `wikidata_id` y no su columna gemela `wikidata` → recuperado.
- **5 ubicaciones marcadas incorrectamente como "sede primaria"** por un valor de `precision_type` desplazado a la columna `is_user_primary` → corregido.
- **`ORG_0038` identificaba a dos organizaciones distintas** («PUDU. Cultural Data Lab» e «Instituto de Seguridad Laboral») → corregido directamente en el `.xlsx`: `ORG_0038` se queda con PUDU; se creó `ORG_0044` para el Instituto de Seguridad Laboral (datos tomados del propio xlsx: `tipo_institucion` de `LOC_0047.tipo_lugar`, `url_oficial` de `EDU_0016.url_institucional_programa`); 3 filas dependientes repunteadas. De paso se detectó y limpió un `wikidata_id` falso (`Q5918342`, verificado contra la API de Wikidata: es un álbum musical no relacionado) que estaba duplicado en `ORG_0038` y en `LOC_0047`.
- **`DIG_0006` tenía una segunda fila con columnas desplazadas** que en realidad describía QUINSAC (ver `REL_310`) → corregido directamente en el `.xlsx`: se creó `DIG_0016` reconstruyendo sus 9 valores por evidencia cruzada con `ORG_0002` (MNBA); `REL_310` repunteado. Detalle completo de la reconstrucción en `AUDITORIA_DATASET_2026-12-21.md §8.1`.

### Known issues (documentadas, no resueltas en esta versión)
- Se evaluó reemplazar el `.xlsx` por CSVs normalizados por tabla (una interfaz de edición ya en 1FN/2FN/3FN por diseño). Se decidió no hacerlo en esta versión: cambia la ergonomía de edición de Jaime, no solo el pipeline, y merece su propia discusión dedicada — ver plan en curso para el modelo entidad-relación formal (cardinalidades, diseño lógico bajo CIDOC-CRM) que esa migración a CSV necesitaría como base.

---

## [1.2.0] - 2026-12-21

### Added
- **Incorporación del flujo de trabajo de `bibliografia_central`** (biblioteca privada de fuentes compartida entre proyectos, identificación por SHA-256):
  - `data/fuentes_del_proyecto.csv`: registro canónico de 29 fuentes adoptadas por hash, con tema, aplicación propuesta en este proyecto y estado de ficha base.
  - `BIBLIOGRAFIA_FUNDAMENTOS.md`: revisión bibliográfica general sobre bases de datos y grafos de conocimiento (CIDOC-CRM y extensiones CRMgeo/CRMinf, Linked Art, VRA Core 4.0, PROV-O, EDTF, Wikidata/Linked Data, SKOS, Getty AAT/TGN, modelo relacional y normalización) con recomendaciones priorizadas para fortalecer la estructura del grafo de conocimiento y del dataset maestro.
- Enlace cruzado desde `DATA_DICTIONARY.md` (sección Referencias) hacia la nueva revisión bibliográfica.

---

## [1.1.0] - 2026-09-05

### Added
- **Gloria Cortés Aliaga (PER_0002)** como investigadora/editora especializada en Monvoisin
  - Co-autora de PUB_0001 (Monvoisin en América)
  - Co-directora de PRJ_0008 (Proyecto Monvoisin)
- **Desacatos Exhibition (EXP_0014)** con Laura Rodig como artista principal
- **Callejera Madrid Project (PRJ_0017)** con Estefanía Granja como desarrolladora digital
- **56 nuevas relaciones** basadas en análisis de abstracts de publicaciones y catálogos de exposiciones:
  - 7 relaciones de colaboradores directos (Antonia Viu, Katherine Vyhmeister, Fernando Guzmán, Marcela Drien)
  - 4 relaciones organizacionales (CAIA, Wikimedia Argentina, CCU, Harvard)
  - 21 relaciones derivadas de abstracts (Monvoisin, Clara Filleul, Procesa Sarmiento, Ciccarelli)
  - 21 relaciones de agentes artísticos en exhibiciones y publicaciones

### Changed
- **Network Metrics:**
  - Nodos: 271 → 274 (+3 nuevas entidades)
  - Enlaces: 215 → 265 (+50, +23% crecimiento)
  - Relaciones explícitas: 170 → 226 (+56)
  - Network density: 5% → 12% (+140%)
- **Connectivity:**
  - PER_0001 (Jaime Cuevas): 38 → 126 conexiones (+231%)
  - Dessilotización completa: 100% de 43 agentes ahora conectados
  - Contemporary artists silo: 3/5 → 5/5 COMPLETO
  - Historical artists silo: 5/9 → 8/9 (casi completo)
  - Co-authors silo: 2/6 → 6/6 COMPLETO

### Verified
- **18 publicaciones analizadas** por abstracts para relaciones implícitas
- **30 catálogos de exposición** consultados para artista-participación
- **226 relaciones explícitas** documentadas en Relaciones_Grafo_LOD
- **Fuentes primarias:**
  - PUB_0001 (Monvoisin): Gloria Cortés como co-autora
  - PUB_0002 (Afromestizos): Milencka Vidal como co-autora
  - PUB_0007 (Matriz imaginada): Daniela Colleoni como co-autora
  - PUB_0016 (Ciccarelli/Fuerte Bulnes): Alessandro Ciccarelli como sujeto
  - EXP_0001 (Episodio Monvoisin): Monvoisin, Clara, Procesa como artistas
  - EXP_0005 (La segunda naturaleza): Iván Navarro, Alfredo Jaar, Voluspa Jarpa como artistas
  - EXP_0010 (Violeta y sus contemporáneas): Círculo completo documentado

### Fixed
- Validación de QID sintético: mantiene rechazo de Q124618790-Q124618818
- Integridad de ORCID: todos formatos validados RFC
- Coordinates WGS84: 57 ubicaciones con precision_type

### Quality Metrics
- Build exits: 0 errores, <150 warnings
- Validation checks: 8/8 PASSED
- Idempotence: byte-identical checksums ✓
- GeoJSON: 57 features con geometría válida ✓
- TTL RDF: 274+ entidades, 865+ triples ✓

---

## [1.0.0] - 2026-06-15 (Baseline)

### Initial Release
- **Pipeline Fuente Única** operativo con:
  - 271 nodos (43 agentes, 42 organizaciones, 57 ubicaciones, 30+ exhibiciones, etc.)
  - 215 enlaces iniciales
  - 170 relaciones explícitas en Relaciones_Grafo_LOD
- **ETL modulado** en 5 componentes (ingestion, transformation, validation, output, build)
- **3 artefactos generados:**
  - graph_data.json (D3.js visualization)
  - cartografia.geojson (Leaflet map)
  - jaime_knowledge_graph.ttl (CIDOC-CRM RDF)
- **Validación permisiva** con 8 chequeos
- **Hybrid data injection** (bundled + fetch runtime)
- **GitHub Pages deployment** con Actions CI/CD

---

## Próximas Versiones (Roadmap)

### [1.2.0] - Estimado Q4 2026
- [ ] Expandir cobertura de relaciones de figuras históricas
- [ ] Análisis de redes: detección de comunidades (clustering)
- [ ] Visualización mejorada: filtros por período/disciplina
- [ ] Exportación CIDOC-CRM XML (además de Turtle)

### [2.0.0] - Estimado 2027
- [ ] Integración con Wikidata para enriquecimiento de atributos
- [ ] Sincronización automática de cambios Excel
- [ ] API REST para consultas de grafo
- [ ] Gestión de versiones de datos con versionado semántico

---

## Notas de Mantenimiento

**Responsable Actual:** Jaime Arnaldo Cuevas Pérez

**Fuente de Verdad:** `data/CV_Dataset_Maestro_Jaime_Cuevas.xlsx`

**Artefactos Generados:**
- `data/graph_data.json` - Regenerado automáticamente por build.py
- `data/cartografia.geojson` - Regenerado automáticamente por build.py
- `data/jaime_knowledge_graph.ttl` - Regenerado automáticamente por build.py

**Build Pipeline:**
```bash
python3 scripts/build.py
# Output esperado:
# ✓ 274 nodes, 265 links, <150 warnings
# ✓ Files written to dist/
```

**Git Workflow:** Feature branches → PR → Review → Merge to main

**Deploy:** Automático via GitHub Actions a GitHub Pages

---

## Cómo Contribuir

Ver `MAINTENANCE.md` para:
1. Procedimientos de adición de agentes/relaciones
2. Estructura de commits y categorías
3. Control de calidad y validación
4. Auditoría trimestral

---

*Actualizado: 2026-09-05*
