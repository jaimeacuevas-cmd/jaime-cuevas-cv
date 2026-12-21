# Bibliografía de Fundamentos: Bases de Datos y Grafos de Conocimiento

Este documento incorpora el flujo de trabajo del repositorio privado **`bibliografia_central`** a este proyecto y presenta una revisión general de la bibliografía allí catalogada sobre modelado de datos, ontologías patrimoniales y grafos de conocimiento, orientada a fortalecer la estructura y organización de `jaime-cuevas-cv`.

## 1. Flujo de trabajo incorporado

`bibliografia_central` es la biblioteca local única de fuentes compartida entre todos los proyectos (Martilleros, Mármoles y Bronces, Art Déco, Colección Maturana, Callejera Madrid). No se duplican archivos: cada proyecto **declara en su propio catálogo local** qué fuentes de la biblioteca central usa, identificándolas por **SHA-256** (la identidad canónica del archivo), y de ahí en más las referencia siempre por ese hash, nunca por copia.

Siguiendo exactamente el protocolo descrito en el `README.md` de esa biblioteca («Pendiente» → *cómo consume cada proyecto*) y su «Protocolo transversal entre proyectos» (punto 3: *ningún proyecto ingesta ni adopta fuentes de `bibliografia_central` que no haya declarado primero en su propio catálogo local*), este proyecto ahora declara su propio registro:

- **`data/fuentes_del_proyecto.csv`** — registro canónico de 29 fuentes de `bibliografia_central` adoptadas por `jaime-cuevas-cv`, con: hash SHA-256, ruta en la biblioteca central, qué otros proyectos ya la usan, metadatos bibliográficos, el tema al que pertenece, una aplicación concreta propuesta para este proyecto, y si ya existe una «ficha base» sellada (cita verificada cotejada contra el original) o si por ahora solo está catalogada.

De las 29 fuentes, **12 ya cuentan con ficha base sellada** en la biblioteca central (identidad + citas literales con locus de página verificadas por cotejo humano o automático), reutilizable sin reprocesar el OCR ni volver a leer el PDF completo. Las 17 restantes están catalogadas pero no fichadas todavía; se listan igual porque el catálogo central ya las tipifica bajo `06_marco_teorico_y_metodologia` y `07_estandares_y_tesauros`, las categorías pertinentes a este tema.

Esta adopción **no mueve ni copia ningún archivo**: los originales siguen viviendo solo en `bibliografia_central` (regla 1 de esa biblioteca — los archivos de `originales/` no se editan ni se duplican). Este proyecto únicamente registra, por hash, que los usa y para qué.

## 2. Revisión temática de la bibliografía

### 2.1 Núcleo ontológico patrimonial (CIDOC-CRM)

- **CIDOC CRM v7.1.3** (definición formal, ICOM/CIDOC) — es el estándar que `jaime-cuevas-cv` ya invoca en su README (`CIDOC-CRM (ISO 21127)`) pero que el grafo (`data/jaime_knowledge_graph.ttl`, `data/graph_data.json`) no vincula explícitamente a clases E/P oficiales. Fortalece la estructura si se usa para **nombrar formalmente** cada tipo de nodo y relación del grafo (p. ej. `E21 Person`, `E39 Actor`, `P14 carried out by`) en vez de etiquetas propias implícitas.
- **Maranga et al. 2023, *Practical Application and Material Documentation of CIDOC-CRM: A Scoping Review*** — revisa cómo proyectos reales aplican CIDOC-CRM en la práctica. Útil para decidir qué subconjunto adoptar primero sin caer en sobre-ingeniería (riesgo real dado el tamaño ya alto del dataset: 12 hojas, 271+ nodos).
- **CRMinf** (modelo de argumentación de CIDOC-CRM) — permite modelar formalmente juicios de atribución discutidos o inciertos, como las «atribuciones apócrifas» y «copias no autorizadas» que ya menciona el abstract de `PUB_0001` (Monvoisin en América). Hoy esa incertidumbre vive solo en texto libre.
- **MetaCRM / DAACH** — ejemplo de perfil de aplicación (subconjunto + mapeos) de CIDOC-CRM; sirve de plantilla concreta para documentar cómo este proyecto recorta el estándar completo.

### 2.2 Extensiones espacio-temporales y de procedencia

