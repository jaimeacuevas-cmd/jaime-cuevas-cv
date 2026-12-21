# Auditoría de línea base del dataset maestro (21/12/2026)

Línea base previa a la migración a SQLite (ver `BIBLIOGRAFIA_FUNDAMENTOS.md` y el historial de decisiones en `CHANGELOG.md [1.3.0]`). Metodología: lectura directa de `data/CV_Dataset_Maestro_Jaime_Cuevas.xlsx` y de `scripts/etl/*.py` con Python (`openpyxl`), no inferencia. Cada cifra es reproducible con los fragmentos de código citados.

## 1. `predicado_cidoc` corrupto en `Relaciones_Grafo_LOD`

**94 de 324 filas (29 %)** tienen en `predicado_cidoc` un valor que no es un predicado válido (`crm:`/`schema:`/`skos:`/`dcat:`/`rdfs:`).

Diagnóstico exacto tras inspeccionar `id_destino` de esas mismas filas: **93 de las 94 son un desplazamiento de columna** — el predicado real quedó escrito en `id_destino` y el identificador del destino real quedó escrito en `predicado_cidoc`. Ejemplo (`REL_0078`): la fila dice `id_origen=PER_0022, predicado_cidoc=PRJ_0009, id_destino=crm:P11_had_participant`; la relación real es `PER_0022 —crm:P11_had_participant→ PRJ_0009`. Verificado en las 93 filas: tras intercambiar ambas columnas, el 100 % queda con un predicado válido y un `id_destino` con prefijo de entidad reconocido (`PER_/ORG_/LOC_/EXP_/CAR_/PRJ_/EDU_/PUB_/COM_/DIG_/CON_`). La fila restante (`REL_CUSTOM_003`) no es un error: usa `rdfs:seeAlso`, un predicado válido que mi primer chequeo no había incluido en la lista blanca.

**Por qué nadie lo había visto**: `scripts/etl/transformation.py::DataTransformer._transform_links` (línea ~411) valida que `source`/`target` *no* sean accidentalmente un predicado, pero nunca valida el contenido de `predicado_cidoc` en sí. Las 93 filas se descartan en `logger.warning` (nunca persistido) y por eso **no llegan a `graph_data.json`/`.ttl`** — el grafo público queda protegido de la corrupción, pero a costa de perder en silencio el 29 % de las relaciones del dataset maestro. Confirmado en `data/graph_data.json`: de 324 filas crudas en `Relaciones_Grafo_LOD`, solo 231 sobreviven como `link` con `_sheet_name == "Relaciones_Grafo_LOD"`.

→ **Corrección**: 100 % mecánica (intercambiar las dos columnas en las 93 filas), sin necesidad de reconstruir intención — a diferencia de los errores de `coleccion_maturana`, aquí no hace falta releer ninguna fuente externa.

## 2. Columnas gemelas `ano` / `año`

**231 de 324 filas (71 %)** tienen valores distintos entre `ano` y `año`. Desglose exacto:
- 226 filas: `año` vacío, `ano` con el valor real (columna `año` es un duplicado muerto).
- **5 filas: `ano` vacío, `año` con el valor real** — estas 5 pierden su año hoy mismo, porque `transformation.py` línea 439 solo lee `row.get('ano')`.
- 0 filas con ambas columnas pobladas y en conflicto real.

→ **Corrección**: también 100 % mecánica — `COALESCE(ano, año)` y eliminar la columna duplicada; nadie pierde información y las 5 filas afectadas recuperan su año.

## 3. Variantes de predicado no controladas

`crm:P129_is_subject_of` (16 filas) vs `crm:P129_subject_of` (13 filas): mismo predicado, dos grafías. Se fija `crm:P129i_is_subject_of` como forma canónica (consistente con el resto del dataset, que ya usa el sufijo `i` para la propiedad inversa en `crm:P14i_performed`).

## 4. Campos aplanados (violación de 1FN)

- `Publicaciones.coautores_editores`: **15 de 18 filas (83 %)** tienen 2+ valores separados por `|` en una sola celda.
- `Exposiciones_Curadurias.id_co_curadores`: 29 de 30 filas. `id_artistas_involucrados`: 30 de 30 filas.

→ Pasan a tablas de unión N:M (`publicaciones_autores`, `exposiciones_cocuradores`, `exposiciones_artistas`) en la Fase 1/2.

## 5. Bloque geoespacial duplicado en 7 hojas

Las columnas `nodo_origen, coordenadas_origen, nodo_destino, coordenadas_destino, tipo_geometria, escala_territorial, concepto_espacial` están copiadas idénticas en `Formacion_Academica`, `Trayectoria_Laboral`, `Publicaciones`, `Exposiciones_Curadurias`, `Proyectos_y_Fondos`, `Medios_y_Congresos` y `Portafolio_Digital_Web` (7 hojas). Candidato directo a una sola tabla `eventos_geograficos` con FK polimórfica (mismo patrón que `FUENTES_CITAS` en `bibliografia_central`/`coleccion_maturana`).

## 6. Columnas gemelas en `Lugares_y_Sedes`

`wikidata_id` y `wikidata` coexisten en la misma hoja sin que el diccionario de datos explique la diferencia.

## 7. Ausencia de pruebas automatizadas

`find . -iname "*test*"` no devuelve nada; `requirements.txt` no incluye `pytest`. Los únicos controles existentes son `scripts/audit_phase*.py`, `scripts/validate_data_sync.py` y `scripts/etl/validation.py::DataValidator` (formato de ID, ORCID, Q-ID de Wikidata, coordenadas, integridad referencial, duplicados) — ninguno cubre vocabulario de predicados ni columnas duplicadas.

## 8. IDs duplicados y filas con columnas desplazadas (hallazgo durante la Fase 2)

