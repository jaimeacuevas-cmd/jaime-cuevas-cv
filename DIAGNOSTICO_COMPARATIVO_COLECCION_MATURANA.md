# Diagnóstico comparativo: `jaime-cuevas-cv` frente a `coleccion_maturana`

## 0. Alcance y método

Este diagnóstico contrasta, entidad por entidad, el modelo de datos de
`jaime-cuevas-cv` (este repositorio, esquema v2 — `db/schema.sql`,
`MODELO_ENTIDAD_RELACION.md`) con el de `coleccion_maturana`
(`/home/user/coleccion_maturana`, un proyecto hermano sobre la colección de
arte de Marcos Maturana, no versionado en este repositorio). Ambos
proyectos comparten `bibliografia_central` como biblioteca de fuentes
(ver `BIBLIOGRAFIA_FUNDAMENTOS.md`, fuentes etiquetadas `maturana`).

Leído directamente, no por referencia de memoria: `coleccion_maturana/db/schema_3nf.sql`
(1048 líneas, 37 tablas), `coleccion_maturana/data/3fn/*.csv` (datos reales,
no solo estructura), `coleccion_maturana/docs/CRUCE_MODELOS_ENTRE_PROYECTOS.md`
(el mismo ejercicio que este documento, pero entre `coleccion_maturana` y
sus otros tres proyectos hermanos — Art Déco, Martilleros, Mármoles y
Bronces — del que este documento es la extensión natural hacia
`jaime-cuevas-cv`) y `coleccion_maturana/docs/metodologia/MATRIZ_CONTRASTE_3FN_MATURANA.md`.
De este lado, `db/schema.sql`, `MODELO_ENTIDAD_RELACION.md` y
`data/csv/*.csv` ya corregidos en `[1.4.0]`. Dos hallazgos de este
documento (§3) se verificaron además contra la API pública de Wikidata en
vivo, no por inspección de texto.

**Importante sobre alcance**: `coleccion_maturana` declara explícitamente
en su propio documento de cruce que *"los proyectos no se cruzan
automáticamente"* — ningún mecanismo de este diagnóstico fusiona datos
entre los dos repositorios. Es un contraste de modelos y una búsqueda
manual de coincidencias factuales, no una integración.

---

## 1. Entidades equiparables: tabla de contraste