- **CRMgeo** (extensión de CIDOC-CRM hacia GeoSPARQL) — relevante de forma directa: el proyecto ya tiene un fichero geoespacial independiente, `data/cartografia.geojson`, sin relación ontológica declarada con el grafo RDF. CRMgeo es exactamente el puente formal que falta entre ambos ficheros. Da además clases concretas y no solo un principio general: `wgs84:Point` como subclase de `SP6 Declarative Place`, y `SP4 Spatial Coordinate Reference System` para declarar explícitamente el sistema de referencia — hoy `cartografia.geojson` solo anota `"projection": "WGS84"` como metadato informal, sin una clase formal que lo represente.
- **CRMdig** (extensión de CIDOC-CRM para documentación de patrimonio digital y su procedencia) — no mencionada hasta ahora en este documento. Relevante para `Portafolio_Digital_Web`/`actividades_portafolio` (repositorios, SPARQL endpoints, texto alternativo WCAG): modela formalmente la cadena de producción/derivación de un objeto *digital* (distinto de `P108_has_produced`, que ya cubre la producción de un objeto físico o intelectual). Complementa, no reemplaza, el tratamiento de procedencia de PROV-O (§2.2 arriba): PROV-O es agnóstico de dominio, CRMdig es específico de patrimonio digitalizado/nativo-digital.
- **W3C PROV-O** (ontología de procedencia) — permite registrar en el propio grafo *quién* afirmó algo, *con qué fuente* y *cuándo se verificó*, con el mismo rigor que `bibliografia_central` ya aplica a sus fichas base (`estado_sello: "verificada por Jaime Cuevas (2026-12-16)..."`). Aplicarlo cerraría el círculo: la disciplina de procedencia que ya existe en la biblioteca de fuentes pasaría también al grafo de conocimiento del CV. **Parcialmente aplicado en `CHANGELOG.md [1.5.0]`**: `personas_autoridades`/`organizaciones_autoridades`/`lugares_autoridades` modelan sin nombrarlos un `prov:Entity` (el identificador externo) y un `prov:Activity` de verificación (`fecha_consulta_edtf`≈`prov:endedAtTime`), y ahora registran también el `prov:Agent` responsable en `observaciones` (ver `MODELO_ENTIDAD_RELACION.md §6.1`) — pero **no** como triples RDF propios en `jaime_knowledge_graph.ttl`: sigue pendiente llevar esta disciplina al grafo exportado, que es lo que esta recomendación pedía originalmente.
- **EDTF (Extended Date/Time Format, Library of Congress, 2019)** — estándar para fechas parciales o inciertas. **Aplicado en `CHANGELOG.md [1.6.0]`**: `personas.periodo_actividad` y `relaciones_grafo_lod.anio_edtf` usaban un guion simple como separador de rango (`'2018-2025'`), que no es sintaxis EDTF — el separador correcto de intervalo es `/` (`'2018/2025'`) y el extremo abierto es `..` (`'1989/..'`, reemplazando la notación informal `'1989-presente'` que usaba el dataset). `actividades.periodo_inicio`/`periodo_fin` (columnas ya separadas) tenían 7 filas con el rango completo cargado en `periodo_inicio`, corregidas dividiendo el valor, no reformateando el separador. Ver `AUDITORIA_DATASET_2026-12-21.md §11`.

### 2.3 Modelos complementarios para objetos patrimoniales

- **Linked Art 1.0** (modelos de objeto, producción/destrucción y «aboutness») — un perfil JSON-LD de CIDOC-CRM mucho más liviano de implementar que el estándar completo. Candidato natural para exponer `Portafolio_Digital_Web` y las curadurías (QUINSAC, Art Déco) sin la complejidad total de CRM.
- **VRA Core 4.0** (metadatos de recursos visuales, Visual Resources Association) — estándar específico para describir obras visuales y sus representaciones digitales; aplicable al material visual de Mármoles y Bronces y del portafolio, hoy descrito con campos ad hoc.

### 2.4 Grafos de conocimiento basados en Wikidata y Web Semántica

