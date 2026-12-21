# Modelo entidad-relación formal — `jaime-cuevas-cv`

Este documento formaliza, con cardinalidades explícitas y cruce a CIDOC-CRM, el esquema `db/schema.sql` v2 (ver `CHANGELOG.md [1.4.0]`). Reemplaza la descripción informal que hasta `[1.3.0]` solo decía "11 tablas de entidad + 3 de unión" sin cardinalidades ni clases CRM nombradas — hueco señalado en `BIBLIOGRAFIA_FUNDAMENTOS.md §2.1/§3.4` y en el pedido explícito del usuario que originó esta versión.

Metodología: cada tabla y cardinalidad de este documento se verificó contra `db/schema.sql` y contra consultas reales a `db/jaime_cuevas.db` (ver `AUDITORIA_DATASET_2026-12-21.md §9` para las cifras que motivaron la reestructuración), no se dedujo solo de los nombres de columna.

## 1. Decisión de alcance

Las 7 tablas de "evento biográfico" (`formacion_academica`, `trayectoria_laboral`, `publicaciones`, `exposiciones_curadurias`, `proyectos_y_fondos`, `medios_y_congresos`, `portafolio_digital` — eran 6 nombradas en la auditoría original más `publicaciones`, que se había pasado por alto en esa cuenta) son todas, en CIDOC-CRM, instancias de **E7_Activity**: un agente que la realizó, en un rol, asociada a una institución con un papel específico, en un período, con un lugar y un título. Se **unifican en una sola tabla `actividades`** con tablas de extensión por tipo (patrón "herencia de tablas"), en vez de mantener 7 tablas que repetían la misma forma con nombres de columna distintos por hoja. Esta decisión fue evaluada explícitamente contra la alternativa conservadora (dejar las 7 tablas y solo documentar el cruce CRM); el usuario optó por la unificación profunda.

**Riesgo mitigado deliberadamente**: `id_actividad` conserva el prefijo histórico de cada entidad (`EDU_`, `CAR_`, `PUB_`, `EXP_`, `PRJ_`, `COM_`, `DIG_`) como valor de texto. No se renumera nada, así ningún `id_origen`/`id_destino` de `relaciones_grafo_lod` necesita remapeo.

## 2. Diagrama ER

```mermaid
erDiagram
    PERSONAS ||--o{ ACTIVIDADES : "P14_carried_out_by"
    PERSONAS ||--o{ PERSONAS_IDENTIFICADORES : "tiene"
    ORGANIZACIONES ||--o{ ACTIVIDADES : "asociada a (rol_organizacion)"
    ORGANIZACIONES ||--o{ LUGARES : "parent_org_id"
    LUGARES ||--o{ ACTIVIDADES_LUGARES : "es el lugar de"
    TIPOS_ACTIVIDAD ||--o{ ACTIVIDADES : "clasifica"
    TESAURO_CONCEPTOS ||--o{ TESAURO_CONCEPTOS_ALT_LABELS : "skos:altLabel"
    TESAURO_CONCEPTOS |o--o{ EVENTOS_GEOGRAFICOS_CONCEPTOS : "resuelve (opcional)"

    ACTIVIDADES ||--o| ACTIVIDADES_FORMACION : "extiende si tipo=formacion_academica"
    ACTIVIDADES ||--o| ACTIVIDADES_PUBLICACION : "extiende si tipo=publicacion"
    ACTIVIDADES ||--o| ACTIVIDADES_EXPOSICION : "extiende si tipo=exposicion_curaduria"
    ACTIVIDADES ||--o| ACTIVIDADES_MEDIO : "extiende si tipo=medio_congreso"
    ACTIVIDADES ||--o| ACTIVIDADES_PORTAFOLIO : "extiende si tipo=portafolio_digital"
    ACTIVIDADES ||--o{ ACTIVIDADES_AGENTES : "P14i_performed (autor/cocurador/artista)"
    ACTIVIDADES ||--o{ ACTIVIDADES_PALABRAS_CLAVE : "P67_refers_to"
    ACTIVIDADES ||--o{ ACTIVIDADES_LUGARES : "P7_took_place_at"
    ACTIVIDADES ||--o{ EVENTOS_GEOGRAFICOS : "P26/P27 (origen/destino espacial)"
    PERSONAS |o--o{ ACTIVIDADES_AGENTES : "resuelve (opcional; si no, nombre_libre)"

    EVENTOS_GEOGRAFICOS ||--o{ EVENTOS_GEOGRAFICOS_ESCALAS : "escala territorial"
    EVENTOS_GEOGRAFICOS ||--o{ EVENTOS_GEOGRAFICOS_CONCEPTOS : "concepto espacial"

    PREDICADOS_PERMITIDOS ||--o{ RELACIONES_GRAFO_LOD : "vocabulario cerrado"
```

