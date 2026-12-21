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

- **CRMgeo** (extensión de CIDOC-CRM hacia GeoSPARQL) — relevante de forma directa: el proyecto ya tiene un fichero geoespacial independiente, `data/cartografia.geojson`, sin relación ontológica declarada con el grafo RDF. CRMgeo es exactamente el puente formal que falta entre ambos ficheros.
- **W3C PROV-O** (ontología de procedencia) — permite registrar en el propio grafo *quién* afirmó algo, *con qué fuente* y *cuándo se verificó*, con el mismo rigor que `bibliografia_central` ya aplica a sus fichas base (`estado_sello: "verificada por Jaime Cuevas (2026-12-16)..."`). Aplicarlo cerraría el círculo: la disciplina de procedencia que ya existe en la biblioteca de fuentes pasaría también al grafo de conocimiento del CV. **Parcialmente aplicado en `CHANGELOG.md [1.5.0]`**: `personas_autoridades`/`organizaciones_autoridades`/`lugares_autoridades` modelan sin nombrarlos un `prov:Entity` (el identificador externo) y un `prov:Activity` de verificación (`fecha_consulta_edtf`≈`prov:endedAtTime`), y ahora registran también el `prov:Agent` responsable en `observaciones` (ver `MODELO_ENTIDAD_RELACION.md §6.1`) — pero **no** como triples RDF propios en `jaime_knowledge_graph.ttl`: sigue pendiente llevar esta disciplina al grafo exportado, que es lo que esta recomendación pedía originalmente.
- **EDTF (Extended Date/Time Format, Library of Congress)** — estándar para fechas parciales o inciertas. El dataset maestro ya tiene casos así (`2018–2025`, `1918–1950`); formalizarlos en EDTF en vez de strings libres mejora la consistencia y la exportabilidad del grafo.

### 2.3 Modelos complementarios para objetos patrimoniales

- **Linked Art 1.0** (modelos de objeto, producción/destrucción y «aboutness») — un perfil JSON-LD de CIDOC-CRM mucho más liviano de implementar que el estándar completo. Candidato natural para exponer `Portafolio_Digital_Web` y las curadurías (QUINSAC, Art Déco) sin la complejidad total de CRM.
- **VRA Core 4.0** (metadatos de recursos visuales, Visual Resources Association) — estándar específico para describir obras visuales y sus representaciones digitales; aplicable al material visual de Mármoles y Bronces y del portafolio, hoy descrito con campos ad hoc.

### 2.4 Grafos de conocimiento basados en Wikidata y Web Semántica

- **Centelles & Ferran-Ferrer (2025), *Using Wikidata's Ontology in Practice*** — flujo de trabajo neuro-simbólico y comunitario para integrar datasets de humanidades con Wikidata. Da un procedimiento reproducible para la validación de Q-IDs que `MAINTENANCE.md` ya exige («rechazo de sintéticos») pero sin un flujo documentado. **Parcialmente aplicado en `CHANGELOG.md [1.5.0]`**: el modelo de `rank` de Wikidata (preferred/normal/deprecated, cita verificada en la ficha sellada de esta fuente) valida, a posteriori, los tres `estado_verificacion` de `*_autoridades`; y la idea de "control de calidad iterativo, consultas repetidas tras cada lote" motiva directamente `scripts/verificar_autoridades_wikidata.py` y la tarea programada que lo ejecuta cada 2 horas (ver `MODELO_ENTIDAD_RELACION.md §6.1`/`§6.2`). Sigue sin existir un flujo documentado paso a paso para *añadir* un Q-ID nuevo (solo para verificar uno existente) — ese hueco de `MAINTENANCE.md` que esta fuente señala no se cerró del todo.
- **Centelles & Ferran-Ferrer (2024), *Taxonomies and Ontologies in Wikipedia and Wikidata*** — distingue con precisión taxonomía (jerarquías tipo `tipo_publicacion`, `escala_territorial`) de ontología propiamente dicha; útil para auditar si el dataset mezcla ambas cosas sin declararlo.
- **Pastor-Sánchez (2021), *Wikidata: ontologías y vocabularios*** y **Pastor-Sánchez, *Arquitectura de la web semántica*** — marco en español, útil para documentar ante lectores no técnicos por qué el CV se apoya en Wikidata como columna vertebral de interoperabilidad.
- **Berners-Lee, *Linked Data* (Design Issues, 2006)** — las cuatro reglas canónicas de Linked Data son el criterio mínimo para verificar si el proyecto efectivamente publica LOD (URIs dereferenciables, SPARQL, enlaces salientes) o solo lo menciona en el README.
- **SKOS Primer (W3C)** — el dataset maestro ya tiene una hoja llamada `Tesauro_SKOS`, pero nada indica que use realmente el vocabulario SKOS (`skos:Concept`, `skos:broader`, `skos:narrower`). Formalizarla con SKOS real la haría interoperable.
- **Getty AAT** y **Getty TGN** — vocabularios controlados para términos temáticos y topónimos; permitirían resolver `palabras_clave` y las coordenadas de `nodo_origen`/`nodo_destino` de `Publicaciones` contra identificadores estables en vez de texto libre o pares de coordenadas sueltos.
- ***A Semantic Web Primer* — Describing Web Resources** — referencia de base para validar que la sintaxis Turtle de `jaime_knowledge_graph.ttl` sea RDF correcto y no solo una serialización ad hoc.

### 2.5 Organización del conocimiento y perspectiva crítica

- **Hjørland (2013), *Theories of Knowledge Organization — Theories of Knowledge*** — argumento central: ningún sistema de clasificación es neutro; cada uno encarna una teoría del conocimiento. Da fundamento teórico a la perspectiva «crítica, decolonial y de género» que el README ya reivindica, y exige que los «glifos ontológicos» y el tesauro del proyecto declaren explícitamente su posición, no solo su forma.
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

De mayor a menor impacto estructural, y en el orden en que tiene sentido abordarlas:

1. **CRMgeo** para enlazar `cartografia.geojson` con el grafo RDF (hoy desconectados).
2. **PROV-O** para que el grafo registre procedencia/fecha de verificación, replicando la disciplina que `bibliografia_central` ya exige a sus fuentes.
3. **SKOS real** para la hoja `Tesauro_SKOS`, hoy SKOS solo de nombre.
4. **CIDOC-CRM nombrado explícitamente** (clases/propiedades E-/P-) en el TTL, en vez de una ontología propia implícita.
5. **EDTF** para fechas inciertas o en rango.
6. **Linked Art** como perfil ligero para el portafolio digital, si CIDOC-CRM completo resulta demasiado pesado de mantener.

## 4. Procedencia de esta revisión

Este documento se construyó leyendo directamente, en la biblioteca central, el catálogo (`catalogo/archivos.csv`, identidad por SHA-256) y las fichas base ya selladas en `fichas_base/` para las 12 fuentes marcadas como «sellada» en `data/fuentes_del_proyecto.csv`. Las 17 fuentes restantes están catalogadas por tipología documental en `bibliografia_central` pero aún no tienen ficha base propia (cita verificada con locus de página); su descripción aquí es bibliográfica general, no una cita literal cotejada. Siguiendo la regla 3 del protocolo transversal de esa biblioteca, ninguna de estas 29 fuentes se promueve aquí a `fichas_base/`: eso solo ocurre quien mantiene `bibliografia_central` cuando una fuente es usada por 2 o más proyectos declarados en sus propios catálogos.