| Concepto | `jaime-cuevas-cv` (v2) | `coleccion_maturana` | Lectura |
|---|---|---|---|
| Persona física | `personas` (`PER_`, `id_agente`) | `personas` (`PER_`, `id_persona`) | Mismo nombre de tabla, mismo prefijo de ID; distinto nombre de PK. |
| Organización | `organizaciones` (`ORG_`) | `organizaciones` (`ORG_`) | Coincidencia total de nombre y prefijo. |
| Lugar | `lugares` (`LOC_`, jerarquía vía `parent_org_id`) | `lugares` (`LUG_`, jerarquía vía `id_lugar_padre`, autoridades `geonames`/`tgn` con `fecha_consulta_autoridad_edtf` obligatoria) | Maturana exige fecha de verificación cuando hay autoridad externa; `jaime-cuevas-cv` no. |
| Variantes de nombre | — (columna única `nombre_completo`/`nombre_corto`) | `personas_nombres` + `organizaciones_nombres` (tipo de variante, idioma, fuente obligatoria) | Gap real pero de bajo impacto: `jaime-cuevas-cv` no tiene casos de nombre histórico/firma distinta documentados. |
| Autoridades externas (Wikidata/ORCID) | Columna `wikidata_id`/`orcid` directa en `personas`/`organizaciones`/`lugares`, sin estado de verificación | `personas_autoridades` + `organizaciones_autoridades`: `estado_verificacion` (`verificado_en_api`\|`pendiente_de_resolucion_en_api`\|`descartado`) + `fecha_consulta_edtf` obligatoria si verificado | **Gap real y ya costoso dos veces** (ver §3.1): sin un estado de verificación explícito, un QID equivocado no se distingue de uno comprobado. |
| Persona↔organización | `actividades.id_agente` + `id_organizacion`/`rol_organizacion` (1 persona, 1 rol por actividad) | `personas_organizaciones` (`AGORG_`, N:N, con `id_concepto_rol` del tesauro, fechas, certeza) | Maturana permite varias afiliaciones simultáneas con roles distintos; `jaime-cuevas-cv` modela una actividad = un agente, correcto para un CV de una sola persona. |
| Persona↔persona | `relaciones_grafo_lod` (predicado CIDOC-CRM libre dentro de un vocabulario cerrado, polimórfica) | `personas_relaciones` (`REL_`, 5 `tipo_relacion` cerrados, bidireccional, certeza dual, puede citar un `eventos`) | Maturana separa por tipo de par de entidades; `jaime-cuevas-cv` usa una sola tabla para todos los pares (persona↔persona, persona↔org, actividad↔actividad, etc.). |
| Organización↔organización | Dentro de `relaciones_grafo_lod` (mismo mecanismo polimórfico) | `organizaciones_relaciones` (`RORG_`, tabla propia) | Mismo patrón: Maturana separa, `jaime-cuevas-cv` unifica. |
| Actividad/evento | `actividades` (E7_Activity unificada, v2 — ver `MODELO_ENTIDAD_RELACION.md`) + extensión por tipo | `eventos` (`EVT_`) + `eventos_participantes` (arco XOR persona/organización, N participantes con rol) + `eventos_obras` | **Convergencia estructural notable**: ambos llegaron independientemente al mismo patrón (una tabla genérica de evento/actividad + tablas de extensión), aunque `jaime-cuevas-cv` fija un único agente por actividad (correcto para su dominio) y Maturana permite N participantes (correcto para un evento histórico con varios actores). |
| Actividad/evento ↔ lugar | `actividades_lugares` (`rol_lugar IN ('origen','destino','sede')`) | `eventos_lugares` (`rol_lugar IN ('sede','origen','destino','escala','trayectoria')`, con `orden` y certeza propia) | **Coincidencia de diseño alcanzada de forma independiente** (ver §2): mismo nombre de tabla, mismo patrón `rol_lugar`, llegado sin que ninguno de los dos proyectos mirara al otro durante su propia migración a 3FN. Maturana añade `escala`/`trayectoria` (para `E9_Move`) y `orden`, que `jaime-cuevas-cv` no necesita hoy (ninguna actividad del CV es un desplazamiento multi-escala). |
| Tesauro/conceptos | `tesauro_conceptos` (plano) + `tesauro_conceptos_alt_labels`; `esquema_clasificacion` es **texto libre con 20 valores distintos**, sin tabla propia | `tesauro_esquemas` + `tesauro_facetas` + `tesauro_conceptos` (`id_esquema` FK obligatoria, `id_faceta` FK opcional) + `tesauro_etiquetas` (alt/hidden) + `tesauro_relaciones` (broader/related) + `tesauro_equivalencias` (Getty AAT/TGN/ULAN, Wikidata, con `fecha_consulta_edtf`) | **Gap real, ya identificado por el propio proyecto**: `BIBLIOGRAFIA_FUNDAMENTOS.md §3` ya prioriza "SKOS real" y Getty AAT/TGN como pendientes; este contraste muestra que `esquema_clasificacion` es exactamente el mismo antipatrón de 1FN/3FN que Maturana ya resolvió con `tesauro_esquemas` (ver §3.2). |
| Fuentes bibliográficas / citas a nivel de afirmación | `bibliografia_central`/`fuentes_del_proyecto.csv` cataloga fuentes **del proyecto completo**, por SHA-256; ninguna fila de `personas`/`actividades`/etc. cita una fuente puntual | `fuentes` (`FTE_`, con `sha256_archivo`) + `citas` (`CTA_`, polimórfica sobre 31 tipos de entidad, `testigo_textual` obligatorio, página/lámina) exigida para toda afirmación no hipotética (`afirmaciones_sin_cita` en 0 filas) | **Diferencia de dominio, no necesariamente un gap**: Maturana reconstruye hechos de un historiador fallecido en 1912 a partir de fuentes secundarias en conflicto; `jaime-cuevas-cv` es la autobiografía de datos de su propio sujeto y autor. Exigir cita por campo no tiene el mismo valor evidencial aquí. Ver recomendación en §4. |
| Certeza / revisión | Ausente (no hay `grado_certeza`, `score_confianza`, `origen_dato`, `estado_revision` en ninguna tabla) | Presente en **todas** las tablas: `grado_certeza` (4 valores), `score_confianza` (0–1, techo 0.85 salvo `confirmado`), `origen_dato`, `estado_revision` | Mismo argumento de dominio que la fila anterior: tiene sentido en reconstrucción historiográfica multi-fuente, no en autobiografía de fuente única. |
| Integridad referencial de FK polimórfica | `relaciones_grafo_lod(id_origen, id_destino)`: validada **solo en el loader Python** (`scripts/migrar_csv_a_sqlite.py`, contra un `universo_ids` en memoria) | `citas(tipo_entidad, id_entidad)`: validada por **disparadores SQL** (`trg_cita_entidad_existe_ins/upd`) que abortan el `INSERT`/`UPDATE` si la entidad no existe | **Gap real y barato de cerrar** (ver §4): el problema es idéntico (una FK polimórfica que SQL puro no puede declarar) y Maturana ya tiene la solución aplicada y probada. |
| Gobernanza de cruce entre proyectos | No existe ningún mecanismo | `cruce_proyectos` (`CRU_`): registro manual, privado, no publicado, que declara "esta `PER_` de Maturana es la misma persona que esta otra entidad en otro proyecto", sin fusionar datos ni afectar ningún pipeline | Ver §3.3: si se quisiera declarar formalmente que `ORG_0002` (MNBA) de este proyecto es la misma institución que `ORG_0000001` de Maturana, este es el patrón a imitar — pero la tabla de Maturana solo cubre personas (`id_persona`), no organizaciones; haría falta un análogo. |
| Modelado de CIDOC-CRM | Tabla de cruce escrita a mano en `MODELO_ENTIDAD_RELACION.md §3` (prosa + markdown, no verificable por máquina) | Importa el **TBox completo de CIDOC-CRM 7.1.3** como datos: `modelo/crm/crm_7_1_3_clases.csv` (76 clases con *scope note* oficial), `_propiedades.csv` (309 propiedades con dominio/rango/cuantificación/inversa), `_subclase.csv`, `_subpropiedad.csv`, más extensiones `CRMgeo` y `CRMinf` | **Gap real**: el cruce de `jaime-cuevas-cv` depende de que yo (u otra persona) transcriba bien el dominio/rango de cada propiedad citada; el de Maturana es una tabla consultable que puede validarse con una consulta SQL. Ver recomendación en §4. |