`RELACIONES_GRAFO_LOD` no aparece con cardinalidad en el diagrama porque `id_origen`/`id_destino` son FK polimórficas (TEXT libre, pueden apuntar a `PER_`, `ORG_`, `LOC_`, `CON_` o `ACT_`) — SQL no declara esto como una relación normal, y modelarlo como N:M entre "cualquier entidad y cualquier entidad" no aporta información real. Se documenta aparte en la §4.

## 3. Cruce con CIDOC-CRM

| Tabla / columna | Clase o propiedad CRM | Nota |
|---|---|---|
| `personas` | `E21_Person` | `tipo_agente` es un `E55_Type` en texto controlado (`CHECK`, no tabla aparte: 9 valores, sin crecimiento previsto) |
| `personas_identificadores` | `P1_is_identified_by` → `E42_Identifier` | une `linkedin_url`/`academia_edu_url`/`google_scholar_url`/`arteinformado_url`/`github_url` (antes 5 columnas, grupo repetido en 98% de las filas) |
| `organizaciones` | `E74_Group` (o `E40_Legal_Body` si se requiere persona jurídica) | `ciudad`/`pais` se mantienen como atributo descriptivo simple, no como FK a `lugares` — ver decisión en §5 |
| `lugares` | `E53_Place` | `wikidata_id` → `P1_is_identified_by` |
| `tesauro_conceptos` / `tesauro_conceptos_alt_labels` | `E55_Type` / `skos:Concept`, `skos:prefLabel`, `skos:altLabel` | primera vez que `terminos_alternativos` es realmente multivaluado en SKOS, no una celda `\|`-separada |
| `tipos_actividad` | `E55_Type` aplicado a `E7_Activity` | vocabulario cerrado, mismo patrón que `predicados_permitidos` |
| `actividades` | `E7_Activity` | `id_agente`→`P14_carried_out_by`; `id_organizacion`+`rol_organizacion`→`P14_carried_out_by`/`P11_had_participant` según rol; `periodo_inicio`/`periodo_fin`→`P4_has_time-span` (EDTF); `titulo`→`P102_has_title`; `id_organizacion` nulo + `institucion_libre`→ mismo patrón `nombre_libre` ya usado (texto libre documentado, nunca descartado) |
| `actividades_formacion/_publicacion/_exposicion/_medio/_portafolio` | atributos específicos de la subclase de `E7_Activity` (sin subclase CRM 1:1 dedicada; CRM no obliga una clase distinta por cada tipo de currículum) | patrón "herencia de tablas": solo columnas que no generalizan |
| `actividades_agentes` | `P14i_performed` con rol (`P14.1_in_the_role_of`: autor / co-curador / artista) | generaliza `publicaciones_autores` + `exposiciones_cocuradores` + `exposiciones_artistas` |
| `actividades_palabras_clave` | `P67_refers_to` / `P2_has_type` | generaliza `palabras_clave`, `palabras_clave_curatoria`, `competencias_y_herramientas`, `logros_destacados`, `tipo_proyecto` (portafolio) |
| `actividades_lugares` | `P7_took_place_at` con rol (origen/destino/sede) | generaliza `id_lugar_origen`/`id_lugar_destino` (antes solo en exposiciones) |
| `eventos_geograficos` | geometría de apoyo para `cartografia.geojson`; no es una clase CRM propia, es la proyección cartográfica de la actividad | FK real a `actividades` (antes polimórfica, validada solo en Python) |
| `eventos_geograficos_escalas` / `_conceptos` | `P2_has_type` / `skos:Concept` (vía `tesauro_conceptos`, con `concepto_libre` como residuo no resuelto) | generaliza `escala_territorial`/`concepto_espacial` |
| `relaciones_grafo_lod` | capa RDF genérica, superpuesta al modelo relacional — **no es una tabla CRM, es el mecanismo de exportación a grafo para relaciones que no tienen columna estructural propia** | ver §4 |

## 4. `relaciones_grafo_lod`: qué se deriva y qué sigue editable