Al escribir `scripts/migrar_xlsx_a_sqlite.py` añadí un chequeo genérico de unicidad de ID por hoja (no estaba en el alcance original de esta auditoría) y apareció:

- **`ORG_0038` está asignado a dos organizaciones distintas** en `Organizaciones`: una fila completa ("PUDU. Cultural Data Lab", sigla `ISL` — sigla que no le corresponde, indicio de que esta fila se mezcló con otra) y una fila vacía (solo `ciudad=Santiago, pais=Chile, wikidata_id=[N/A]`). Tres registros de otras hojas usan `ORG_0038` para cosas que leídas en su campo de texto libre son claramente la **otra** organización: `Formacion_Academica.EDU_0016` e `Lugares_y_Sedes.LOC_0047` dicen `institucion`/`toponimo = "Instituto de Seguridad Laboral (ISL)"`, mientras que `Trayectoria_Laboral.CAR_0012` dice `institucion = "PUDU. Cultural Data Lab"`. Son dos entidades reales distintas compartiendo un ID por error de digitación — no es seguro decidir automáticamente cuál de las dos filas de `Organizaciones` es la "correcta" para ese ID.
- **`DIG_0006` también está duplicado** en `Portafolio_Digital_Web`: una fila limpia ("Monvoisin: huellas territoriales de un artista", StoryMaps) y una segunda fila con **valores desplazados de columna** (`nombre_proyecto` contiene una URL, `impacto_o_descripcion` contiene `ORG_0002`, `id_organizacion_asociada` contiene lo que parecen ser palabras clave, etc.) que en realidad describe el catálogo **QUINSAC**, confirmado de forma cruzada por `Relaciones_Grafo_LOD.REL_310`: `"Proyecto Monvoisin genera producto digital QUINSAC"` apuntando también a `DIG_0006`. QUINSAC necesita su propio ID (p. ej. `DIG_0012`); no es seguro reconstruir esa fila por intuición.
- **`Exposiciones_Curadurias.EXP_0006`** tiene en `id_organizacion_sede` dos URLs de prensa en vez de un ID de organización (el campo real de la sede, `institucion_lugar`, sí está bien poblado).

→ **Tratamiento inicial en la migración** (nunca en silencio, nunca adivinado): el chequeo genérico de unicidad de ID excluyó de la carga a SQLite **ambas** filas de todo ID duplicado — no elige una arbitrariamente — y las volcó completas en `data/reportes/ids_duplicados.csv`. El chequeo genérico de FK no resuelta (valor que no existe en el universo de IDs real) dejó la columna FK en `NULL` en vez de insertar basura, preservando el campo de texto libre ya existente (`institucion`, `institucion_lugar`), y registró el valor original descartado en `data/reportes/fk_invalida.csv`. El caso `EXP_0006` (URLs de prensa en `id_organizacion_sede`) queda así en estado "pendiente de revisión humana" — el mismo estado que `coleccion_maturana` usó para sus 16 fichas con error (`pendiente_revision_humana` en vez de "revisada") — y no bloquea el resto de la migración.

### 8.1 Resolución de `ORG_0038` y `DIG_0006` (corrección directa en el `.xlsx`, 21/12/2026)

Por instrucción explícita del usuario se corrigieron ambos casos directamente en `data/CV_Dataset_Maestro_Jaime_Cuevas.xlsx` (backup previo: `data/CV_Dataset_Maestro_Jaime_Cuevas.xlsx.bak_pre_org0038_dig0006_fix`, eliminado tras verificar). Script usado: ver historial de commits (`scripts/` no lo conserva porque es una corrección puntual de datos, no un paso repetible del pipeline).

**`ORG_0038` → se separó en dos organizaciones:**
- `ORG_0038` se queda con "PUDU. Cultural Data Lab" (su `nombre_oficial`, `tipo_institucion` y `url_oficial` ya eran correctos). Se le quitó la `sigla='ISL'` (pertenecía a la otra organización) y el `wikidata_id='Q5918342'`.
- Se creó `ORG_0044` = "Instituto de Seguridad Laboral", con `sigla='ISL'`, `tipo_institucion='Organismo Gubernamental'` (dato tomado de `Lugares_y_Sedes.LOC_0047.tipo_lugar='Sede Gubernamental'`, ya presente en el propio xlsx) y `url_oficial='https://isl.gob.cl'` (tomado de `Formacion_Academica.EDU_0016.url_institucional_programa`, también ya presente en el xlsx).
- **Hallazgo adicional durante la corrección**: `wikidata_id='Q5918342'` (compartido por la fila `ORG_0038` original y por `Lugares_y_Sedes.LOC_0047`) se verificó contra la API pública de Wikidata (`https://www.wikidata.org/wiki/Special:EntityData/Q5918342.json`) y **no corresponde a ninguna de las dos organizaciones**: es el álbum "How the Great Have Fallen" de la banda Raging Speedhorn. Se limpió en ambos lugares (`ORG_0038` y `LOC_0047`) en vez de reasignarlo — no hay evidencia de cuál sería el QID correcto para ninguna de las dos entidades, así que se deja en blanco en lugar de inventarlo.
- Repunteados a `ORG_0044`: `Formacion_Academica.EDU_0016.id_organizacion`, `Lugares_y_Sedes.LOC_0047.parent_org_id`, `Relaciones_Grafo_LOD.REL_0063.id_destino` (los tres describían al Instituto de Seguridad Laboral, no a PUDU). `Trayectoria_Laboral.CAR_0012.id_organizacion` se quedó en `ORG_0038` (correcto, es PUDU).

