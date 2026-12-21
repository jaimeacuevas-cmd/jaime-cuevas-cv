# Modelo entidad-relación formal — `jaime-cuevas-cv`

Este documento formaliza, con cardinalidades explícitas y cruce a CIDOC-CRM, el esquema `db/schema.sql` (ver `CHANGELOG.md [1.4.0]` y, para las tablas de autoridades externas añadidas después, `[1.5.0]`). Reemplaza la descripción informal que hasta `[1.3.0]` solo decía "11 tablas de entidad + 3 de unión" sin cardinalidades ni clases CRM nombradas — hueco señalado en `BIBLIOGRAFIA_FUNDAMENTOS.md §2.1/§3.4` y en el pedido explícito del usuario que originó esta versión.

Metodología: cada tabla y cardinalidad de este documento se verificó contra `db/schema.sql` y contra consultas reales a `db/jaime_cuevas.db` (ver `AUDITORIA_DATASET_2026-12-21.md §9` para las cifras que motivaron la reestructuración), no se dedujo solo de los nombres de columna.

## 1. Decisión de alcance

Las 7 tablas de "evento biográfico" (`formacion_academica`, `trayectoria_laboral`, `publicaciones`, `exposiciones_curadurias`, `proyectos_y_fondos`, `medios_y_congresos`, `portafolio_digital` — eran 6 nombradas en la auditoría original más `publicaciones`, que se había pasado por alto en esa cuenta) son todas, en CIDOC-CRM, instancias de **E7_Activity**: un agente que la realizó, en un rol, asociada a una institución con un papel específico, en un período, con un lugar y un título. Se **unifican en una sola tabla `actividades`** con tablas de extensión por tipo (patrón "herencia de tablas"), en vez de mantener 7 tablas que repetían la misma forma con nombres de columna distintos por hoja. Esta decisión fue evaluada explícitamente contra la alternativa conservadora (dejar las 7 tablas y solo documentar el cruce CRM); el usuario optó por la unificación profunda.

**Riesgo mitigado deliberadamente**: `id_actividad` conserva el prefijo histórico de cada entidad (`EDU_`, `CAR_`, `PUB_`, `EXP_`, `PRJ_`, `COM_`, `DIG_`) como valor de texto. No se renumera nada, así ningún `id_origen`/`id_destino` de `relaciones_grafo_lod` necesita remapeo.

## 2. Diagrama ER

