# Data Dictionary

Especificación completa de la estructura del dataset maestro y sus relaciones con los artefactos generados. Describe las hojas del `.xlsx` histórico (archivado desde `CHANGELOG.md [1.4.0]`, ver §"Esquema SQLite 3FN v2" más abajo) y el esquema v2 que las reemplaza como interfaz de edición (`data/csv/*.csv`).

---

## Agentes_y_Artistas (Hoja 1)

Tabla: **43 filas** (PER_0001 a PER_0043, con PER_0002 agregado en v1.1.0)

| Campo | Tipo | Requerido | Descripción | Ejemplo |
|-------|------|-----------|-------------|---------|
| **id_agente** | String(10) | ✓ SÍ | Identificador único. Formato: `PER_NNNN` | PER_0001 |
| **nombre_completo** | String(255) | ✓ SÍ | Nombre legal completo del agente | Jaime Arnaldo Cuevas Pérez |
| **nombre_corto** | String(50) | ✗ OPCIONAL | Etiqueta para visualización en grafo | Jaime Cuevas |
| **rol_principal** | String(200) | ✓ SÍ | Descripción de rol/roles (separados por `\|`) | Historiador del Arte \| Curador |
| **tipo_agente** | Enum | ✓ SÍ | Tipo de entidad: `Persona` \| `Organización` \| `Institución` | Persona |
| **nacionalidad** | String(50) | ✗ OPCIONAL | País de nacionalidad o afiliación | Chilena |
| **periodo_actividad** | String(50) | ✗ OPCIONAL | Período de actividad: `YYYY-presente` o `YYYY-YYYY` | 2005-presente |
| **orcid** | String(19) | ✗ OPCIONAL | ORCID código (validado RFC). **Formato exacto:** `NNNN-NNNN-NNNN-NNN[NX]` | 0000-0002-2563-6676 |
| **url_perfil_o_bio** | String(500) | ✗ OPCIONAL | URL a sitio web, perfil académico, o biografía | https://scholar.google.com/... |
| **wikidata_id** | String(20) | ✗ OPCIONAL | Identificador Wikidata. **Formato:** `Q12345678`. **RECHAZADO:** Q124618790-Q124618818 (sintéticos) | Q1234567 |

### Validaciones
- **id_agente**: Único, sin duplicados
- **orcid**: Matching regex `^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$` O vacío
- **wikidata_id**: Q-ID válido, NO sintético (< Q124618790 o > Q124618818)
- **tipo_agente**: Solo valores enumerados

---

## Organizaciones (Hoja 2)

Tabla: **42 filas** (ORG_0001 a ORG_0042)

| Campo | Tipo | Requerido | Descripción | Ejemplo |
|-------|------|-----------|-------------|---------|
| **id_organizacion** | String(10) | ✓ SÍ | Formato: `ORG_NNNN` | ORG_0001 |
| **nombre_organizacion** | String(255) | ✓ SÍ | Nombre oficial de la institución | Museo de Arte Contemporáneo |
| **nombre_corto** | String(50) | ✗ OPCIONAL | Acrónimo para visualización | MAC |
| **tipo_organizacion** | Enum | ✓ SÍ | Tipo: `Museo` \| `Galería` \| `Universidad` \| `Fundación` \| `Archivo` \| etc. | Museo |
| **pais_ciudad** | String(100) | ✗ OPCIONAL | Ubicación: "País, Ciudad" | Chile, Santiago |
| **wikidata_id** | String(20) | ✗ OPCIONAL | Q-ID en Wikidata | Q... |
| **url_oficial** | String(500) | ✗ OPCIONAL | Sitio web oficial | https://www.macmuseo.cl/ |
| **ano_fundacion** | Integer | ✗ OPCIONAL | Año de fundación | 1995 |

---

## Lugares_y_Sedes (Hoja 3)

Tabla: **57 filas** (LOC_0001 a LOC_0057)