**`DIG_0006` → se separó en dos productos digitales:**
- `DIG_0006` se queda con "Monvoisin: huellas territoriales de un artista" (StoryMaps), sin cambios.
- Se creó `DIG_0016` = QUINSAC, reconstruyendo sus 9 valores desplazados por columna. Reconstrucción con evidencia cruzada (alta confianza): `url_plataforma_web='https://quinsac.mnba.gob.cl/'`, `id_organizacion_asociada='ORG_0002'` e `institucion_o_url='Museo Nacional de Bellas Artes (MNBA)'` (el ID y el nombre de MNBA viajaban juntos pero en las columnas equivocadas), `nombre_proyecto='QUINSAC: Catálogo Razonado Transnacional Monvoisin en América'`, `tipo_proyecto='Catálogo digital | Base de datos | Plataforma de investigación'`. **Dos valores no tenían una columna propia en este esquema** (no existe campo de año ni de palabras clave en `Portafolio_Digital_Web`): el año `2017` y la etiqueta `"Proyecto Monvoisin en América | Investigación histórico-artística transnacional"` — ambos se preservaron, señalados como tales, dentro de `impacto_o_descripcion` en vez de perderse o inventarles una columna. `repo_o_sparql_url` y los campos geoespaciales quedaron en blanco (QUINSAC es un catálogo/base de datos, no un lugar geolocalizado como el StoryMaps de `DIG_0006`; no hay evidencia de un repo/SPARQL propio).
- Repunteado a `DIG_0016`: `Relaciones_Grafo_LOD.REL_310.id_destino` (describe "Proyecto Monvoisin genera producto digital QUINSAC"). `Relaciones_Grafo_LOD.REL_0003.id_destino` se quedó en `DIG_0006` (correcto, describe el StoryMaps).

**Verificación post-corrección**: `scripts/migrar_xlsx_a_sqlite.py` → `ids_duplicados.csv: 0 filas` (antes: 4); `fk_invalida.csv: 1 fila` (el caso `EXP_0006`, no relacionado, sigue pendiente de revisión humana); `organizaciones: 44` (antes 42, ahora sin exclusiones). `scripts/build.py` + `python3 -m pytest tests/ -v`: 25 tests verdes, auditoría con 0 issues, `Relaciones_Grafo_LOD: 324 → 324 (0.0 % loss)`.

## 9. 1FN pendiente y modelo entidad-relación incompleto (hallazgo previo a `[1.4.0]`, 21/12/2026)

La migración `[1.3.0]` a SQLite resolvió FKs reales y vocabulario de predicados, pero dejó dos cosas sin terminar, encontradas al auditar `db/schema.sql` y `db/jaime_cuevas.db` directamente antes de empezar la reestructuración a `actividades` (ver `MODELO_ENTIDAD_RELACION.md`):

- **Campos `\|`-separados que la migración anterior no tocó** (solo había normalizado coautores/co-curadores/artistas): `tesauro_conceptos.terminos_alternativos` 21/21 (100%), `trayectoria_laboral.competencias_y_herramientas` 17/17 (100%), `publicaciones.palabras_clave` 18/18 (100%), `exposiciones_curadurias.palabras_clave_curatoria` 29/29 (100%), `eventos_geograficos.concepto_espacial` 103/137 (75%), `portafolio_digital.tipo_proyecto` 5/11 (45%), `eventos_geograficos.escala_territorial` 22/137 (16%), `trayectoria_laboral.logros_destacados` 3/17 (18%).
- **Grupo repetido disfrazado de columnas separadas**: `personas.linkedin_url`/`academia_edu_url`/`google_scholar_url`/`arteinformado_url`/`github_url` — 42/43 personas (98%) tienen 2 o más de estas 5 columnas pobladas. Misma violación de 1FN que un campo `\|`, solo que expandida horizontalmente.
- **Redundancia 3FN nueva, no vista en `[1.3.0]`**: `exposiciones_curadurias.ano` es 100% derivable del año de `fecha_inicio` (verificado: 0 de 30 filas con discrepancia) — columna muerta, igual que `ano`/`año` en `Relaciones_Grafo_LOD` en la auditoría original.
- **7 tablas de "evento biográfico" (no 6 — `publicaciones` se había omitido de esa cuenta en la auditoría original), todas instancias de `E7_Activity` en CIDOC-CRM**, repitiendo la misma forma (agente, institución con rol, período, título, descripción, URL) bajo nombres de columna distintos por hoja, sin ningún documento que declarara las cardinalidades de sus FKs ni su cruce a clases/propiedades CRM.
- **`relaciones_grafo_lod` duplica, en una parte de sus 324 filas, información que ya queda implícita en las FKs estructurales** una vez existe `actividades.id_agente` y un lugar estructural por actividad — riesgo real de desincronización entre la tabla de relaciones mantenida a mano y la estructura relacional.

### 9.1 Corrección metodológica: verificar la redundancia fila por fila, no por el nombre del predicado

Una primera estimación clasificó como "redundante" a todo `crm:P14i_performed`/`crm:P14_carried_out_by` (121 filas) y `crm:P7_took_place_at` (18 filas) por el solo nombre del predicado — 139/324 (43%). Al implementar la derivación automática (Fase 4 de la migración `[1.4.0]`) se verificó **cada fila, una por una**, contra las columnas estructurales reales de `actividades`, y esa estimación resultó incorrecta: solo **45 de las 121** `P14i_performed`/`P14_carried_out_by` coinciden exactamente con `actividades.id_agente` (las otras 76 son relaciones persona↔organización, persona↔persona o actividad↔persona en sentido inverso, sin equivalente estructural — p. ej. `PER_0001 → ORG_0001`); y solo **2 de las 18** `P7_took_place_at` coinciden con el `id_organizacion` (rol `sede`) de la actividad (las otras 16 apuntan a lugares que `formacion_academica`, `proyectos_y_fondos` y `medios_y_congresos` nunca tuvieron como columna FK propia). **Cifra corregida: 47/324 (15%) se derivan automáticamente, 277/324 (85%) quedan editables** — ver el detalle completo, predicado por predicado, en `MODELO_ENTIDAD_RELACION.md §4`. Se documenta este error de estimación inicial, y su corrección, en vez de dejar la cifra original sin corregir: es el mismo principio que esta auditoría aplica al dataset — ningún chequeo por nombre/forma reemplaza verificar el dato real.