Antes de esta versión, las 324 filas de `relaciones_grafo_lod` eran la única fuente de los enlaces del grafo. Con FKs estructurales reales en `actividades`, una parte de esas filas pasa a ser **redundante por construcción** — dos copias de la misma información que pueden desincronizarse si alguien edita una sin la otra.

**Corrección metodológica hecha durante la implementación**: una primera versión de este análisis clasificó como "redundante" a **todo** `crm:P14i_performed`/`crm:P14_carried_out_by` y `crm:P7_took_place_at` por el solo nombre del predicado (121 + 18 = 139/324, 43%). Al verificar **fila por fila** contra las columnas estructurales reales (no solo por el nombre del predicado — exactamente el error que este proyecto existe para evitar, ver el diagnóstico de `coleccion_maturana` en la bibliografía), resultó que **el 63% de esas 121 filas `P14i_performed`/`P14_carried_out_by` no es redundante**: muchas conectan `PER_0001` con organizaciones o con otras personas sin relación con `id_agente` de ninguna actividad (p. ej. `PER_0001 → ORG_0001`, una afiliación institucional directa, no "el agente de una actividad"), o conectan una actividad con una persona en sentido inverso (`PRJ_0016 → PER_0011`). Y de las 18 `P7_took_place_at`, solo 2 coinciden con el `id_organizacion` (rol `sede`) de la actividad; las otras 16 apuntan a lugares que nunca tuvieron columna estructural propia (`formacion_academica`, `proyectos_y_fondos` y `medios_y_congresos` jamás tuvieron `id_lugar`, a diferencia de `exposiciones_curadurias`).

| Predicado | Filas totales | Verificadas redundantes (match exacto) | Tratamiento |
|---|---|---|---|
| `crm:P14i_performed` / `crm:P14_carried_out_by` | 121 | **45** | Redundantes: coinciden exactamente con `actividades.id_agente` → se derivan automáticamente, se retiran de `relaciones_grafo_lod.csv`. Las **76 restantes quedan editables**: son relaciones persona↔organización, persona↔persona o actividad↔persona en sentido inverso, sin equivalente estructural. |
| `crm:P7_took_place_at` | 18 | **2** | Redundantes: coinciden con `id_organizacion` (rol `sede`) de la actividad → se derivan. Las **16 restantes quedan editables**: lugares sin columna FK propia en el tipo de actividad de origen. |
| `crm:P11_had_participant` | 93 | 0 | Editable: colaboraciones persona↔persona o participación en actividades de terceros (ej. `PER_0001 → PER_0008`) — no corresponde a ninguna columna estructural. |
| `crm:P108_has_produced` | 43 | 0 | Editable: relación actividad↔actividad (ej. `PRJ_0008 → PUB_0001`) — no capturable con una FK de atributo simple. |
| `crm:P129i_is_subject_of` | 32 | 0 | Editable: "es tema de", relación semántica libre. |
| `crm:P9_consists_of` | 8 | 0 | Editable: evento compuesto por sub-eventos. |
| resto (`P67_refers_to`, `schema:funder`, `rdfs:seeAlso`, `P74_has_current_or_former_residence`, `P355_is_area_of`) | 7 | 0 | Editable: casos puntuales sin columna estructural dedicada. |

Resultado verificado: **47/324 filas (15%) se derivan automáticamente** (nunca se vuelven a mantener a mano, nunca pueden desincronizarse de `actividades`); **277/324 (85%) siguen siendo una tabla editable real**, documentado en `data/reportes/relaciones_derivadas_automaticamente.csv` fila por fila (qué se quitó y por qué, con el motivo verificado, no solo el nombre del predicado), nunca borrado en silencio.

## 5. Decisiones explícitas de NO normalizar más (para que no se vuelvan a reabrir sin evidencia nueva)

- **`organizaciones.ciudad`/`pais` no pasan a FK de `lugares`**: 9 de 44 organizaciones no tienen fila propia en `lugares`; forzar la FK perdería ese dato sin un beneficio real medible. Se mantienen como atributo descriptivo simple de la organización.
- **`personas.tipo_agente` no pasa a tabla de unión**: son 9 valores, ninguno multivaluado (0% con `\|`). Un `CHECK` cerrado da la misma protección contra variantes de grafía que una tabla, con mucho menos aparato.
- **`organizaciones.tipo_institucion`**: 1 sola fila de 44 tenía `\|`; se corrigió esa fila a mano en vez de construir una tabla de unión para un caso aislado.