- **Centelles & Ferran-Ferrer (2025), *Using Wikidata's Ontology in Practice*** — flujo de trabajo neuro-simbólico y comunitario para integrar datasets de humanidades con Wikidata. Da un procedimiento reproducible para la validación de Q-IDs que `MAINTENANCE.md` ya exige («rechazo de sintéticos») pero sin un flujo documentado. **Parcialmente aplicado en `CHANGELOG.md [1.5.0]`**: el modelo de `rank` de Wikidata (preferred/normal/deprecated, cita verificada en la ficha sellada de esta fuente) valida, a posteriori, los tres `estado_verificacion` de `*_autoridades`; y la idea de "control de calidad iterativo, consultas repetidas tras cada lote" motiva directamente `scripts/verificar_autoridades_wikidata.py` y la tarea programada que lo ejecuta cada 2 horas (ver `MODELO_ENTIDAD_RELACION.md §6.1`/`§6.2`). Sigue sin existir un flujo documentado paso a paso para *añadir* un Q-ID nuevo (solo para verificar uno existente) — ese hueco de `MAINTENANCE.md` que esta fuente señala no se cerró del todo.
- **Centelles & Ferran-Ferrer (2024), *Taxonomies and Ontologies in Wikipedia and Wikidata*** — distingue con precisión taxonomía (jerarquías tipo `tipo_publicacion`, `escala_territorial`) de ontología propiamente dicha; útil para auditar si el dataset mezcla ambas cosas sin declararlo. Cita además la norma **UNE-ISO 25964-1** (tesauros): las tres relaciones estándar (equivalencia, jerárquica, asociativa) más la teoría de facetas ("los facetas son mutuamente excluyentes, y el conjunto de facetas permite una representación completa del conocimiento") — un estándar con nombre propio para reemplazar la recomendación genérica "SKOS real" de la versión anterior de esta lista (ver §3). También identifica **P31 (instance of)/P279 (subclass of)/"part of"** como los "ejes fundamentales" de Wikidata — valida, a posteriori, el método ya usado en este proyecto para verificar QIDs (comprobar `instance of` contra la API, `AUDITORIA_DATASET_2026-12-21.md §10`/`§10.1`). Y señala **SHACL** (Shapes Constraint Language) como el estándar para validar formalmente un grafo RDF — un hueco real todavía no cerrado aquí: `scripts/etl/validation.py::DataValidator` valida los diccionarios Python previos a la exportación, pero nunca el `jaime_knowledge_graph.ttl` final que de verdad se publica.
- **Pastor-Sánchez (2021), *Wikidata: ontologías y vocabularios*** y **Pastor-Sánchez, *Arquitectura de la web semántica*** — marco en español, útil para documentar ante lectores no técnicos por qué el CV se apoya en Wikidata como columna vertebral de interoperabilidad.
- **Berners-Lee, *Linked Data* (Design Issues, 2006)** — las cuatro reglas canónicas de Linked Data son el criterio mínimo para verificar si el proyecto efectivamente publica LOD (URIs dereferenciables, SPARQL, enlaces salientes) o solo lo menciona en el README.
- **SKOS Primer (W3C)** — el dataset maestro ya tiene una hoja llamada `Tesauro_SKOS`, pero nada indica que use realmente el vocabulario SKOS (`skos:Concept`, `skos:broader`, `skos:narrower`). Formalizarla con SKOS real la haría interoperable.
- **Getty AAT** y **Getty TGN** — vocabularios controlados para términos temáticos y topónimos; permitirían resolver `palabras_clave` y las coordenadas de `nodo_origen`/`nodo_destino` de `Publicaciones` contra identificadores estables en vez de texto libre o pares de coordenadas sueltos.
- ***A Semantic Web Primer* — Describing Web Resources** — referencia de base para validar que la sintaxis Turtle de `jaime_knowledge_graph.ttl` sea RDF correcto y no solo una serialización ad hoc.

### 2.5 Organización del conocimiento y perspectiva crítica

- **Hjørland (2013), *Theories of Knowledge Organization — Theories of Knowledge*** — argumento central: ningún sistema de clasificación es neutro; cada uno encarna una teoría del conocimiento. Da fundamento teórico a la perspectiva «crítica, decolonial y de género» que el README ya reivindica, y exige que los «glifos ontológicos» y el tesauro del proyecto declaren explícitamente su posición, no solo su forma. Aplicado a los vocabularios cerrados del esquema (`tipo_agente`, `tipos_actividad`, `fuente_autoridad`): hoy son listas `CHECK` derivadas empíricamente de los valores que aparecían en el dataset, no de una categorización teórica explícita — el argumento de Hjørland pide documentar *por qué* esas categorías y no otras, en vez de solo listarlas (ver §3, recomendación de menor prioridad estructural pero de documentación directa).
- **López Poza & Peña-Sueiro (2014), *Humanidades digitales: desafíos, logros y perspectivas de futuro*** — marco general para justificar metodológicamente por qué un CV se construye como infraestructura de datos (grafo + dataset + geoespacial) y no solo como documento de texto.
- **Gasser (2025), *Transformative Digital Collections of Art: Data in Museums and Digital Art History*** — criterios para decidir qué datos de una colección (MNBA, QUINSAC) merecen modelarse como colección digital transformadora y cuáles son solo metadatos descriptivos.
- **Ferran-Ferrer & Centelles (2025), *HerStory-NeSyAI: Designing Inclusive Metadata Architectures... for Epistemic Justice in Silenced Narratives*** — directamente aplicable al catastro de afromestizos y a la auditoría de asimetrías de género que el README ya declara como líneas de trabajo: propone cómo diseñar las propiedades del grafo para que visibilicen, en vez de invisibilizar de nuevo, autorías silenciadas.
- **Modelling the City with CIDOC-CRM** — patrón de aplicación directa a Callejera Madrid y a Arquitectura Art Déco en Santiago, ambos ya enlazados desde el README.