Hallazgo adicional de esta verificación: `REL_314` (`CAR_0017 --crm:P14i_performed--> EXP_DESACATOS`) referencia un ID no estándar (`EXP_DESACATOS`) que no existe en `exposiciones_curadurias`. Hay una exposición real llamada "Desacatos: Serie de obras de Laura Rodig" (`EXP_0014`), pero su sede (`ORG_0001` = Museo de Arte Contemporáneo) no coincide con la institución que menciona `CAR_0017.logros_destacados` (Museo Nacional de Bellas Artes, para la exposición "Desacatos. Prácticas artísticas femeninas 1835-1938") — **no hay evidencia suficiente para asumir que son la misma exposición**, así que no se corrige por intuición: `scripts/migrar_csv_a_sqlite.py` lo excluye y lo registra en `data/reportes/relaciones_lod_invalidas.csv`, pendiente de revisión humana (misma política que `ORG_0038`/`DIG_0006` antes de corregirse).

→ **Tratamiento**: ver `[1.4.0]` en `CHANGELOG.md` y `MODELO_ENTIDAD_RELACION.md` completo — unificación de las 7 tablas en `actividades` + extensiones, nuevas tablas de unión para cada campo `\|` listado arriba, `personas_identificadores`, eliminación de `exposiciones_curadurias.ano`, y derivación automática verificada (15%, no 43%) de `relaciones_grafo_lod`.

## 10. Wikidata QIDs fabricados/erróneos y falta de estado de verificación (hallazgo durante la comparativa con `coleccion_maturana`, 21/12/2026)

`DIAGNOSTICO_COMPARATIVO_COLECCION_MATURANA.md` comparó este dataset contra el esquema 3FN de `coleccion_maturana` (37 tablas, mismo dominio: colecciones/trayectorias de arte del siglo XIX-XX) y encontró que ese proyecto hermano ya resuelve algo que este dataset no tenía: cada identificador externo (`personas_autoridades`, `organizaciones_autoridades`) lleva un `estado_verificacion` (`verificado`/`sin_verificar`/`descartado`) — es decir, declara explícitamente si alguien comprobó el dato contra la fuente, en vez de asumir que todo `wikidata_id` poblado es correcto. Este dataset no tenía ese campo: `personas.wikidata_id` (22/43), `personas.orcid` (39/43, 35 de ellas sentinela `[N/A]`), `organizaciones.wikidata_id` (37/44) y `lugares.wikidata_id`/`geonames_id` (53/65, 57/65) se cargaban como si todos estuvieran verificados, sin distinción.

Al revisar por duplicados antes de adoptar el patrón de Maturana (mismo criterio que ya detectó `ORG_0038`/`DIG_0006` en la Fase 2: un ID repetido es indicio de error, no de coincidencia), aparecieron **2 pares de QIDs duplicados en `lugares.wikidata_id`**: `Q232438` (`LOC_0003` y `LOC_0048`) y `Q2931448` (`LOC_0022` y `LOC_0030`). Sumado al QID ya señalado en el diagnóstico comparativo (`Q1138865`, compartido por `ORG_0002` y `LOC_0001`), se verificaron **los 4 en vivo contra la API pública de Wikidata** (`https://www.wikidata.org/w/api.php` y `/wiki/Special:EntityData/{QID}.json`, mismo método que ya había detectado `Q5918342` en `[1.3.0]` §8.1):

| QID descartado | Label real (Wikidata) | Descripción (Wikidata) | Filas afectadas |
|---|---|---|---|
| `Q1138865` | Cranes | banda musical (instance of Q215380) | `ORG_0002` (MNBA), `LOC_0001` (sede MNBA) |
| `Q232438` | unión gap (gap junction) | término de biología celular | `LOC_0003`, `LOC_0048` |
| `Q2931448` | CHMP-FM | estación de radio de Montreal | `LOC_0022`, `LOC_0030` |

De los 4, solo `Q1138865` tenía reemplazo verificable: `Q775376` ("Museo Nacional de Bellas Artes"), confirmado cruzando contra el registro ya verificado de la misma institución en `coleccion_maturana/data/3fn/organizaciones_autoridades.csv` (`ORG_0000001`, verificado allí el 2026-12-15). `Q232438` y `Q2931448` quedan **descartados sin reemplazo** — no hay evidencia suficiente para adivinar el QID correcto de `LOC_0003`/`LOC_0048`/`LOC_0022`/`LOC_0030`, así que se marcan `pendiente de revisión humana` en vez de inventar un valor (mismo criterio que `EXP_0006` en §8 y `EXP_DESACATOS` en §9.1).

**Limitación honesta, no resuelta en esta pasada**: tras estas 4 verificaciones más una quinta (`Q775376`), la API de Wikidata empezó a responder `403 Forbidden` y luego `429 Too Many Requests` a este contenedor, incluso tras esperas de 45-60s y reintentos individuales. Esto impidió verificar en vivo el resto de los QIDs distintos del dataset. **No se afirma que el resto esté verificado**: toda fila migrada que no está en la tabla de arriba queda con `estado_verificacion='sin_verificar'` en las nuevas tablas de autoridades (§ siguiente), que es el estado honesto — no "verificado" por omisión, ni "descartado" sin evidencia.