---

## 2. Convergencia notable, alcanzada de forma independiente

El patrón `actividades_lugares(id_actividad, rol_lugar, id_lugar)` de
`jaime-cuevas-cv` (diseñado en esta sesión, antes de leer el esquema de
Maturana) y `eventos_lugares(id_evento, id_lugar, rol_lugar, orden)` de
Maturana (cerrado el 14/12/2026, según su propio changelog interno) llegaron
al **mismo nombre de tabla y al mismo patrón de columnas** para resolver el
mismo problema — una actividad/evento que puede tener lugares con distintos
roles espaciales — sin que ninguno de los dos diseños mirara al otro. Es
una señal razonablemente fuerte de que la generalización de
`eventos_geograficos`/`actividades_lugares` en `[1.4.0]` fue la
normalización correcta y no una sobre-ingeniería: un proyecto hermano, en
un dominio distinto (patrimonio histórico vs. CV profesional) y con una
auditoría metodológica propia mucho más extensa, resolvió el mismo
problema de la misma forma.

La diferencia entre ambos (Maturana añade `escala`/`trayectoria` para
modelar desplazamientos tipo CIDOC-CRM `E9_Move`, y un `orden` para
trayectorias multi-tramo) no es una laguna de `jaime-cuevas-cv`: ninguna
actividad del CV de Jaime es un desplazamiento de varias etapas, así que
esas dos variantes de `rol_lugar` no tendrían filas que poblarlas hoy. Es
un caso correcto de "no normalizar lo que el dominio no pide" — el mismo
criterio que ya se aplicó, documentado, a `organizaciones.ciudad`/`pais`
en `MODELO_ENTIDAD_RELACION.md §5`.