### 2.6 Fundamentos de bases de datos relacionales

**Aplicado en `CHANGELOG.md [1.3.0]`**: el dataset maestro (entonces aún
`data/CV_Dataset_Maestro_Jaime_Cuevas.xlsx`) dejó de depender solo de
convención de nombres para su integridad referencial, migrando en cada build
a un esquema en Tercera Forma Normal (`db/schema.sql`) con claves foráneas
reales (`ON DELETE RESTRICT`), un vocabulario cerrado de predicados y tablas
de unión para los campos antes aplanados — ver
`AUDITORIA_DATASET_2026-12-21.md` para el diagnóstico y las cifras exactas.

- **El modelo relacional** y **el modelo entidad-relación** — formalizados
  ahora como el diagrama ER explícito, con cardinalidades y el cruce
  completo con clases/propiedades CIDOC-CRM, en
  [`MODELO_ENTIDAD_RELACION.md`](./MODELO_ENTIDAD_RELACION.md).
- **Normalización de bases de datos** — el checklist de 1FN–3FN se aplicó en
  dos pasadas. `CHANGELOG.md [1.3.0]` resolvió los campos `|`-separados de
  coautores/co-curadores/artistas y el bloque geoespacial copiado en 7 hojas,
  más las columnas gemelas `ano`/`año` y `wikidata_id`/`wikidata` y el
  predicado fuera de vocabulario que descartaba en silencio el 29% de
  `Relaciones_Grafo_LOD` (auditoría §1, §2, §4, §5, §6). `CHANGELOG.md
  [1.4.0]` completó la 1FN que quedaba pendiente — campos `|`-separados no
  tocados por la primera pasada (`terminos_alternativos`,
  `competencias_y_herramientas`, `palabras_clave`, etc.) y el grupo repetido
  en columnas de `personas` (5 columnas de identificadores externos) — y
  reestructuró las 7 tablas de "evento biográfico" (todas instancias de
  `E7_Activity`) en una sola tabla `actividades` con tablas de extensión por
  tipo. Ver `AUDITORIA_DATASET_2026-12-21.md §9` y `§9.1` (incluye la
  corrección metodológica de un hallazgo propio: estimar por nombre de
  predicado qué parte de `relaciones_grafo_lod` era redundante con columnas
  estructurales dio 43%, y verificar fila por fila dio 15%).

**Aplicado en `CHANGELOG.md [1.4.0]`**: el ítem que había quedado pendiente
aquí mismo —reemplazar el `.xlsx` por CSVs normalizados por tabla como
interfaz de edición— ya está implementado: `data/csv/*.csv`, un archivo por
tabla del esquema v2, es ahora la interfaz de edición humana;
`scripts/migrar_csv_a_sqlite.py` reemplaza a `scripts/migrar_xlsx_a_sqlite.py`
y el `.xlsx` queda archivado como fuente histórica, fuera del pipeline. El
costo de ergonomía que motivó dejarlo pendiente —editar una actividad ahora
puede implicar escribir en `actividades.csv` y en su CSV de extensión— quedó
documentado explícitamente, sin construir todavía una vista denormalizada de
conveniencia por tipo (nadie la ha pedido aún).

## 3. Recomendaciones priorizadas