| Campo | Tipo | Requerido | Descripción | Ejemplo |
|-------|------|-----------|-------------|---------|
| **id_lugar** | String(10) | ✓ SÍ | Formato: `LOC_NNNN` | LOC_0001 |
| **nombre_lugar** | String(255) | ✓ SÍ | Nombre del lugar/sede | Quinta Normal, Santiago |
| **nombre_corto** | String(50) | ✗ OPCIONAL | Etiqueta breve | Quinta Normal |
| **tipo_lugar** | Enum | ✓ SÍ | `Museo` \| `Galería` \| `Universidad` \| `Biblioteca` \| `Plaza` \| etc. | Museo |
| **pais_ciudad** | String(100) | ✗ OPCIONAL | País y ciudad | Chile, Santiago |
| **coordenadas_lat** | Float | ✓ SÍ | Latitud WGS84 (-90 a 90) | -33.4352 |
| **coordenadas_lon** | Float | ✓ SÍ | Longitud WGS84 (-180 a 180) | -70.6439 |
| **precision_type** | Enum | ✗ OPCIONAL | Nivel de precisión: `exact` \| `centroid` \| `approximate` | centroid |
| **parent_org_id** | String(10) | ✗ OPCIONAL | Referencia a organización madre (FK a ORG_NNNN) | ORG_0001 |
| **is_user_primary** | Boolean | ✗ OPCIONAL | ¿Ubicación principal del usuario? | TRUE |
| **wikidata_id** | String(20) | ✗ OPCIONAL | Q-ID en Wikidata | Q... |
| **url_ubicacion** | String(500) | ✗ OPCIONAL | Google Maps, Wikipedia, etc. | https://maps.google.com/... |
| **notas** | Text | ✗ OPCIONAL | Notas contextuales | Fundada en 1813... |

### Validaciones
- **coordenadas_lat**: -90 ≤ lat ≤ 90
- **coordenadas_lon**: -180 ≤ lon ≤ 180
- **precision_type**: Solo {exact, centroid, approximate}
- **parent_org_id**: FK válido o vacío

---

## Relaciones_Grafo_LOD (Hoja 12)

Tabla: **226 filas** (REL_0001 a REL_0226)

**Hoja CRÍTICA:** Define todas las relaciones explícitas del grafo.

| Campo | Tipo | Requerido | Descripción | Ejemplo |
|-------|------|-----------|-------------|---------|
| **id_relacion** | String(10) | ✓ SÍ | Identificador único. Formato: `REL_NNNN` (secuencial) | REL_0001 |
| **id_origen** | String(10) | ✓ SÍ | ID de nodo origen (PER_, ORG_, LOC_, EXP_, PRJ_, PUB_, etc.) | PER_0001 |
| **predicado_cidoc** | String(50) | ✓ SÍ | CIDOC-CRM predicate. **Opciones comunes:** | crm:P14i_performed |
| | | | `crm:P14i_performed` - Agente participó/realizó | |
| | | | `crm:P129_subject_of` - Sujeto de documento/publicación | |
| | | | `crm:P108_has_produced` - Proyecto produjo artefacto | |
| | | | `crm:P11_had_participant` - Participante en evento | |
| | | | `crm:P87_is_identified_by` - Identificación geográfica | |
| **id_destino** | String(10) | ✓ SÍ | ID de nodo destino (mismo patrón que origen) | PRJ_0008 |
| **ano** | String(20) | ✗ OPCIONAL | Año exacto o rango. **Formatos válidos:** | 2023 |
| | | | Año exacto: `2023` | o |
| | | | Rango: `2017-2025` | |
| | | | Década: `2010s` | |
| **descripcion_semantica** | Text | ✗ OPCIONAL | Descripción de la relación con cita/fuente | Jaime Cuevas co-dirige Monvoisin en América desde 2017 |