```mermaid
erDiagram
    PERSONAS ||--o{ ACTIVIDADES : "P14_carried_out_by"
    PERSONAS ||--o{ PERSONAS_IDENTIFICADORES : "tiene"
    PERSONAS ||--o{ PERSONAS_AUTORIDADES : "P1_is_identified_by (wikidata/orcid)"
    ORGANIZACIONES ||--o{ ACTIVIDADES : "asociada a (rol_organizacion)"
    ORGANIZACIONES ||--o{ LUGARES : "parent_org_id"
    ORGANIZACIONES ||--o{ ORGANIZACIONES_AUTORIDADES : "P1_is_identified_by (wikidata)"
    LUGARES ||--o{ ACTIVIDADES_LUGARES : "es el lugar de"
    LUGARES ||--o{ LUGARES_AUTORIDADES : "P1_is_identified_by (wikidata/geonames)"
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
| `personas_autoridades` / `organizaciones_autoridades` / `lugares_autoridades` | `P1_is_identified_by` → `E42_Identifier`, con `E13_Attribute_Assignment` implícito en `estado_verificacion` (quién/cuándo se comprobó el identificador) | reemplazan `personas.wikidata_id`/`orcid`, `organizaciones.wikidata_id`, `lugares.wikidata_id`/`geonames_id` como columnas directas (`[1.5.0]`, adaptando el patrón `*_autoridades` de `coleccion_maturana`); permiten conservar un identificador `descartado` junto a su reemplazo `verificado`, algo que una columna directa no soporta sin perder el valor anterior — ver `DIAGNOSTICO_COMPARATIVO_COLECCION_MATURANA.md` y `AUDITORIA_DATASET_2026-12-21.md §10` |
| `organizaciones` | `E74_Group` (o `E40_Legal_Body` si se requiere persona jurídica) | `ciudad`/`pais` se mantienen como atributo descriptivo simple, no como FK a `lugares` — ver decisión en §5 |
| `lugares` | `E53_Place` | identificadores externos en `lugares_autoridades`, no como columna directa (ver fila de arriba) |
| `tesauro_conceptos` / `tesauro_conceptos_alt_labels` | `E55_Type` / `skos:Concept`, `skos:prefLabel`, `skos:altLabel` | primera vez que `terminos_alternativos` es realmente multivaluado en SKOS, no una celda `\|`-separada |
| `tesauro_facetas` | `skos:ConceptScheme` (`tesauro_conceptos.id_faceta`→`skos:inScheme`) | UNE-ISO 25964-1 (`[1.6.0]`): antes `esquema_clasificacion` TEXT libre, 21/21 filas con un valor distinto, sin tabla propia — mismo antipatrón H6 ya resuelto por `coleccion_maturana` (`DIAGNOSTICO_COMPARATIVO_COLECCION_MATURANA.md §3.2`) |
| `tesauro_conceptos_relaciones` | relación jerárquica/asociativa de UNE-ISO 25964-1 entre dos `skos:Concept` distintos (equivalencia ya cubierta por `tesauro_conceptos_alt_labels`, arriba) | creada vacía a propósito: no hay evidencia en el dataset de qué conceptos se relacionan entre sí; poblarla es criterio editorial de Jaime, no de esta migración |
| `tipos_actividad` | `E55_Type` aplicado a `E7_Activity` | vocabulario cerrado, mismo patrón que `predicados_permitidos` |
| `actividades` | `E7_Activity` | `id_agente`→`P14_carried_out_by`; `id_organizacion`+`rol_organizacion`→`P14_carried_out_by`/`P11_had_participant` según rol; `periodo_inicio`/`periodo_fin`→`P4_has_time-span` (EDTF, dominio real `E2_Temporal_Entity`, heredado por `E7_Activity ⊑ E5_Event ⊑ E4_Period ⊑ E2_Temporal_Entity` — verificado contra el texto completo de la especificación, ítem 7); `titulo`→ **sin propiedad CRM**, ver nota de auditoría abajo (antes se citaba `P102_has_title`, dominio real `E71_Human-Made_Thing`, incompatible); `id_organizacion` nulo + `institucion_libre`→ mismo patrón `nombre_libre` ya usado (texto libre documentado, nunca descartado) |
| `actividades_formacion/_publicacion/_exposicion/_medio/_portafolio` | atributos específicos de la subclase de `E7_Activity` (sin subclase CRM 1:1 dedicada; CRM no obliga una clase distinta por cada tipo de currículum) | patrón "herencia de tablas": solo columnas que no generalizan |
| `actividades_agentes` | `P14i_performed` con rol (`P14.1_in_the_role_of`: autor / co-curador / artista) | generaliza `publicaciones_autores` + `exposiciones_cocuradores` + `exposiciones_artistas` |
| `actividades_palabras_clave` | `P67_refers_to` / `P2_has_type` | generaliza `palabras_clave`, `palabras_clave_curatoria`, `competencias_y_herramientas`, `logros_destacados`, `tipo_proyecto` (portafolio) |
| `actividades_lugares` | `P7_took_place_at` con rol (origen/destino/sede) | generaliza `id_lugar_origen`/`id_lugar_destino` (antes solo en exposiciones) |
| `eventos_geograficos` | geometría de apoyo para `cartografia.geojson`; no es una clase CRM propia, es la proyección cartográfica de la actividad | FK real a `actividades` (antes polimórfica, validada solo en Python) |
| `eventos_geograficos_escalas` / `_conceptos` | `P2_has_type` / `skos:Concept` (vía `tesauro_conceptos`, con `concepto_libre` como residuo no resuelto) | generaliza `escala_territorial`/`concepto_espacial` |
| `relaciones_grafo_lod` | capa RDF genérica, superpuesta al modelo relacional — **no es una tabla CRM, es el mecanismo de exportación a grafo para relaciones que no tienen columna estructural propia** | ver §4 |

> **Hallazgo de auditoría (21/12/2026, sin corregir todavía)**: `crm:P108_has_produced`
> (43 filas de `relaciones_grafo_lod`, p. ej. `PRJ_0008`→`PUB_0001`) se usa hoy para
> `actividad→actividad` en general. La ficha sellada de la especificación primaria
> (`fichas_base/412af0e76420_cidoc_crm_version_7_1_3.md`, cita `CB_412af0e7_b27ad5cf`)
> define P108 con un dominio/rango más estrecho: **E12 Production** → **E24 Physical
> Human-Made Thing**. Un `PRJ_` no es necesariamente una `E12_Production`, y un `PUB_`
> no es un objeto físico (sería `E73_Information_Object`, con su propia cadena de
> propiedades). **No se corrige** (impacto: 43 filas editables, sin alternativa CRM
> limpia de 1 sola propiedad para "actividad produjo otra actividad/obra" en general;
> corregirlo exigiría distinguir caso a caso, lo que el proyecto no tiene evidencia
> para hacer hoy).

> **Auditoría completa del resto de esta tabla de cruce (ítem 7, 21/12/2026)**: se
> descargó el PDF oficial de CIDOC-CRM v7.1.3 (hash SHA-256 idéntico al ya sellado en
> `fichas_base/412af0e76420_cidoc_crm_version_7_1_3.md`) y se extrajo su texto completo
> (234 páginas, 240 bloques de definición de clase/propiedad) para verificar cada
> término de esta tabla contra la especificación primaria completa, no solo las 14
> citas ya selladas. Confirmados sin discrepancia: `P1_is_identified_by` (dominio
> `E1_CRM_Entity`, rango `E41_Appellation` — `E42_Identifier ⊑ E41_Appellation`,
> verificado), `P2_has_type` (`E1_CRM_Entity`→`E55_Type`), `P4_has_time-span`,
> `P7_took_place_at`, `P9_consists_of` (ambos extremos `E4_Period`, verificado con las
> 8 filas reales: `EXP_0001`/`PRJ_0008` y sus sub-actividades son todas `E7_Activity`),
> `P11_had_participant` (`E5_Event`→`E39_Actor`), `P14_carried_out_by`/`P14i_performed`
> (subpropiedad de `P11_had_participant`), `P67_refers_to` y `P129_is_about`/`P129i`
> (ambas `E89_Propositional_Object`↔`E1_CRM_Entity`), `P74_has_current_or_former_residence`
> (`E39_Actor`→`E53_Place`; `E74_Group ⊑ E39_Actor`, verificado).
>
> Se encontraron y **corrigieron** tres usos reales de predicados inexistentes o
> deprecados, activos en el pipeline (no solo en esta tabla documental):
> - **`crm:P87_is_identified_by`** (usado dos veces: `Organización→Lugar` en
>   `_transform_location` y `Formación/Medio→Organización` en
>   `_generate_implicit_links`): P87 está **deprecada** en v7.1.3 — el Apéndice de
>   propiedades deprecadas indica "use `P1 is identified by`" o "use `P168i defines
>   place`" en su lugar, y su significado original (cuando existía) era "lugar
>   identificado por una Place Appellation o Spatial Coordinates", nunca "organización
>   tiene sede en un lugar" ni "actividad ofrecida por una institución". Corregido a
>   `P74_has_current_or_former_residence` (caso `Organización→Lugar`) y a
>   `P11_had_participant` (caso `Formación/Medio→Organización`).
> - **`crm:P61_occurred_at`** (`Medio/Congreso→Organización`): P61 **no existe en
>   absoluto** en CIDOC-CRM v7.1.3, ni activa ni deprecada — código inventado. Corregido
>   a `P11_had_participant`.
> - **`crm:P355_is_area_of`** (1 fila de `relaciones_grafo_lod`, subdivisión
>   departamental entre dos organizaciones): P355 tampoco existe en CIDOC-CRM, que no
>   modela jerarquías internas de una organización. Corregido a `org:subOrganizationOf`
>   (W3C Organization Ontology, `http://www.w3.org/ns/org#`, dominio y rango
>   `org:Organization`, verificado en vivo contra `https://www.w3.org/ns/org#`), añadido
>   como nuevo prefijo/namespace del proyecto.
>
> Los tres casos están ahora documentados con comentarios en el código fuente
> (`scripts/etl/transformation.py`), verificados con tests de regresión, y reflejados
> en `data/csv/predicados_permitidos.csv` (P87/P61/P355 retirados del vocabulario;
> `org:subOrganizationOf` añadido). Ver `AUDITORIA_DATASET_2026-12-21.md §16`.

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