---

## 3. Hallazgos concretos (no solo estructurales)

### 3.1 Un `wikidata_id` equivocado en `jaime-cuevas-cv`, detectado por el contraste

Al comparar la organización `ORG_0002` ("Museo Nacional de Bellas Artes",
`data/csv/organizaciones.csv`) con su equivalente real en Maturana
(`ORG_0000001`, mismo nombre, misma ciudad), encontré que:

- `jaime-cuevas-cv`: `ORG_0002.wikidata_id = Q1138865` — y la misma Q
  está duplicada en `lugares.csv`, `LOC_0001.wikidata_id` (la sede física
  del museo).
- `coleccion_maturana`: `organizaciones_autoridades` registra para
  `ORG_0000001` (misma institución) `wikidata = Q775376`, con
  `estado_verificacion = verificado_en_api` y `fecha_consulta_edtf =
  2026-12-15`.

**Verificado en vivo contra la API pública de Wikidata** (no solo
comparado entre los dos proyectos):

| QID | `labels.es` | `descriptions.en` | `P31` (instance of) |
|---|---|---|---|
| `Q1138865` | Cranes | band | Q215380 (musical group) |
| `Q775376` | Museo Nacional de Bellas Artes | Chilean National Museum of Fine Arts | — |

`Q1138865` es una banda musical llamada "Cranes", sin relación alguna con
el museo. **`ORG_0002.wikidata_id` y `LOC_0001.wikidata_id` están mal en
`jaime-cuevas-cv`**; el valor correcto, ya verificado de forma
independiente por el otro proyecto, es `Q775376`.

Esto es exactamente el mismo tipo de error que `AUDITORIA_DATASET_2026-12-21.md`
ya documentó una vez en este proyecto (`Q5918342`, un álbum musical
confundido con una organización, corregido en `[1.3.0]`) — y es también la
razón concreta por la que la ausencia de un campo `estado_verificacion`
(que Maturana sí tiene, ver §1) no es un capricho metodológico: sin él, un
QID nunca verificado y uno ya comprobado se ven idénticos en el esquema.

**No corregí este valor en este diagnóstico** porque el encargo de esta
sesión fue explícitamente comparar, no editar datos; queda como hallazgo
accionable (ver §4 y la pregunta al final de este documento).

### 3.2 `tesauro_conceptos.esquema_clasificacion`: el mismo antipatrón que Maturana ya resolvió

`esquema_clasificacion` en `data/csv/tesauro_conceptos.csv` es una columna
de texto libre con **20 valores distintos** (`Políticas Culturales`,
`Museología Crítica`, `Arquitectura de Datos`, etc.), sin tabla propia ni
FK. Es el mismo caso que la propia `MATRIZ_CONTRASTE_3FN_MATURANA.md §2.A`
de Maturana identificó y cerró como hallazgo `H6`, extrayendo
`tesauro_esquemas`/`tesauro_facetas` de su `tesauro_conceptos`. No es un
hallazgo nuevo de método (`BIBLIOGRAFIA_FUNDAMENTOS.md §3` ya prioriza
"SKOS real" para este mismo campo), pero el contraste con un proyecto
hermano que ya lo resolvió da una plantilla concreta en vez de abstracta.

### 3.3 Entidades reales que conectan ambos proyectos (no solo tipos de tabla comparables)

- **`ORG_0002` (MNBA) ≈ `ORG_0000001`**: con alta probabilidad la misma
  institución real (mismo nombre, misma ciudad), aunque cada proyecto la
  modela con su propio ID y, hasta corregir §3.1, con QIDs de Wikidata
  distintos y uno de ellos erróneo.
- **Jaime Arnaldo Cuevas Pérez**: es `PER_0001` (sujeto) en este proyecto,
  y aparece en **todas** las filas de `coleccion_maturana` como
  `revisado_por = "Jaime Cuevas"` — pero no como una fila `PER_` dentro de
  Maturana. Es coherente con el principio de esa base de que quien cura el
  dataset no es un actor histórico del dataset.