### Validaciones
- **id_origen, id_destino**: Deben existir en sus respectivas tablas (integridad referencial)
- **predicado_cidoc**: Debe ser CIDOC-CRM válido (http://cidoc-crm.org/)
- **ano**: Formato `YYYY` o `YYYY-YYYY`, no vacío para relaciones importantes

### Predicados CIDOC-CRM Comunes

| Predicado | Significado | Uso |
|-----------|-------------|-----|
| `crm:P14i_performed` | Agente realizó/participó en | Personas en proyectos, exhibitions |
| `crm:P129_subject_of` | Objeto es sujeto de documento | Personas como sujetos de publicaciones |
| `crm:P108_has_produced` | Proyecto produjo | Proyectos que generan publicaciones/catálogos |
| `crm:P11_had_participant` | Evento tuvo participante | Exhibiciones con artistas/curadores |
| `crm:P87_is_identified_by` | Identificado por | Lugares con coordenadas |

---

## Publicaciones (Hoja 7)

Tabla: **18 filas** (PUB_0001 a PUB_0018)

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| **id_publicacion** | String(10) | ✓ SÍ | Formato: `PUB_NNNN` |
| **id_agente** | String(10) | ✓ SÍ | Autor principal (FK a PER_NNNN) |
| **tipo_publicacion** | String(100) | ✓ SÍ | Libro, Capítulo, Artículo, Catálogo, etc. |
| **titulo_publicacion** | String(500) | ✓ SÍ | Título completo |
| **coautores_editores** | Text | ✗ OPCIONAL | Nombres separados por `\|` |
| **abstract_resumen** | Text | ✗ OPCIONAL | **CRÍTICO para análisis de relaciones implícitas** |
| **palabras_clave** | Text | ✗ OPCIONAL | Keywords separadas por `\|` (usadas para descubrimiento) |
| **ano** | Integer | ✓ SÍ | Año de publicación |

### Uso para Relaciones
Los abstracts se analizan para identificar:
- Artistas/agentes mencionados
- Temas/proyectos relacionados
- Conexiones implícitas con otros agentes

---

## Exposiciones_Curadurias (Hoja 8)

Tabla: **30 filas** (EXP_0001 a EXP_0014)

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| **id_exposicion** | String(10) | ✓ SÍ | Formato: `EXP_NNNN` o `EXP_NNNN_MNN` (sub-exposiciones) |
| **id_agente** | String(10) | ✓ SÍ | Curador/productor principal |
| **titulo_exposicion** | String(300) | ✓ SÍ | Título oficial |
| **id_artistas_involucrados** | Text | ✗ OPCIONAL | IDs separados por `\|`: `PER_0015 \| PER_0016 \| ...` |
| **institucion_lugar** | String(200) | ✓ SÍ | Nombre de institución/galería |
| **ano** | Integer | ✓ SÍ | Año de realización |
| **texto_curatorial_resumen** | Text | ✗ OPCIONAL | Resumen curatorial (fuente para análisis de relaciones) |

### Uso para Relaciones
Los catálogos y descripciones cuatoriales se usan para:
- Conectar artistas a exhibiciones
- Descubrir influencias y círculos artísticos
- Verificar participación de agentes

---

## Proyectos_y_Fondos (Hoja 9)

Tabla: **21 filas** (PRJ_0001 a PRJ_0017)

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| **id_proyecto** | String(10) | ✓ SÍ | Formato: `PRJ_NNNN` |
| **id_agente** | String(10) | ✓ SÍ | Investigador/responsable principal |
| **rol_desempenado** | String(100) | ✓ SÍ | Rol: Investigador Responsable, Asistente, Co-investigador, etc. |
| **nombre_proyecto_o_premio** | String(300) | ✓ SÍ | Nombre oficial del proyecto o beca |
| **institucion_agencia_financiamiento** | String(200) | ✓ SÍ | FONDART, FONDECYT, TYPA, etc. |
| **id_organizacion_financiera** | String(10) | ✗ OPCIONAL | FK a ORG_NNNN |
| **ano_adjudicacion** | Integer | ✓ SÍ | Año de adjudicación |

---

## Tesauro_SKOS (Hoja 4)

Tabla: **21 filas** (CONC_0001 a CONC_0021)

Conceptos y términos de clasificación. Usados para enriquecimiento semántico.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| **id_concepto** | String(10) | Formato: `CONC_NNNN` |
| **termino_preferido** | String(100) | Término SKOS preferido |
| **terminos_alternativos** | Text | Sinónimos (separados por `\|`) |
| **definicion** | Text | Definición del concepto |

---

## Artefactos Generados

Estos archivos se generan automáticamente por `scripts/build.py`:

### data/graph_data.json

```json
{
  "nodes": [
    {
      "id": "PER_0001",
      "type": "Agent",
      "label": "Jaime Arnaldo Cuevas Pérez",
      "category": "Persona",
      "role": "Historiador del Arte | Curador",
      "orcid": "0000-0002-2563-6676",
      "wikidata": null,
      "is_core": true
    },
    ...
  ],
  "links": [
    {
      "id": "REL_0001",
      "source": "PER_0001",
      "target": "PRJ_0008",
      "predicate": "crm:P14i_performed",
      "year": "2017-2025",
      "description": "Co-dirige proyecto internacional Monvoisin en América"
    },
    ...
  ]
}
```

**Tabla resumen:**
- **nodes**: 274 entidades de 11 tipos
- **links**: 265 conexiones explícitas + derivadas

### data/cartografia.geojson

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "id": "LOC_0001",
      "geometry": {
        "type": "Point",
        "coordinates": [-70.6439, -33.4352]
      },
      "properties": {
        "name": "Quinta Normal, Santiago",
        "type": "Museum",
        "precision": "centroid",
        "parent_org": "ORG_0001",
        "is_user_primary": true
      }
    }
  ]
}
```

**57 features** geoespaciales (Point/LineString) con WGS84

### data/jaime_knowledge_graph.ttl

```turtle
@prefix crm: <http://www.cidoc-crm.org/cidoc-crm/> .
@prefix schema: <https://schema.org/> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix geo: <http://www.opengis.net/ont/sf#> .