→ **Tratamiento** (ver `CHANGELOG.md [1.5.0]` y `MODELO_ENTIDAD_RELACION.md`): se creó `personas_autoridades`/`organizaciones_autoridades`/`lugares_autoridades`, adaptando el patrón de Maturana (tabla separada por entidad, en vez de columnas directas, para soportar historial: un identificador descartado convive con su reemplazo verificado en la misma tabla, algo que una columna directa no permite sin perder el valor anterior). Un índice único parcial (`WHERE estado_verificacion <> 'descartado'`) garantiza como máximo un identificador *vigente* por entidad y fuente, aunque pueda haber varios *históricos* (descartados). `wikidata_id`/`orcid`/`geonames_id` salieron de `personas`/`organizaciones`/`lugares` como columnas directas; `SQLiteReader.read_all_sheets()` los reconstruye por `LEFT JOIN` implícito (diccionario en memoria) excluyendo las filas `descartado`, para que el grafo final siga mostrando el identificador vigente de cada entidad sin que el pipeline tenga que conocer el detalle de la tabla de autoridades.

### 10.1 Segunda ronda (21/12/2026, misma tarde): 2 QID más erróneos y 3 reutilizaciones no detectadas por el primer chequeo

El usuario, al revisar el tratamiento anterior, pidió explícitamente (a) seguir verificando el resto de los QIDs más tarde, espaciando las consultas, y (b) señaló que el diseño de `*_autoridades` se había contrastado contra `coleccion_maturana` pero no contra la bibliografía que el propio proyecto ya tiene adoptada (`BIBLIOGRAFIA_FUNDAMENTOS.md`, `data/fuentes_del_proyecto.csv`) — ver `MODELO_ENTIDAD_RELACION.md §6.1` para esa parte.

Al investigar la segunda pregunta se encontró que el primer chequeo de duplicados había sido **demasiado estrecho**: solo comparó `wikidata_id` *dentro de* `lugares`, nunca contra `organizaciones` ni `personas`. Verificando en vivo un QID sin duplicado interno visible (`Q3329153`, asignado a `ORG_0001` = Museo de Arte Contemporáneo), resultó ser **otro QID erróneo**: "musée Eugène-Camoreyt de Lectoure", un museo francés real sin relación con el MAC. Buscando ese mismo QID en el resto del dataset apareció también en `LOC_0002` (la sede física del MAC) — el mismo patrón de error que `Q1138865`/MNBA, no detectado antes por no cruzar tablas. Una segunda comprobación, de `Q328` en `ORG_0017` (Wikimedia Argentina), confirmó un **sexto QID erróneo**: "English Wikipedia", sin relación con Wikimedia Argentina — la API bloqueó (`HTTP 429`) la búsqueda del reemplazo antes de completarse.

Auditando entonces, sin nuevas consultas a la API, la reutilización de los 3 QID *ya* confirmados como erróneos en la primera ronda (`Q1138865`, `Q232438`, `Q2931448`) contra las tres tablas completas (no solo `lugares`), aparecieron **2 reutilizaciones más**: `Q232438` (gap junction) también en `ORG_0003` (Universidad de Chile) y `Q2931448` (CHMP-FM) también en `ORG_0025` (Corporación Cultural CCU). Ninguna de las dos necesitó una nueva llamada a la API: el QID ya estaba confirmado como incorrecto en otra fila.

**Total acumulado tras esta segunda ronda: 8 QID distintos verificados en vivo contra la API** (`Q1138865`, `Q775376`, `Q232438`, `Q2931448`, `Q3329153`, `Q328`, más `Q5918342` de `[1.3.0]` — y `Q775376` cuenta dos veces como verificado, no como erróneo), de los cuales **6 resultaron erróneos** (todos menos `Q5918342`/`Q775376`, que fueron, respectivamente, descartado en `[1.3.0]` y el reemplazo correcto de `[1.5.0]`); **9 filas descartadas en total** en `*_autoridades` tras sumar las reutilizaciones. **Cifra de pendientes corregida: 100 filas `sin_verificar` de fuente `wikidata`** (no ~78 como se había estimado en la primera pasada: esa cifra no contaba que `personas_autoridades` sí tiene 21 QIDs de Wikidata poblados, pese a que `scripts/etl/transformation.py` nunca los expone en el grafo de Agentes — línea `'wikidata': None,  # Persons never have Wikidata QID`, decisión previa a esta sesión, no corregida aquí).

Dada la tasa de error encontrada al verificar QID *sin* duplicado aparente (2 de 2 comprobados en esta ronda resultaron erróneos), **no hay base para asumir que el resto del dataset tiene una tasa de error menor** solo por no estar duplicado. Se trata este hallazgo como evidencia de que la verificación debe continuar de forma sistemática, no solo disparada por duplicados.

→ **Tratamiento**: `scripts/verificar_autoridades_wikidata.py` (nuevo) descarga evidencia (label/descripción/P31 de Wikidata) en lotes de 6 QID por ejecución — nunca decide por sí solo si un QID es correcto, solo reúne evidencia para que se decida con criterio ("nunca adivinado") — y una tarea programada (`trig_01AMhbbae3i3G1YyyqMaTyB5`, cada 2 horas) la ejecuta, aplica los casos con evidencia clara, corre la suite de pruebas y el build, y commitea el progreso, hasta agotar la cola de 100 filas pendientes o hasta que el usuario la detenga.

## 11. Incumplimiento de EDTF en campos de periodo y coma sin escapar en `fuentes_del_proyecto.csv` (hallazgo tras revisar qué más indica la bibliografía, 21/12/2026)

Al revisar qué más era pertinente de la bibliografía ya adoptada (`BIBLIOGRAFIA_FUNDAMENTOS.md`), se leyó la ficha sellada de LOC EDTF 2019 (`fichas_base/37411c18f3fd_LOC_EDTF_2019.md`, citada en `data/fuentes_del_proyecto.csv` desde `[1.4.0]` para "sustituir fechas en texto libre... por EDTF en ano/fecha_exacta"), y se encontró que ese reemplazo nunca se había completado: tres campos de fecha usaban un guion simple (`YYYY-YYYY`, `YYYY-presente`) como separador de rango, que **no es sintaxis EDTF válida** — EDTF Level 0/1 usa `/` como separador de intervalo (`2008/2011`) y `..` para un extremo abierto (`1989/..`), reservando el guion para los componentes internos de una sola fecha (`2005-09-24`).