## 6. Tablas de autoridades externas (`[1.5.0]`): adaptación, no copia literal, del patrón de `coleccion_maturana`

`personas_autoridades`/`organizaciones_autoridades`/`lugares_autoridades` generalizan, a las tres entidades con identificador externo de este proyecto, el patrón que `coleccion_maturana` usa solo para `personas`/`organizaciones` (su `lugares` mantiene columnas directas + un `CHECK` que exige fecha de consulta). Se optó por la tabla separada también para `lugares` porque aquí **sí hay historial real que conservar**: la verificación en vivo de `[1.5.0]` descartó 4 QIDs y reemplazó 1, y una columna directa habría obligado a elegir entre perder el valor descartado (sin registro de qué se descartó y por qué) o mantenerlo en un campo de texto libre sin estructura.

**Diferencia explícita con Maturana, no presente en su esquema verbatim**: se añadió un índice único parcial (`ux_*_autoridades_vigente`, `WHERE estado_verificacion <> 'descartado'`) para que la base de datos misma garantice como máximo un identificador *vigente* por entidad+fuente — Maturana confía en convención/reportes para esa misma invariante en vez de un `CONSTRAINT`. Se documenta esta diferencia para que quede claro que no es un error de transcripción del esquema de Maturana, sino una decisión deliberada de este proyecto.