<jaime:PER_0001> a crm:E21_Person ;
  rdfs:label "Jaime Arnaldo Cuevas Pérez" ;
  schema:identifier "0000-0002-2563-6676" ;
  crm:P14i_performed <jaime:PRJ_0008> .

<jaime:PRJ_0008> a crm:E7_Activity ;
  rdfs:label "Monvoisin en América" ;
  crm:P108_has_produced <jaime:PUB_0001> .
```

**865+ triples RDF** en formato Turtle con CIDOC-CRM

---

## Esquema SQLite 3FN v2 — `db/schema.sql`

> Esta sección resume el esquema actual. El diagrama entidad-relación con
> cardinalidades explícitas y el cruce completo con clases/propiedades
> CIDOC-CRM viven en [`MODELO_ENTIDAD_RELACION.md`](./MODELO_ENTIDAD_RELACION.md)
> — ese documento es la referencia normativa, no esta sección.

Desde `CHANGELOG.md [1.4.0]`, **el `.xlsx` queda archivado** como fuente
histórica y deja de ser la interfaz de edición. La interfaz de edición
humana pasa a ser **`data/csv/*.csv`, un archivo por tabla** de este esquema
(incluidas las tablas de extensión y de unión) — ver
`AUDITORIA_DATASET_2026-12-21.md §9` para el diagnóstico que motivó el
cambio. `scripts/build.py` ejecuta `scripts/migrar_csv_a_sqlite.py`, que
regenera `db/jaime_cuevas.db` (no versionado, ver `.gitignore`) contra el
esquema en Tercera Forma Normal.

Cambios clave respecto a la v1 (`CHANGELOG.md [1.3.0]`):

- **`actividades`** (E7_Activity de CIDOC-CRM) unifica las 7 tablas de
  "evento biográfico" (`formacion_academica`, `trayectoria_laboral`,
  `publicaciones`, `exposiciones_curadurias`, `proyectos_y_fondos`,
  `medios_y_congresos`, `portafolio_digital`), que repetían el mismo patrón
  de columnas bajo nombres distintos. `id_actividad` conserva el prefijo
  histórico (`EDU_/CAR_/PUB_/EXP_/PRJ_/COM_/DIG_`) — no se renumeró nada, así
  ningún `id_origen`/`id_destino` de `relaciones_grafo_lod` necesitó
  remapeo. Las columnas específicas de un tipo viven en tablas de extensión
  (`actividades_formacion`, `actividades_publicacion`, etc.).
- **1FN completada**: `personas_identificadores` (reemplaza las 5 columnas
  `linkedin_url`/`academia_edu_url`/`google_scholar_url`/`arteinformado_url`/
  `github_url`, un grupo repetido disfrazado de columnas), `actividades_agentes`
  (fusiona `publicaciones_autores` + `exposiciones_cocuradores` +
  `exposiciones_artistas` con un discriminador `rol`), `actividades_palabras_clave`
  (fusiona los campos `|`-separados `palabras_clave`, `palabras_clave_curatoria`,
  `competencias_y_herramientas`, `logros_destacados`, `tipo_proyecto`, con un
  discriminador `categoria` para no perder de qué campo original viene cada
  palabra), `actividades_lugares`, `tesauro_conceptos_alt_labels`.
- **Tablas de autoridades externas** (`CHANGELOG.md [1.5.0]`):
  `personas_autoridades`/`organizaciones_autoridades`/`lugares_autoridades`
  reemplazan `personas.wikidata_id`/`orcid`, `organizaciones.wikidata_id` y
  `lugares.wikidata_id`/`geonames_id` como columnas directas, adaptando el
  patrón `*_autoridades` de `coleccion_maturana`
  (`DIAGNOSTICO_COMPARATIVO_COLECCION_MATURANA.md`). Cada fila declara un
  `estado_verificacion` (`verificado`/`sin_verificar`/`descartado`): nunca se
  asume verificado por omisión. Un índice único parcial garantiza como máximo
  un identificador *vigente* por entidad+fuente, conservando los
  *descartados* como historial. `SQLiteReader.read_all_sheets()` reconstruye
  estos campos (excluyendo `descartado`) para que el grafo final los siga
  mostrando sin cambios en `scripts/etl/transformation.py`. Ver
  `AUDITORIA_DATASET_2026-12-21.md §10` para el QID corregido
  (`Q1138865`→`Q775376`, ORG_0002/LOC_0001) y los 2 descartados sin
  reemplazo (`Q232438`, `Q2931448`).
- **`eventos_geograficos`**: pierde la FK polimórfica (`tipo_entidad`,
  `id_entidad`) validada solo en Python y gana una **FK real** a
  `actividades(id_actividad)`, ahora que existe una sola tabla de
  actividades. `escala_territorial`/`concepto_espacial` salen a
  `eventos_geograficos_escalas`/`eventos_geograficos_conceptos`.
- **Claves foráneas reales** (`REFERENCES ... ON DELETE RESTRICT`) en toda la
  base, verificadas con `PRAGMA foreign_key_check` en cada migración y en
  `tests/test_esquema_sqlite.py`.
- **Vocabulario cerrado de predicados y de tipos de actividad**
  (`predicados_permitidos`, `tipos_actividad`), cargados desde
  `data/csv/predicados_permitidos.csv`/`tipos_actividad.csv` — ya no se
  insertan a fuego en `schema.sql`.
- **`relaciones_grafo_lod` reducida**: el 15% de las relaciones (47/324) que
  coincidían, fila por fila, con una columna estructural de `actividades`
  (quién la realizó, en qué sede) ya no se mantiene a mano: se deriva
  automáticamente en `scripts/etl/ingestion.py::SQLiteReader._relaciones_derivadas()`.
  Ver `MODELO_ENTIDAD_RELACION.md §4` para la cifra y la corrección
  metodológica (la primera estimación, por nombre de predicado, fue 43% y
  resultó incorrecta al verificar fila por fila).
- **Columnas gemelas colapsadas**: `anio_edtf` (ano/año, auditoría §2) y
  `wikidata_id`/`wikidata` (auditoría §6) — esta última ahora además
  trasladada por completo a las tablas `*_autoridades` (ver arriba), no solo
  des-duplicada.

`scripts/etl/ingestion.py::SQLiteReader` reconstruye desde esta base la
misma forma de filas que el antiguo `ExcelReader` (mismos campos
`|`-separados reconstruidos desde las tablas normalizadas), para que
`scripts/etl/transformation.py::DataTransformer` no tenga que cambiar.

Los dos IDs duplicados detectados en la auditoría (`ORG_0038`, `DIG_0006`)
ya fueron corregidos directamente en el `.xlsx` histórico antes de exportarlo
a CSV — ver auditoría §8.1 — así que ya no aparecen excluidos en la base
actual.

---

## Integridad Referencial

Validaciones clave (reales, no solo de convención — ver sección anterior):

1. **FK en `relaciones_grafo_lod`**: `id_origen`/`id_destino` son texto libre
   (relación polimórfica, no declarable en SQL puro) pero `predicado_cidoc`
   sí tiene FK real contra `predicados_permitidos`.
2. **FK en `lugares`**: `parent_org_id` tiene FK real contra `organizaciones`;
   si no existe o es ambiguo, se guarda `NULL` y se documenta en
   `data/reportes/fk_invalida.csv` (nunca se inventa un valor).
3. **Unicidad**: cada tabla tiene su ID como `PRIMARY KEY`; un ID duplicado
   en los CSV se detecta y ambas copias se excluyen.
4. **Secuencia**: los IDs `REL_NNNN` no necesitan ser secuenciales sin gaps;
   lo único que se exige es que `id_relacion` sea único.

---

## Control de Calidad

### Build Validation
```bash
python3 scripts/build.py
# Regenera primero db/jaime_cuevas.db desde data/csv/*.csv y luego el grafo.
# Esperado:
# ✓ PRAGMA foreign_key_check sin violaciones
# ✓ 0 relaciones de Relaciones_Grafo_LOD perdidas entre el grafo completo y el filtrado
#   (almacenadas + derivadas automáticamente, ver MODELO_ENTIDAD_RELACION.md §4)
# ✓ 0 predicados fuera del vocabulario permitido
# ✓ AUDIT PASSED (0 issues)
```

```bash
python3 -m pytest tests/ -v
# 36 pruebas: esquema 3FN v2 (FK, duplicados, vocabulario, derivación de relaciones)
# + pipeline (0 pérdida, outputs no vacíos, 0 colisión entre lo derivado y lo almacenado)
```

### Checks Automáticos
1. ✓ ID format validation
2. ✓ ORCID RFC format check
3. ✓ Wikidata Q-ID validation (rechazo de sintéticos)
4. ✓ Geographic coordinate bounds
5. ✓ Referential integrity (FK real en SQLite, no solo convención)
6. ✓ Duplicate detection (a nivel de ID y de fila completa)
7. ✓ Vocabulario cerrado de predicados (`_check_predicate_vocabulary`)
8. ✓ Columnas gemelas/ambiguas que no deberían reaparecer (`_check_duplicate_columns`)

---

## Referencias

- **CIDOC-CRM**: http://cidoc-crm.org/
- **SKOS**: https://www.w3.org/TR/skos-reference/
- **RDF/Turtle**: https://www.w3.org/TR/turtle/
- **GeoJSON**: https://tools.ietf.org/html/rfc7946
- **Wikidata**: https://www.wikidata.org/
- **ORCID**: https://orcid.org/
- **Revisión bibliográfica ampliada** (CIDOC-CRM, extensiones, Linked Art, VRA Core, Wikidata, SKOS, normalización de BBDD): ver [`BIBLIOGRAFIA_FUNDAMENTOS.md`](./BIBLIOGRAFIA_FUNDAMENTOS.md), construida a partir del catálogo por hash SHA-256 de la biblioteca privada `bibliografia_central` (`data/fuentes_del_proyecto.csv`).
- **Auditoría y migración a SQLite 3FN**: ver [`AUDITORIA_DATASET_2026-12-21.md`](./AUDITORIA_DATASET_2026-12-21.md) (hallazgos y criterios de éxito) y `db/schema.sql`/`scripts/migrar_xlsx_a_sqlite.py` (implementación).

---

*Versión: 1.3.0 - Actualizado: 2026-12-21*