Medido contra los datos reales:

| Campo | Filas con rango no-EDTF | Ejemplo |
|---|---|---|
| `personas.periodo_actividad` | 28/43 (65%; el resto son años sueltos o etiquetas no-fecha como "Contemporánea") | `'1794-1870'`, `'1989-presente'` |
| `relaciones_grafo_lod.anio_edtf` | 17/115 valores distintos | `'2005-2010'`, `'2017-2025'` |
| `actividades.periodo_inicio` (con `periodo_fin` vacío) | 7 filas (`PUB_0017`, `PRJ_0008`, `PRJ_0008_N01..N04`, `PRJ_0015`) | `'2014-2017'` con `periodo_fin=''` |

Para `actividades`, el esquema ya provee `periodo_inicio`/`periodo_fin` como columnas separadas — el defecto no era de sintaxis EDTF sino que el rango completo se había cargado entero en `periodo_inicio`, dejando `periodo_fin` vacío. Se corrigió **dividiendo** esas 7 filas (p. ej. `PUB_0017`: `periodo_inicio='2014'`, `periodo_fin='2017'`), no reformateando un separador, porque ahí sí existe la columna correcta para el dato.

Para `personas.periodo_actividad` y `relaciones_grafo_lod.anio_edtf` (campos de una sola columna, sin un par inicio/fin disponible) se convirtió el separador: `YYYY-YYYY` → `YYYY/YYYY`, `YYYY-presente` → `YYYY/..` (notación EDTF para un intervalo abierto, reemplazando la palabra "open" de borradores previos de la especificación). Se verificó que `scripts/etl/transformation.py` solo consume estos valores a través de `normalize_period()` (para `periodo_actividad`, en `_transform_agent`) y como paso directo sin parseo (para `anio_edtf`, en el transform de relaciones) — `normalize_period()` se actualizó en consecuencia (`scripts/etl/utils.py`) para reconocer `/` como separador y `..` como extremo abierto.

**Hallazgo colateral, no corregido aquí**: `normalize_period(row.get('periodo'))` se invoca en `_transform_education`/`_transform_position`/`_transform_exhibition`/`_transform_project`, pero ninguna de esas filas trae una clave `'periodo'` (traen `periodo_inicio`/`periodo_fin` por separado) — esas 4 llamadas siempre devuelven `None`, con o sin este arreglo. Es un defecto preexistente, independiente del formato EDTF, que no se tocó en esta pasada por quedar fuera del pedido explícito ("corrige el EDTF").

Aparte, al revisar `data/fuentes_del_proyecto.csv` para esta misma pregunta, se encontró que **5 de sus 29 filas tenían una coma sin entrecomillar** dentro de `aplicacion_propuesta_en_jaime_cuevas_cv` (PROV-O, Linked Art "Objects - Aboutness", Centelles & Ferran 2024, Hjørland 2013, "El modelo relacional"), lo que rompía la alineación de columnas bajo un parser CSV estándar (`csv.DictReader` leía el inicio de `estado_ficha_base` como si fuera parte del campo anterior). Se corrigió entrecomillando esos 5 campos (y escapando la comilla interna de uno de ellos, que citaba literalmente `"palabras_clave"`). Al verificar la columna `estado_ficha_base` resultante contra el directorio real `bibliografia_central/fichas_base/` (verdad de base, por hash SHA-256), se encontró además que la fila de EDTF decía `sin ficha base (solo catalogado)` pese a que su ficha sí existe y está sellada (la misma citada arriba) — un desfase no relacionado con el bug de comillas, también corregido.

→ **Tratamiento**: ver `CHANGELOG.md [1.6.0]`. Pruebas de regresión nuevas: `tests/test_esquema_sqlite.py::test_periodos_no_usan_guion_crudo_como_separador_de_rango`, `tests/test_pipeline.py::test_periodo_actividad_edtf_se_parsea_correctamente`, `tests/test_pipeline.py::test_actividades_periodo_dividido_no_queda_como_rango_crudo`, `tests/test_fuentes_del_proyecto.py` (nuevo archivo, cubre la alineación de columnas de `fuentes_del_proyecto.csv`, sin cobertura previa).

## 12. UNE-ISO 25964-1 para el tesauro, SHACL para el TTL, y dos bugs preexistentes hallados al validar el TTL por primera vez con una librería RDF real (21/12/2026)

Siguiendo la propuesta de `BIBLIOGRAFIA_FUNDAMENTOS.md §3` (`[1.6.0]`), el usuario pidió empezar por dos ítems concretos: UNE-ISO 25964-1 para `tesauro_conceptos` y SHACL para `jaime_knowledge_graph.ttl`. Además pidió incorporar a la propuesta un ítem nuevo: auditar en detalle el cruce de clases/propiedades CIDOC-CRM ya adoptado (`MODELO_ENTIDAD_RELACION.md §3`), que nunca se había verificado contra la especificación primaria.

### 12.1 UNE-ISO 25964-1

`tesauro_conceptos.esquema_clasificacion` era una columna TEXT libre (21 filas, 21 valores distintos, sin tabla propia ni FK) — el mismo antipatrón de "columna libre sin FK" ya corregido antes para otros campos (`DIAGNOSTICO_COMPARATIVO_COLECCION_MATURANA.md §3.2`, patrón H6). Se extrajo a `tesauro_facetas` (21 facetas) con FK `tesauro_conceptos.id_faceta`. Se añadió también `tesauro_conceptos_relaciones(id_concepto, tipo_relacion CHECK IN ('jerarquica','asociativa'), id_concepto_relacionado)` para las dos relaciones de UNE-ISO 25964-1 que faltaban (la de equivalencia ya la cubre `tesauro_conceptos_alt_labels`) — **se deja con 0 filas**: no hay en ningún campo del dataset una indicación de qué conceptos se relacionan entre sí jerárquica o asociativamente, y poblarla habría significado inventar esas relaciones. Queda como un juicio editorial de Jaime, no algo que esta migración deba suponer ("nunca adivinado").