### 6.1 Contraste con la bibliografía ya adoptada por el proyecto (corrección metodológica, 21/12/2026)

La primera versión de esta sección (commit `99c8123`) construyó `*_autoridades` contrastando solo contra `coleccion_maturana`, sin volver a `BIBLIOGRAFIA_FUNDAMENTOS.md` — el catálogo de fuentes que este mismo proyecto ya declaró relevantes (`data/fuentes_del_proyecto.csv`). Señalado por el usuario. Al revisar las fichas base **ya selladas** (cita verificada, no solo catalogada) de esa bibliografía, dos resultan directamente aplicables y no se habían contrastado:

- **W3C PROV-O** (`bibliografia_central` ficha `6b96671ab84f`, ya recomendada como prioridad #2 en `BIBLIOGRAFIA_FUNDAMENTOS.md §3`) define formalmente `prov:Entity`, `prov:Activity` y `prov:Agent`, y que "Agents may also be ascribed responsibility for any Activity or Entity within a provenance chain" (cita `CB_6b96671a_7b218139`). `estado_verificacion`+`fecha_consulta_edtf` en `*_autoridades` modelan sin nombrarlo un `prov:Activity` de verificación (`fecha_consulta_edtf` ≈ `prov:endedAtTime`) sobre un `prov:Entity` (el identificador externo) — pero **no registraban el `prov:Agent`**: quién o qué hizo la verificación. `observaciones` decía "verificado en vivo contra la API de Wikidata" sin distinguir si fue una persona (como hace `bibliografia_central` en su propio `estado_sello: "verificada por Jaime Cuevas (2026-12-16)..."`) o un agente de IA operando sin supervisión humana adicional — que es lo que ocurrió aquí. Corregido: `observaciones` ahora nombra explícitamente el agente verificador en cada fila `verificado`/`descartado` (ver `AUDITORIA_DATASET_2026-12-21.md §10`). No se añadió una columna `prov:Agent` dedicada: la convención ya establecida en `MAINTENANCE.md` ("Fuente de verificación" documentada en texto, no en una columna propia) hace lo mismo a ese nivel de formalidad, y una tabla PROV-O completa (con `prov:Entity`/`prov:Activity`/`prov:Agent` como clases RDF propias en el grafo) sigue siendo trabajo futuro, no decidido aquí — eso es, precisamente, lo que la prioridad #2 de `BIBLIOGRAFIA_FUNDAMENTOS.md §3` ya señalaba como pendiente antes de este cambio.
- **Centelles & Ferran-Ferrer (2025), *Using Wikidata's Ontology in Practice*** (ficha `b39f83cb4254`, sellada) documenta que Wikidata ya resuelve el mismo problema con su propio mecanismo nativo: *"each statement has a rank to indicate preferred, normal, or deprecated truth status"* (cita `CB_b39f83cb_e0717a8a`). Hay una correspondencia directa, no buscada al diseñar el esquema, entre ese modelo y los tres `estado_verificacion` de este proyecto: `verificado`≈`preferred`, `sin_verificar`≈`normal`, `descartado`≈`deprecated`. Se documenta aquí porque valida la forma elegida (tres estados, no dos) con el estándar de facto del propio Wikidata, en vez de dejarla justificada solo por similitud con Maturana. La misma fuente describe el modelo de *property constraints* de Wikidata como "validation hints" sobre unicidad de valores (cita `CB_b39f83cb_7b5e9db3`) — el índice único parcial `ux_*_autoridades_vigente` (§6) implementa, a nivel de SQLite, el mismo tipo de restricción que Wikidata aplica a nivel de ontología.
- **CRMinf** (catalogado en `BIBLIOGRAFIA_FUNDAMENTOS.md §2.1`, sin ficha sellada todavía — su cita aquí es bibliográfica general, no textual verificada) modela formalmente juicios de atribución **discutidos o inciertos sobre el contenido de una obra** (ya propuesto en el proyecto para las "atribuciones apócrifas" de `PUB_0001`/`PUB_0002`). Se decide explícitamente **no usarlo aquí**: verificar si un QID de Wikidata corresponde a la entidad correcta es un problema de control de autoridad de datos (¿este identificador externo describe esta fila?), no un juicio de atribución académica sobre una obra — son dos preguntas distintas aunque ambas hablen de "incertidumbre". Se deja anotado por si en el futuro se modela la incertidumbre de atribución de obras con CRMinf; no debe confundirse con `*_autoridades`.

### 6.2 Limitación honesta de esta verificación (ampliada 21/12/2026)

Al revisar la cobertura real antes de responder a esta observación, se encontraron **2 QID más, erróneos, por verificación en vivo** (`Q3329153` en `ORG_0001`/`LOC_0002` — Museo de Arte Contemporáneo, QID real de un museo francés en Lectoure; `Q328` en `ORG_0017` — Wikimedia Argentina, QID real de la Wikipedia en inglés) y **3 reutilizaciones más de QIDs ya confirmados como erróneos** en la primera pasada, que un primer chequeo de duplicados *dentro de* `lugares` no detectó por no cruzar contra `organizaciones` (`Q232438` también en `ORG_0003`; `Q2931448` también en `ORG_0025`; `Q3329153` también en `LOC_0002`). Ver `AUDITORIA_DATASET_2026-12-21.md §10` para el detalle completo y la cifra corregida de QID pendientes (100, no ~78 como se había estimado antes de revisar `personas_autoridades`, que sí tiene wikidata poblado pese a que `scripts/etl/transformation.py` nunca lo expone en el grafo de Agentes). `scripts/verificar_autoridades_wikidata.py` (nuevo) y una tarea programada cada 2 horas continúan esta verificación en lotes pequeños, siguiendo la práctica de "control de calidad iterativo, consultas repetidas tras cada lote" que la misma fuente de Centelles & Ferran-Ferrer describe (cita `CB_b39f83cb_8d79887a`).

## 7. Base teórica de los vocabularios `CHECK` cerrados (ítem 9, 21/12/2026)

`BIBLIOGRAFIA_FUNDAMENTOS.md §3` ítem 9 señalaba que `tipo_agente`, `fuente_autoridad` y `tipos_actividad` se derivaron **empíricamente** de los valores que ya aparecían en el dataset maestro, no de una categorización teórica justificada — y que el README de este proyecto reivindica explícitamente una "investigación historiográfica con perspectiva crítica, decolonial y de género". Siguiendo a **Hjørland (2013)** (`bibliografia_central/fichas_base/65b20b734ff0_...`, ficha sellada, 18 citas verificadas): *"Any ontological theory commits us to accept and classify a number of phenomena in a more or less specific way — and vice versa: a classification tends to reveal the theoretical outlook of its creator"* (`CB_65b20b73_ec032d86`). Ninguna de estas tres listas es neutra; a continuación, el criterio real de cada una — no una justificación teórica retroactiva que no se aplicó al construirlas, sino lo que de hecho explica su forma actual.

- **`tipo_agente`** (`personas.tipo_agente`, 9 valores: `Persona`, `Persona (Colaborador)`, `Persona (Investigador)`, `Persona (Artista Contemporáneo)`, `Persona (Artista Contemporánea)`, `Artista Histórico`, `Artista Histórica`, `Artista Contemporáneo`, `Artista Contemporánea`). El criterio no es un binario Persona/Organización (eso ya lo resuelve la tabla separada `organizaciones`), sino dos ejes cruzados: (a) rol funcional respecto al CV de Jaime — colaborador/investigador vs. sujeto de la propia historiografía (un artista estudiado, no alguien con quien Jaime trabajó) —, y (b) **género gramatical marcado explícitamente en el valor mismo** (`Histórico`/`Histórica`, `Contemporáneo`/`Contemporánea`) en vez de dejarlo implícito o inferido del nombre propio. Esta segunda decisión es la que conecta directamente con la perspectiva de género que `README.md` declara (cita `CB_65b20b73_663fd9bf`: *"A general lesson from epistemology is that knowledge is created by humans for some specific purposes and serves some interests better than others"*): un campo "sexo" separado, o un vocabulario sin marca de género, invisibilizaría por diseño la pregunta de cuántas artistas mujeres aparecen en el campo "Histórico" vs. "Contemporáneo" del propio grafo — pregunta que el proyecto sí puede hacerse hoy porque el vocabulario la deja visible en su propia estructura.
- **`fuente_autoridad`** (`personas_autoridades`: `wikidata`/`orcid`; `organizaciones_autoridades`: `wikidata`; `lugares_autoridades`: `wikidata`/`geonames`) y `estado_verificacion` (`verificado`/`sin_verificar`/`descartado`). El criterio: cada fuente se restringe al tipo de entidad para el que fue diseñada como estándar de identidad persistente (ORCID es específico de personas investigadoras; GeoNames, de lugares; Wikidata cubre las tres por su cobertura general) — no se trata identificadores externos de distinta procedencia como intercambiables solo porque ambos son "un ID externo". Más importante: `estado_verificacion` nunca da por válido un identificador solo porque una consulta a la API respondió sin error — el criterio de "nunca en silencio, nunca adivinado" que ya llevó a descartar 5 QIDs reales (`AUDITORIA_DATASET_2026-12-21.md §10`) es, en términos de Hjørland, examinar las implicaciones de una clasificación para quienes depende de ella (cita `CB_65b20b73_cc635e4e`: *"Concepts and semantic relations are not a priori or neutral, but should be examined in relation to their implications for the users they are meant to serve"*) — aquí, los lectores del CV que confiarían en un enlace a Wikidata sin saber que nunca fue verificado.
- **`tipos_actividad`** (7 valores: `formacion_academica`, `trayectoria_laboral`, `publicacion`, `exposicion_curaduria`, `proyecto_fondo`, `medio_congreso`, `portafolio_digital`). El criterio real, honesto: esta lista **no** se diseñó desde una teoría de la organización del conocimiento — se heredó directamente de cómo el dataset maestro (y, antes, el propio Jaime) ya organizaba su trayectoria en 7 hojas de Excel, ahora unificadas bajo `E7_Activity` sin alterar esas categorías. Hjørland da el marco para nombrar honestamente lo que esto implica: *"A given paradigm reveals itself in the way books of art history are organized, in library classification systems, and in the way art exhibitions are organized"* (`CB_65b20b73_40403e5f`). Estas 7 categorías son exactamente las que organizan una trayectoria dentro del paradigma académico-museístico occidental (una publicación y una curaduría son hitos que cuentan; otras formas de práctica patrimonial — oficio tradicional, transmisión oral, trabajo comunitario no institucional — no tendrían una categoría propia aquí). No se corrige ni se universaliza: se documenta que esta lista describe la trayectoria de Jaime dentro de ese paradigma, no una taxonomía neutral de "qué es una actividad profesional patrimonial en general".

**Qué no se hizo, deliberadamente**: no se creó una tabla nueva ni un campo adicional para codificar esta reflexión (la propia recomendación lo descarta: "no una tabla nueva, sino un comentario... y una sección"). No se renombró ni se amplió ningún vocabulario a partir de esta lectura — eso cambiaría datos reales sin que ningún usuario lo haya pedido, y excede lo que esta recomendación pide. Ver los comentarios junto a cada `CHECK` en `db/schema.sql` (`tipo_agente`, el bloque de autoridades externas, `tipos_actividad`) para la versión abreviada de este mismo criterio, con referencia cruzada a esta sección.

→ **Tratamiento**: ver `CHANGELOG.md [1.13.0]` y `BIBLIOGRAFIA_FUNDAMENTOS.md §3` ítem 9. Sin cambio de esquema ni de datos; no aplica suite de pruebas (es documentación, no comportamiento).

## 8. ABox/TBox del TTL exportado (21/12/2026)

Pregunta planteada: ¿tiene `jaime_knowledge_graph.ttl` una ABox y una TBox "tal como está en la bibliografía de la UB de Miquel Centelles o en los cursos al respecto que está en bibliografía central"? El material concreto localizado en `bibliografia_central` (asignatura "Trabajo con Datos: Bases de Datos y Web Semántico", Màster en Humanitats Digitals, UB, curso 2025-2026: `TAD_2526_OWL_1`, `TAD_2526_OWL_2_1`, `TAD_2526_reglesVinculacio-Part1`) enseña la distinción de Lógica Descriptiva entre **TBox** (clases/propiedades/esquema — convención de namespace `ont:`) y **ABox** (hechos sobre individuos — convención `data:`), como dos bloques separados dentro del mismo proyecto RDF.

Verificado contra el TTL real (grep sobre `scripts/etl/output_generator.py`, confirmado en `dist/data/jaime_knowledge_graph.ttl`): **0** `owl:Class`, **0** `owl:ObjectProperty`/`owl:DatatypeProperty`/`rdf:Property`, **0** `owl:imports` (antes de este cambio). Conclusión: el grafo es **ABox puro** — cada entidad (`jc:PER_0001`, `jc:ORG_0001`, etc.) es una instancia tipada con clases y propiedades que **todas** vienen de ontologías externas (CIDOC-CRM, CRMgeo, CRMdig, PROV-O, SKOS, schema.org, dc, bibo, org, dcat, geo/wgs84). El proyecto nunca ha definido una clase o propiedad propia — por eso no existe, ni hacía falta, una TBox propia en sentido estricto: no hay ningún término nuevo que esquematizar.

Lo que sí faltaba, frente a la convención del curso, era declarar **en RDF** (no solo en esta sección en Markdown) qué TBox externa asume el grafo. `CHANGELOG.md [1.15.0]` añade `jc: a owl:Ontology` con un `owl:imports` por cada ontología externa que el dataset usa de verdad como clase/propiedad (se excluye `xsd:`, que es solo tipos de datos, y `jc:` mismo, el namespace de las instancias). No se declara ninguna clase/propiedad propia ni se introduce un namespace `ont:`/`data:` paralelo: sería inventar una TBox que el proyecto no necesita, solo para imitar la forma del material del curso sin que haya un término propio que justifique esquematizar.

**Caveat de fuentes**: los tres documentos de Centelles citados arriba están en `bibliografia_central` con estado `sin_ficha` (texto "capa0" extraído, sin citas verificadas por locus de página) y **no están declarados** en `data/fuentes_del_proyecto.csv` de este proyecto. Por el protocolo transversal ("ningún proyecto puede adoptar una fuente de `bibliografia_central` que no haya declarado localmente primero"), no se citan aquí como ficha sellada — se nombran solo como procedencia del criterio TBox/ABox aplicado, pendiente de catalogación formal si se quiere citar con mayor peso evidencial en el futuro.

→ **Tratamiento**: ver `CHANGELOG.md [1.15.0]` y `tests/test_pipeline.py::test_ttl_declara_owl_imports_de_la_tbox_externa`. Cambio aditivo en el TTL (nuevas triples `owl:imports`); no afecta a `graph_data.json`, SHACL ni al resto del pipeline.

## 9. Atomización de `rol_principal`/`nacionalidad` y enriquecimiento del tesauro (21/12/2026)

Tras construir el visor HTML (`scripts/generar_visor_db.py`), se evaluó qué datos del dataset seguían necesitando depuración, atomización o enriquecimiento. Dos hallazgos concretos:

**`personas.rol_principal`**: 42/43 personas (98%) tenían 2-4 roles concatenados con `|`, nunca detectado por la auditoría 1FN de `[1.4.0]` (que solo revisó los campos ya conocidos). Salió a:
```sql
CREATE TABLE personas_roles (
    id_agente TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,
    orden     INTEGER NOT NULL,
    rol       TEXT NOT NULL,
    PRIMARY KEY (id_agente, orden)
);
```
`scripts/etl/ingestion.py::SQLiteReader._multivaluado_por_persona()` lo reconstruye con el mismo patrón `' | '.join()` ya usado para `escala_territorial`/`concepto_espacial` (ver `_geo_por_actividad()`): `graph_data.json.role` no cambia de forma para el frontend, solo deja de violar 1FN en la capa editable (`data/csv/personas_roles.csv`).

**`personas.nacionalidad`**: 8/43 personas (19%) con doble nacionalidad (`"Española | Chilena"`, `"Chilena | Mapuche"`...). A diferencia de `rol_principal`, este campo tenía un **defecto RDF real, no solo de 1FN**: `scripts/etl/output_generator.py::_agent_to_turtle_properties()` exportaba el literal compuesto completo como un único triple `schema:nationality`, pese a que esa propiedad de schema.org es repetible (debe ser un triple por valor). Salió a:
```sql
CREATE TABLE personas_nacionalidades (
    id_agente    TEXT NOT NULL REFERENCES personas(id_agente) ON DELETE RESTRICT,
    orden        INTEGER NOT NULL,
    nacionalidad TEXT NOT NULL,
    PRIMARY KEY (id_agente, orden)
);
```
Y se corrigió el punto exacto de exportación: `node['nationality'].split(' | ')` genera ahora un triple `schema:nationality` por nacionalidad. Verificado con `rdflib`: `jc:PER_0001` tiene hoy `schema:nationality "Española"` y `schema:nationality "Chilena"` como dos triples distintos (antes, un solo literal `"Española | Chilena"`).

**Enriquecimiento del tesauro**: `eventos_geograficos_conceptos.concepto_libre` tenía 238/248 filas (96%) sin resolver contra `tesauro_conceptos` (21 conceptos, insuficiente), con 36 términos que se repetían 2 o más veces (`Descentralización` ×10, `Geografía digital` ×6, `Subalternidad` ×5, `Geografía del coleccionismo privado` ×5, `Eje Sur` ×5...). Se promovieron a nuevos `skos:Concept` (`VOC_0022`-`VOC_0057`), cada uno con una faceta asignada por juicio heurístico propio — **no verificada contra Getty AAT ni contra el criterio de Jaime como historiador del arte**. Deliberadamente se dejaron `definicion_alcance` y `uri_aat_getty` vacíos para los 36 (nunca inventados, a diferencia de los 21 conceptos originales que sí tienen ambos campos completos): quedan marcados como "promovidos, pendientes de revisión" por su ausencia de definición, sin necesidad de una columna de estado adicional. Se resolvieron 98 de las 238 filas antes sin resolver contra estos nuevos conceptos (coincidencia exacta de texto); las 140 restantes son términos con una sola ocurrencia, dejados en texto libre por no justificar un concepto formal.

**Qué se evaluó y se decidió NO tocar en esta pasada**: el resto de identificadores de autoridad `sin_verificar` (cubiertos por la tarea programada en curso); 3 actividades con título compuesto por `|` (`EDU_0015`, `CAR_0012`, `PRJ_0015`) — requieren el criterio de Jaime, no una regla automática; personas/organizaciones/lugares sin ninguna autoridad externa (algunas, como 6 "Artista Histórico/Contemporáneo", podrían tener Wikidata — oportunidad futura, no abordada).

→ **Tratamiento**: ver `CHANGELOG.md [1.17.0]`, `AUDITORIA_DATASET_2026-12-21.md §19`, `tests/test_esquema_sqlite.py::test_personas_no_tiene_rol_principal_ni_nacionalidad` y `tests/test_pipeline.py::test_ttl_emite_un_triple_schema_nationality_por_nacionalidad`. Verificado: migración sin filas rechazadas, 66/66 pruebas, build con SHACL conforme.