Lista revisada el 21/12/2026 tras una segunda pasada de lectura de la bibliografía
(preguntándose explícitamente "qué más indican las fuentes que sea pertinente, y
por qué" — no solo releyendo lo ya aplicado). Dos ítems de la versión anterior de
esta lista ya se completaron o cambiaron de forma concreta; se marcan como tal en
vez de borrarse, para que quede visible el progreso real. El resto se reordena por
impacto estructural y costo de implementación, con el razonamiento explícito de
por qué (no solo qué).

1. ~~**EDTF** para fechas inciertas o en rango.~~ **Hecho (`CHANGELOG.md [1.6.0]`)**:
   `personas.periodo_actividad`/`relaciones_grafo_lod.anio_edtf` ya usan `/` como
   separador de intervalo y `..` como extremo abierto; `actividades.periodo_inicio`/
   `periodo_fin` ya no cargan un rango completo en una sola columna. Ver
   `AUDITORIA_DATASET_2026-12-21.md §11`.

2. ~~**UNE-ISO 25964-1 para `tesauro_conceptos.esquema_clasificacion`**~~
   **Hecho parcialmente (`CHANGELOG.md [1.7.0]`)**: `esquema_clasificacion` (TEXT
   libre, 21/21 filas con un valor distinto, mismo antipatrón H6 de
   `DIAGNOSTICO_COMPARATIVO_COLECCION_MATURANA.md §3.2`) salió a `tesauro_facetas`
   con FK, modelada como `skos:ConceptScheme` en el TTL exportado
   (`skos:inScheme`). La relación de equivalencia de la norma ya estaba cubierta
   por `tesauro_conceptos_alt_labels` (ahora también exportada como
   `skos:altLabel`, corrigiendo de paso una regresión propia de `[1.4.0]` nunca
   detectada: `SQLiteReader` no reconstruía `terminos_alternativos`, por lo que
   `Concept.alt_terms` siempre llegaba `None` al grafo). **Pendiente**: la tabla
   `tesauro_conceptos_relaciones` (jerárquica/asociativa) se creó con su esquema
   listo (`CHECK`, FK, PK compuesta) pero **vacía a propósito** — no hay evidencia
   en el dataset de qué conceptos se relacionan jerárquica o asociativamente entre
   sí, y poblarla sin esa evidencia violaría "nunca adivinado"; es trabajo
   editorial de Jaime (criterio de historiador del arte), no de esta migración.

3. ~~**CRMgeo (formalización, no solo mención) para `lugares`/`cartografia.geojson`**~~
   **Hecho (`CHANGELOG.md [1.8.0]`)**: verificado contra la ficha sellada de CRMgeo
   v2.0.1 (`bibliografia_central/fichas_base/132e0b7ed904_CRMgeo_v2_0_1.md`), no
   solo contra la mención genérica anterior. Cada `Location` con coordenadas se
   exporta ahora también como `crmgeo:SP6_Declarative_Place` y `geo:Point` (cita
   `CB_132e0b7e_a4458691`: "Making wgs84:Point...a subclass of SP6 Declarative
   Place allows the use of the wgs84 properties 'lat' and 'long'"), enlazada a una
   única instancia compartida de `crmgeo:SP4_Spatial_Coordinate_Reference_System`
   (WGS84/EPSG:4326) vía `crmgeo:Q9_place_is_expressed_in_terms_of` (propiedad
   extraída del documento primario, no verificada palabra por palabra por Jaime
   como las 10 citas selladas de la ficha, pero coherente con ellas: su *scope
   note* — "defines the coordinate reference system in terms of which a Space
   Primitive is formulated" — y dominio/rango SP6→SP4 encajan exactamente con el
   caso de uso). **Alcance deliberado, no implementado**: no se modela la
   distinción CRMgeo entre lugar fenoménico (`SP2_Phenomenal_Place`) y lugar
   declarativo (`SP6_Declarative_Place`) como dos nodos separados — el dataset
   solo trae un único par lat/long por lugar, sin un segundo registro
   independiente del "lugar real" que ese punto aproxime, así que separarlos
   inventaría una estructura que ningún dato respalda; tampoco se declara un
   `E94_Space_Primitive` propio por punto, porque el punto WGS84 ya cumple ese
   rol según la misma cita. Un `Location` sin coordenadas (1/65, `LOC_0058`) no
   gana ningún triple CRMgeo — no hay geometría real que formalizar.
   `cartografia.geojson` no se tocó (sigue como está; la formalización se hizo
   en el TTL, que es donde CIDOC-CRM aplica).

4. ~~**CRMdig para `actividades_portafolio`/`Portafolio_Digital_Web`**~~
   **Hecho, alcance mínimo (`CHANGELOG.md [1.9.0]`)**: no existía ficha sellada
   de CRMdig en `bibliografia_central` ni extracción mecánica en
   `coleccion_maturana` (a diferencia de CRMgeo, ítem 3) — se descargó y leyó
   directamente la especificación primaria oficial, vigente (CRMdig v5.0,
   octubre 2025, aprobada por CIDOC CRM-SIG, `cidoc-crm.org/crmdig`), en vez de
   usar conocimiento general no verificado (el mismo riesgo señalado para
   P108 en el ítem 7). Cada `DigitalHeritage` se tipa ahora también como
   `crmdig:D1_Digital_Object` (subclase de `E73_Information_Object`; cita
   verificada: "identifiable immaterial items...does not depend on a specific
   physical carrier" — encaja con un proyecto web/repositorio/endpoint SPARQL
   nacido digital). Se optó por el alcance bajo que el ítem ya recomendaba: solo
   nombrar la clase, no modelar la cadena `D2_Digitization_Process`/
   `D7_Digital_Machine_Event` (esos eventos son para digitalizar un objeto
   físico preexistente — no aplica aquí, el portafolio nace digital — y
   modelarlos sería el "alcance alto" ya descartado por desproporcionado).
   **Hallazgo incidental, corregido de paso**: al implementar esto se encontró
   que `DigitalHeritage` no tenía ninguna rama de propiedades propia en el TTL
   (ni siquiera `url`, que además leía la columna equivocada —
   `institucion_o_url`, texto libre de institución casi siempre vacío — en vez
   de `url_plataforma_web`, la URL pública real), y que las dos columnas
   propias de `actividades_portafolio` (`repo_o_sparql_url`,
   `texto_alternativo_wcag`) nunca llegaban al grafo ni al botón "visitar" del
   sitio publicado. Corregido: `url` (`schema:url`) ahora lee la columna
   correcta, `repo_o_sparql_url` se expone como `rdfs:seeAlso` (sin forzar
   `dcat:accessURL`, cuyo `rdfs:domain` es `dcat:Distribution`, verificado
   contra `https://www.w3.org/ns/dcat` — usarlo sin modelar esa clase habría
   sido el mismo tipo de sobre-extensión que (7) ya señaló para P108), y
   `texto_alternativo_wcag` como `schema:accessibilitySummary` (verificado
   contra schema.org). De paso, `normalize_url()` ganó `'[Por determinar]'`
   como marcador de pendiente (como ya hacía con `'[N/A]'`): sin esto, 4 filas
   quedaban como la URL inválida `https://[Por determinar]`.

5. ~~**SHACL para validar `jaime_knowledge_graph.ttl`**~~ **Hecho (`CHANGELOG.md
   [1.7.0]`)**: `data/shapes.ttl` declara tres shapes (`jcs:EntidadConLabelShape`,
   `jcs:ConceptoConFacetaShape`, `jcs:FacetaConPrefLabelShape`), validadas con
   `pyshacl` en un nuevo `[STAGE 6b]` de `scripts/build.py` (el build falla si el
   TTL no conforma) y con `tests/test_pipeline.py::test_ttl_exportado_conforma_con_shacl_shapes`.
   Efecto colateral no buscado pero relevante: al intentar parsear el TTL con
   `rdflib` como paso previo a escribir las shapes, se descubrió que **nadie lo
   había validado antes con una librería RDF real** — el archivo tenía dos
   defectos de sintaxis Turtle preexistentes (prefijo `dcat:` nunca declarado; un
   valor de texto libre `"[Varios]"` usado como si fuera un ID de nodo real,
   produciendo `jc:[Varios]`, no válido como PNAME), ambos corregidos — ver
   `AUDITORIA_DATASET_2026-12-21.md §12.3`. **Pendiente, fuera de alcance
   deliberado**: validar el vocabulario de predicados permitidos y los rangos de
   coordenadas geográficas contra las shapes — "queda para una pasada posterior".

6. ~~**PROV-O como triples RDF reales en el TTL exportado**~~ **Hecho
   (`CHANGELOG.md [1.10.0]`)**: verificado contra la ficha sellada
   `fichas_base/6b96671ab84f_W3C_PROV_O_2013.md` (8 citas, confirma
   `prov:Entity`/`prov:Activity`/`prov:Agent` y el patrón
   used/wasGeneratedBy) y, para las propiedades/clases sin cita literal ahí
   (`endedAtTime`, `used`, `wasAssociatedWith`, `wasGeneratedBy`,
   `SoftwareAgent`), contra el vocabulario oficial en vivo
   `https://www.w3.org/ns/prov-o#`, confirmando dominio/rango exacto de cada
   una antes de usarla (mismo criterio que CRMgeo/CRMdig, ítems 3/4). Por
   cada fila de `*_autoridades` con `fecha_consulta_edtf` (18 hoy, las 18 de
   fuente `wikidata`: 2 `verificado`, 16 `descartado`) se exporta una
   `prov:Activity` (`prov:endedAtTime`, `prov:used` la entidad local,
   `prov:wasAssociatedWith` un `prov:Agent`/`prov:SoftwareAgent` único,
   `jc:AgenteVerificacionAutomatizada`). Solo las `verificado` (2) declaran
   además el identificador externo como `prov:Entity` con
   `prov:wasGeneratedBy` — un `descartado` ya no se exporta en ningún otro
   triple del grafo, así que no hay recurso real al que generar.
   **Alcance deliberado**: el mismo agente fijo se usa para las 18 filas
   porque hoy el 100% de las que tienen fecha citan "agente IA" en
   `observaciones` — documentado en el código que esto dejará de ser exacto
   el día que exista una verificación manual con fecha propia, sin que haya
   hoy ningún dato que lo exija. Ningún identificador de `orcid`/`geonames`
   tiene todavía `fecha_consulta_edtf`, así que no generan triples PROV-O
   hoy (sus plantillas de IRI ya están declaradas para cuando los haya).
   **Hallazgo incidental, no corregido**: `geonames_id` nunca llega al nodo
   `Location` (ni al TTL) — a diferencia de `wikidata`, nadie lo lee en
   `_transform_location`. No bloquea esto (ninguna fila de `geonames` tiene
   fecha todavía) pero queda anotado para una futura pasada.

7. ~~**Auditar en detalle las clases y propiedades CIDOC-CRM que `MODELO_ENTIDAD_RELACION.md §3` ya cruza** contra la especificación primaria~~ **Hecho
   (`CHANGELOG.md [1.11.0]`, `AUDITORIA_DATASET_2026-12-21.md §16`)**: se
   descargó el PDF oficial de CIDOC-CRM v7.1.3 (hash SHA-256 idéntico al ya
   sellado en `fichas_base/412af0e76420_cidoc_crm_version_7_1_3.md`),
   confirmando que es exactamente el mismo documento; se extrajo su texto
   completo (234 páginas) y se verificaron, contra ese texto completo y no
   solo contra las 14 citas ya selladas, los 20 términos del cruce. Diez
   confirmados sin discrepancia; `P108_has_produced` se mantiene como
   hallazgo ya conocido, sin corregir (sin alternativa de una sola
   propiedad CRM limpia); `P102_has_title` resultó ser otro mismatch de
   dominio (`E71_Human-Made_Thing`, no `E7_Activity`), pero nunca se había
   implementado en el TTL — solo se corrigió la nota documental. Se
   encontraron y **sí se corrigieron** tres usos reales, activos en el
   código que genera el TTL publicado (no solo en la tabla documental):
   `crm:P87_is_identified_by` (propiedad **deprecada** en la propia
   especificación, usada dos veces con un significado que nunca tuvo:
   "organización tiene sede en lugar" y "formación/medio ofrecido por
   organización"), `crm:P61_occurred_at` (código que **no existe en
   absoluto** en CIDOC-CRM) y `crm:P355_is_area_of` (tampoco existe;
   CIDOC-CRM no modela jerarquías internas de una organización).
   Corregidos a `P74_has_current_or_former_residence`,
   `P11_had_participant` (ambos ya en el vocabulario del proyecto) y
   `org:subOrganizationOf` (W3C Organization Ontology, namespace nuevo)
   respectivamente, con 4 tests de regresión nuevos.

8. ~~**CIDOC-CRM nombrado explícitamente** (clases/propiedades E-/P-) en el TTL, en
   vez de una ontología propia implícita.~~ **Hecho
   (`CHANGELOG.md [1.12.0]`, `AUDITORIA_DATASET_2026-12-21.md §17`)**:
   revisado tras (7), se constató que `data/jaime_knowledge_graph.ttl` **ya**
   nombraba las clases CIDOC-CRM de cada nodo (`CIDOC_ENTITY_CLASSES` en
   `scripts/etl/output_generator.py`, código anterior a esta sesión) y los
   predicados P- en los links desde siempre — lo que describía esta nota en
   `§2.1` estaba desactualizado respecto al TTL. La brecha real estaba en
   **`data/graph_data.json`**: cada nodo solo exponía su tipo propio del
   proyecto (`"type": "Agent"`, `"Organization"`, etc., una ontología
   implícita) sin la clase CIDOC-CRM/SKOS oficial correspondiente. Se añadió
   el campo `cidoc_class` a cada nodo del JSON, reutilizando el mismo
   diccionario `CIDOC_ENTITY_CLASSES` que ya usa el TTL (una sola fuente de
   verdad, sin duplicar el mapeo), sin tocar `type` (de uso intensivo en la
   lógica visual del frontend: glyphs, radios, filtros). `P108_has_produced`
   se deja exactamente como (7) lo dejó (hallazgo documentado, sin
   corrección forzada) — nombrarlo tal como se usa hoy no agrava nada que no
   estuviera ya documentado.

9. ~~**Documentar la base teórica de los vocabularios `CHECK` cerrados**
   (`tipo_agente`, `tipos_actividad`, `fuente_autoridad`)~~ **Hecho
   (`CHANGELOG.md [1.13.0]`, `AUDITORIA_DATASET_2026-12-21.md §18`,
   `MODELO_ENTIDAD_RELACION.md §7`)**: siguiendo a Hjørland (2013) (ficha
   sellada `65b20b734ff0_...`, 18 citas verificadas), se documentó el
   criterio real de cada lista — no una justificación teórica retroactiva
   que no se aplicó al construirlas. `tipo_agente` marca el género
   gramatical explícitamente en el valor, alineado con la perspectiva de
   género que el README declara; `fuente_autoridad`/`estado_verificacion`
   nunca da por válido un identificador sin verificación activa ("nunca en
   silencio"); `tipos_actividad` hereda las categorías del paradigma
   académico-museístico occidental, documentado como tal sin
   universalizarlo. Comentarios equivalentes, más breves, junto a cada
   `CHECK` en `db/schema.sql`. Sin cambio de esquema ni de datos, como
   preveía el costo estimado: trabajo de reflexión/redacción.

10. **Linked Art** como perfil ligero para el portafolio digital, si CIDOC-CRM
    completo (ítem 8) resulta demasiado pesado de mantener. Sin cambio: sigue
    como alternativa de respaldo, no como recomendación activa.
    **Revisado de nuevo el 21/12/2026, tras completar los ítems 1-9**: no
    se encontró ningún uso de Linked Art fuera de `BIBLIOGRAFIA_FUNDAMENTOS.md`
    y el catálogo bibliográfico (`data/fuentes_del_proyecto.csv`); nada en
    el esquema, el pipeline ni el TTL lo implementa. La condición que
    activaría esta alternativa ("si CIDOC-CRM completo resulta demasiado
    pesado de mantener") tampoco se cumplió: CRMgeo/CRMdig se aplicaron con
    alcance mínimo deliberado (sin modelar las cadenas completas que el
    propio estándar ofrece), el ítem 7 encontró y corrigió 3 predicados mal
    usados sin gran esfuerzo gracias al mismo patrón de verificación ya
    establecido, y el ítem 8 nombra las clases/propiedades CRM en el TTL y
    en `graph_data.json` con un solo diccionario (`CIDOC_ENTITY_CLASSES`),
    sin complejidad añadida. Sigue sin aplicar.

**Nota de alcance**: esta lista es una evaluación y propuesta, no una
implementación completa. Los ítems 2 (UNE-ISO 25964-1), 3 (CRMgeo), 4 (CRMdig),
5 (SHACL) y 6 (PROV-O) ya se implementaron (parcial, total, con alcance mínimo
deliberado, total y total respectivamente; ver arriba); el resto (7, 8, 9, 10)
no se ha tocado en el esquema (`db/schema.sql`) ni en el pipeline todavía — se
documentan aquí priorizados, con el razonamiento de por qué cada uno importa y
qué tocaría concretamente, para decidir con el usuario cuál abordar a
continuación.

## 4. Procedencia de esta revisión

Este documento se construyó leyendo directamente, en la biblioteca central, el catálogo (`catalogo/archivos.csv`, identidad por SHA-256) y las fichas base ya selladas en `fichas_base/` para las 12 fuentes marcadas como «sellada» en `data/fuentes_del_proyecto.csv`. Las 17 fuentes restantes están catalogadas por tipología documental en `bibliografia_central` pero aún no tienen ficha base propia (cita verificada con locus de página); su descripción aquí es bibliográfica general, no una cita literal cotejada. Siguiendo la regla 3 del protocolo transversal de esa biblioteca, ninguna de estas 29 fuentes se promueve aquí a `fichas_base/`: eso solo ocurre quien mantiene `bibliografia_central` cuando una fuente es usada por 2 o más proyectos declarados en sus propios catálogos.