En el TTL, cada faceta se exporta como `skos:ConceptScheme` con `skos:prefLabel`, y cada `Concept` gana `skos:inScheme` (apuntando a su faceta) y `skos:altLabel` (ya existía el dato en `tesauro_conceptos_alt_labels`, pero nunca llegaba al grafo — ver 12.2).

### 12.2 Regresión hallada: `Concept.alt_terms` siempre `None` desde `[1.4.0]`

Al construir el nodo `Concept` para exponer la nueva faceta, se encontró que `alt_terms` ya venía siempre vacío. Causa: en `[1.4.0]`, `tesauro_conceptos.terminos_alternativos` se movió a su propia tabla (`tesauro_conceptos_alt_labels`), pero `SQLiteReader.read_all_sheets()` nunca se actualizó para reconstruirlo en el join de salida — exactamente la misma clase de bug ya corregida antes para `*_autoridades`/`personas_identificadores`, pero esta instancia nunca se había detectado porque ningún test comprobaba `alt_terms` directamente. Corregido con un nuevo método `SQLiteReader._conceptos()` que reconstruye `terminos_alternativos` (y ahora también `esquema_clasificacion`/`id_faceta`) en el join.

### 12.3 SHACL — y dos bugs de sintaxis Turtle hallados al parsear el TTL por primera vez

Antes de escribir las shapes SHACL, se intentó parsear `jaime_knowledge_graph.ttl` con `rdflib` como paso de sanidad — y falló. **Nadie había validado el TTL exportado con una librería RDF real antes de esta sesión**; la validación existente (`scripts/etl/validation.py::DataValidator`) solo corre sobre los diccionarios Python previos a la exportación, nunca sobre el archivo Turtle en sí. Dos defectos preexistentes, independientes de UNE-ISO 25964-1, salieron a la luz:

1. **Prefijo `dcat:` nunca declarado**: `predicados_permitidos.csv` incluye `dcat:produces` (1 link: `PRJ_0008 dcat:produces DIG_0016`), pero `scripts/etl/output_generator.py::generate_turtle()` nunca emitía el `@prefix dcat:` correspondiente — Turtle inválido (prefijo sin enlazar). Corregido añadiendo la declaración.
2. **`nombre_libre` tratado como si fuera un `id_agente` real**: al generar los enlaces implícitos Artistas→Exposición y Co-curadores→Exposición, el código trataba cada token de `actividades_agentes` separado por `|` como un ID de nodo del grafo, sin distinguir los casos donde no hay FK y el campo trae en su lugar un valor de respaldo en texto libre (`"[Varios]"`, `"53 Artistas emergentes UCH"`, `"Colección MUSAC"`). Esto producía un link con `source: "[Varios]"`, que en el TTL se exporta como `jc:[Varios]` — **no es un PNAME válido en Turtle** (los corchetes rompen la sintaxis), lo que impedía parsear el archivo completo, no solo esa entidad. Corregido filtrando a tokens que empiezan con `'PER_'`, siguiendo el mismo criterio ya usado en el archivo para `loc_origen_id.startswith('LOC_')`. Verificado contra los CSV: afecta exactamente 3 filas (`EXP_0004`, `EXP_0008`, `EXP_0012`); el conteo de links del grafo completo bajó de 878 a 875, coincidiendo exactamente con las 3 filas corregidas (sin pérdida de datos no relacionados).

Con ambos corregidos, `rdflib.Graph().parse(..., format='turtle')` pasa de fallar por completo a parsear 1826 triples correctamente.

Se escribió `data/shapes.ttl` con tres shapes (`jcs:EntidadConLabelShape`: toda entidad CIDOC/SKOS debe tener `rdfs:label`; `jcs:ConceptoConFacetaShape`: todo `skos:Concept` debe tener exactamente un `skos:inScheme` de clase `skos:ConceptScheme`; `jcs:FacetaConPrefLabelShape`: toda faceta debe tener `skos:prefLabel`), validado con `pyshacl.validate(inference='none')` — `conforms: True` contra el TTL ya corregido. Se verificó además que las shapes realmente detectan violaciones (no son vacuamente verdaderas): un `skos:Concept` de prueba sin `skos:inScheme` produce `conforms: False` con un `MinCountConstraintComponent` claro. La validación se integró en `scripts/build.py` como `[STAGE 6b]` (falla el build si el TTL no conforma) y se añadió `tests/test_pipeline.py::test_ttl_exportado_conforma_con_shacl_shapes` como regresión.

Deliberadamente fuera de alcance de esta pasada de SHACL (documentado en `data/shapes.ttl`, no implementado): validación del vocabulario de predicados permitidos y de coordenadas geográficas contra rangos válidos — "queda para una pasada posterior".

### 12.4 Hallazgo incidental: `crm:P108_has_produced` usado más ampliamente de lo que define CIDOC-CRM

Al tocar el cruce CIDOC-CRM de `MODELO_ENTIDAD_RELACION.md §3` para documentar el ítem nuevo de auditoría pedido por el usuario, un primer spot-check contra la ficha sellada de CIDOC-CRM v7.1.3 (`bibliografia_central/fichas_base/412af0e76420_cidoc_crm_version_7_1_3.md`, cita `CB_412af0e7_b27ad5cf`) encontró que `crm:P108_has_produced` se usa en 43 filas de `relaciones_grafo_lod` para `actividad→actividad` genérica (p. ej. `PRJ_0008→PUB_0001`, un proyecto que produce una publicación), pero la especificación define su dominio/rango como `E12_Production → E24_Physical_Human-Made_Thing`, más estrecho que el uso real. **No se corrige aquí** — la ficha sellada solo tiene 14 citas verificadas, no la especificación completa (234 páginas), así que una auditoría completa del resto de la tabla de cruce necesita primero decidir si se amplía la ficha o se acepta una lectura general explícitamente marcada como no verificada. Documentado como hallazgo abierto en `MODELO_ENTIDAD_RELACION.md §3` y como ítem 7 de `BIBLIOGRAFIA_FUNDAMENTOS.md §3`.