- **Fuentes bibliográficas compartidas**: ya formalmente cruzadas, no por
  este diagnóstico sino desde antes, vía `bibliografia_central` por hash
  SHA-256 — `data/fuentes_del_proyecto.csv` de este proyecto ya cataloga
  12+ fuentes con la etiqueta `maturana` (CIDOC CRM 7.1.3, VRA Core 4.0,
  Getty TGN, Hjørland 2013, Centelles & Ferran-Ferrer 2025, HerStory-NeSyAI,
  Linked Data Design Issues, MetaCRM/DAACH). Lo que **no** está cruzado es
  el dato factual (personas, organizaciones, lugares) — solo la
  bibliografía teórica.

---

## 4. Recomendaciones, de mayor a menor impacto

Mismo criterio que `BIBLIOGRAFIA_FUNDAMENTOS.md §3`: priorizadas por
impacto estructural, no todas igual de urgentes, y ninguna implica copiar
el aparato completo de Maturana sin adaptarlo al dominio de este proyecto.

1. **Corregir `Q1138865` → `Q775376`** en `ORG_0002` y `LOC_0001` (§3.1).
   Hallazgo concreto, verificado, de bajo riesgo de corregir.
2. **Disparador de integridad referencial para `relaciones_grafo_lod`**
   (`id_origen`/`id_destino`), análogo a `trg_cita_entidad_existe_ins/upd`
   de Maturana: hoy la única protección es el loader Python; un trigger
   SQLite protegería también cualquier edición directa de la base.
3. **Un `estado_verificacion` ligero para `wikidata_id`/`orcid`** (algo
   como `verificado`/`sin_verificar`/`descartado` + fecha), sin replicar
   todo `personas_autoridades`: dado que este proyecto ya tuvo dos QIDs
   falsos (`Q5918342`, `Q1138865`), un campo que distinga "nunca
   comprobado" de "comprobado" evitaría que el próximo QID inventado pase
   desapercibido otra vez.
4. **Extraer `tesauro_conceptos.esquema_clasificacion` a una tabla propia**
   (`tesauro_esquemas` o similar), ya priorizado en
   `BIBLIOGRAFIA_FUNDAMENTOS.md §3` por otra vía; este contraste aporta el
   patrón concreto a imitar (§3.2).
5. **Si se quiere declarar formalmente que `ORG_0002` = `ORG_0000001`**,
   documentarlo a mano (nunca automatizado) en algún registro análogo a
   `cruce_proyectos` de Maturana — que hoy solo cubre personas, no
   organizaciones, así que haría falta una tabla equivalente si se
   quisiera este vínculo con la misma gobernanza que usa el proyecto
   hermano.
6. **Importar el TBox de CIDOC-CRM como datos** (`modelo/crm/crm_7_1_3_*.csv`
   de Maturana, derivado de la misma fuente `CIDOC CRM v7.1.3` ya
   catalogada en `data/fuentes_del_proyecto.csv` de este proyecto) en vez
   de mantener el cruce de `MODELO_ENTIDAD_RELACION.md §3` solo en prosa,
   si en algún momento se necesita validar el crosswalk por consulta en
   vez de por lectura humana.
7. **No adoptar** el aparato completo de certeza dual + `citas` por campo:
   es la decisión correcta de Maturana para reconstruir hechos en disputa
   de fuentes secundarias de un historiador del siglo XIX, pero no aporta
   valor evidencial proporcional en la autobiografía de datos de una
   persona viva que es a la vez sujeto y autora del dataset.

---

## 5. Pregunta abierta

¿Corrijo ahora el `wikidata_id` de `ORG_0002` y `LOC_0001` (§3.1,
`Q1138865` → `Q775376`), documentándolo en `data/reportes/` y en el
`CHANGELOG.md` con el mismo tratamiento que recibió `Q5918342` en
`[1.3.0]`? Es el único hallazgo de este diagnóstico que toca datos en vez
de solo estructura, y el encargo de esta sesión fue comparar, no editar.