→ **Tratamiento**: ver `CHANGELOG.md [1.7.0]`.

## 13. CRMgeo para `Location`/`lugares` (21/12/2026)

Siguiendo con la propuesta de `BIBLIOGRAFIA_FUNDAMENTOS.md §3`, se implementó el ítem 3 (CRMgeo), verificándolo contra la ficha sellada `bibliografia_central/fichas_base/132e0b7ed904_CRMgeo_v2_0_1.md` (10 citas literales cotejadas por Jaime Cuevas) en vez de depender de una mención genérica del estándar.

La ficha confirma (`CB_132e0b7e_a4458691`): "Making wgs84:Point (from the Basic Geo Vocabulary, WGS84 lat/long) a subclass of SP6 Declarative Place allows the use of the wgs84 properties 'lat' and 'long'." Esto permite tratar cada `Location` que ya trae coordenadas como un `crmgeo:SP6_Declarative_Place` realizado directamente como `geo:Point` (el mismo vocabulario Basic Geo WGS84 que el proyecto ya usaba para `geo:lat`/`geo:long`), sin crear un nodo de geometría aparte.

Para el sistema de referencia, la ficha también confirma (`CB_132e0b7e_9fd8caf0`): "SP4 Spatial Coordinate Reference Systems have a validity for a certain spatial extent... If there is a standardised identifier system available, such as EPSG codes, it should be used." Se declaró una única instancia `jc:SRS_EPSG_4326 a crmgeo:SP4_Spatial_Coordinate_Reference_System`, compartida por todos los puntos del grafo (todas las coordenadas del dataset son WGS84/EPSG:4326). El enlace de cada punto a esta instancia usa `crmgeo:Q9_place_is_expressed_in_terms_of` (dominio SP6, rango SP4) — esta propiedad concreta **no es una de las 10 citas literales selladas** de la ficha, sino que se tomó de `coleccion_maturana/modelo/crm/crmgeo_2_0_1_propiedades.csv`, una extracción mecánica y completa del documento primario hecha por un proyecto hermano del mismo ecosistema bibliográfico (nivel de confianza distinto, más alto que "conocimiento general" pero menor que una cita cotejada palabra por palabra por Jaime); su *scope note* ("This property defines the coordinate reference system in terms of which a Space Primitive is formulated") y su dominio/rango (`SP6 → SP4`) encajan exactamente con el caso de uso y son coherentes con las 10 citas verificadas, así que se usó con esa salvedad declarada explícitamente, no como si fuera un hecho ya cotejado.

Medido contra los datos reales: 65 filas en `lugares`, 64/65 con coordenadas (`LOC_0058`, "Colección Privada Nancagua", es la única sin coordenadas — mantiene solo `crm:E53_Place`, sin ningún triple CRMgeo, porque no hay geometría real que formalizar).

**Alcance deliberadamente dejado fuera** (documentado, no implementado): CRMgeo distingue formalmente entre lugar fenoménico (`SP2_Phenomenal_Place`, el lugar real que existe independientemente de cómo se mida) y lugar declarativo (`SP6_Declarative_Place`, la aproximación humana a ese lugar mediante una medición concreta), enlazados por `crmgeo:Q11_approximates_place`. El dataset no trae esa distinción: solo hay un par lat/long por fila de `lugares`, sin un segundo registro independiente del "lugar real" que ese punto aproxime — modelar ambos como nodos separados inventaría una estructura que ningún dato respalda, violando el mismo criterio de "nunca adivinado" aplicado antes a `tesauro_conceptos_relaciones` (`§12.1`). Tampoco se declaró un `crm:E94_Space_Primitive` independiente por punto (la cadena completa sería `SP6 --P168/Q10--> E94`): el propio punto WGS84 ya cumple ese rol según la cita `CB_132e0b7e_a4458691` citada arriba, así que un nodo E94 aparte sería redundante sin aportar información nueva. `data/cartografia.geojson` no se tocó — CRMgeo es un vocabulario CIDOC-CRM, y la formalización corresponde al TTL, no al GeoJSON (que sigue siendo un formato de consumo para Leaflet, no una fuente de verdad semántica).

→ **Tratamiento**: ver `CHANGELOG.md [1.8.0]`. Prueba de regresión nueva: `tests/test_pipeline.py::test_ttl_formaliza_crmgeo_para_lugares_con_coordenadas`.

## Criterios de éxito (para comparar contra el "después")

| # | Criterio | Antes (hoy) | Meta |
|---|---|---|---|
| 1 | Filas de `Relaciones_Grafo_LOD` descartadas en silencio al construir el grafo | 93/324 (29 %) | 0 |
| 2 | Columnas duplicadas/ambiguas en el esquema | `ano`/`año`, `wikidata`/`wikidata_id` | 0 |
| 3 | Campos `\|`-separados en relaciones N:M | 3 campos en 2 hojas | 0 |
| 4 | `predicado_cidoc` validado contra lista cerrada | sin validar | 100 % |
| 5 | `PRAGMA foreign_key_check` en SQLite | n/a (no hay BD) | 0 filas |
| 6 | Pipeline con pruebas automatizadas en CI | 0 pruebas | suite mínima en verde |

El detalle de la corrección aplicada a cada punto se documenta en `CHANGELOG.md [1.3.0]` y en los reportes generados por `scripts/migrar_xlsx_a_sqlite.py` en `data/reportes/`.
