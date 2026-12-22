# Contraste: CV "total absoluto v2" vs. base de datos estructurada (22/12/2026)

> **Actualización 22/12/2026**: aplicadas las 7 acciones de la lista final, todas
> confirmadas por el usuario. Ver `CHANGELOG.md [1.19.0]` y `[1.20.0]` para el detalle
> completo. `EXP_0014` ya no es la exposición inventada de Laura Rodig: el usuario
> confirmó explícitamente que esa exposición en el MAC "no existe, es una invención" y
> que la real es la que ya se documentaba en el MNBA — corregida con el mismo ID.
> `EDU_0012`/`EDU_0013` quedan sin distinción (el usuario no tenía el dato a mano).
> `CAR_0012` (PUDU) se confirmó correcto. Los 4 proyectos digitales y el perfil/roles
> de `PER_0001` quedaron enriquecidos con el texto del CV nuevo.

Comparé el markdown que subiste (`11a29009-cv-total-absoluto-v2.md`) contra `db/jaime_cuevas.db`
fila por fila, no solo de memoria. Resultado en 5 bloques.

---

## 1. Confirma datos ya cargados (sin acción necesaria)

- ORCID `0000-0002-2563-6676` — idéntico en ambos.
- Nacionalidad: "Española / Chilena" — coincide con `personas_nacionalidades` (orden: Española, Chilena), ya corregido en `[1.17.0]` para que el TTL emita dos triples separados.
- 18 publicaciones de la base calzan con las 17 que lista el CV en su sección VIII, más una (`PUB_0017`, *S/T Revista de Fotografía Contemporánea*) que el CV cuenta como cargo laboral (sección IV.1) en vez de publicación — no es un error, solo una diferencia de criterio de clasificación.
- Premio TyPA/Wikimedia Argentina 2024, becas de excelencia U. de Chile, Beca MEC 2025-2026: todo presente y consistente.
- Equivalencia de título de grado (Ministerio de Ciencia, Innovación y Universidades, España, 2025): coincide.

## 2. Resuelve 2 de los 6 ítems que te pedí revisar la vez pasada 🎉

**`EXP_0006` (sede sin resolver)**: el CV confirma en la sección VII que "A 30 años. Rodrigo Rojas de Negri" fue en el **Museo de la Memoria y los Derechos Humanos, Explanada y Plaza de la Constitución (2016)**. Esto coincide exactamente con el texto libre que ya tenías guardado (`institucion_lugar`). Falta solo crear/enlazar la organización estructural — dime si quieres que la cree.

**`REL_314` / "EXP_DESACATOS"**: el CV **confirma que son dos exposiciones distintas**, no una con la sede mal escrita como yo sospechaba:
- `EXP_0014` ("Desacatos: Serie de obras de Laura Rodig") — individual, en el MAC, 2018.
- La real "Desacatos. Prácticas artísticas femeninas (1835-1938)" — colectiva, en el **MNBA**, 2017, curada por Gloria Cortés Aliaga (tu capítulo "La negra" está publicado en su catálogo, `PUB_0018`).

Como la segunda no existe como fila de `actividades` todavía, puedo crearla (`EXP_00XX`, MNBA, 2017, rol "Asistente de Investigación Curatorial", enlazada a `PUB_0018`) y corregir `REL_314` para que apunte ahí en vez de a un ID inexistente. ¿Lo hago?

## 3. Bug real encontrado al cruzar los datos (no relacionado con el CV, pero lo detecté revisándolo)

**4 filas de `actividades_formacion.distincion` tienen guardado un ID de lugar (`LOC_00XX`) en vez de texto de distinción/mención** — claramente un error de carga de datos, no algo intencional:

| Actividad | `distincion` actual (erróneo) | Lugar al que apunta | Lo que el CV sí da |
|---|---|---|---|
| `EDU_0004` (Licenciatura en Artes, U. de Chile) | `LOC_0062` | UChile Campus Juan Gómez Millas | "Evaluada con distinciones máximas por la comisión integrada por Gloria Cortés Aliaga" |
| `EDU_0006` (Diplomado Estudios Internacionales) | `LOC_0064` | Instituto de Estudios Internacionales, U. Chile | "216 horas cronológicas (8 créditos). Calificación final: 6,6" |
| `EDU_0012` (Diplomado Ciencia de la Religión / Judaísmo) | `LOC_0048` | Centro de Estudios Judaicos, U. Chile | *(no aparece en el CV subido)* |
| `EDU_0013` (Seminario Egiptología) | `LOC_0063` | Centro de Estudios Árabes, U. Chile | *(no aparece en el CV subido)* |

Para los 2 primeros tengo el dato real del CV para reemplazar el valor erróneo. Para los otros 2, el CV no dice nada — ¿los dejo vacíos, o me das el dato real?

Aparte: esto revela que no hay ningún campo estructural en `actividades_formacion`/`eventos_geograficos` para registrar "en qué campus/sede específica" ocurrió una formación (la tabla geo solo guarda coordenadas genéricas de Santiago) — si quieres que esa información no se pierda, habría que agregar una columna `id_lugar` a `actividades` en general. Es una decisión de modelo, no la tomo sola.

## 4. Un dato que ya tenías pero que el CV parte en piezas más precisas 🔍

**`PRJ_0015`** en tu base dice: *"Becas de Excelencia Académica (Beca Bicentenario | Equidad | PAE)"*, 2008-2011, un solo registro. El CV (sección X) da la fecha exacta de cada una por separado:
- Beca Bicentenario (cobertura total de arancel): 2008-2011.
- Beca de Equidad U. de Chile: 2010.
- Beca de Mantención PAE: 2011.

Esto resuelve el ítem #5 que te pedí revisar para este caso puntual (era uno de los 3 títulos compuestos con "|"). Si quieres, separo esta fila en 3 (`PRJ_0015`, `PRJ_0015_N01`, `PRJ_0015_N02`, mismo patrón que ya usas para sub-eventos). El otro caso pendiente, `CAR_0012` ("Director de Infraestructuras Culturales | Arquitecto de Datos & Curador de Colecciones", PUDU), sigue sin resolver — ver punto 5.

**`EDU_0015`** en tu base también es un título compuesto: *"Patrimonio Cultural | Enfoque de Género | IDE Patrimonio"* (SERPAT/BiblioRedes, 2024, un solo registro). El CV (sección III) da **tres cursos separados con horas y nota**:
- *Introducción al Patrimonio Cultural*: 30 hrs, nota 6,5.
- *Introducción al Enfoque de Género. Cátedra Indígena (SERPAT) v2*: 16 hrs, nota 6,71.
- *Introducción a la IDE Patrimonio*: sin nota (e-learning, sep-oct 2024).

¿Separo también esta fila en 3?

## 5. Lo que el CV tiene y tu base NO tiene (o tiene muy poco) — oportunidades de enriquecimiento

- **`CAR_0012` (PUDU. Cultural Data Lab, 2026-presente, tu cargo actual)** no aparece en ningún lado del CV subido. O el CV está desactualizado (no incluye tu rol más nuevo), o conviene revisar si ese dato en la base es correcto. Dímelo tú.
- **Cifras cuantitativas de tus 4 proyectos digitales**, que hoy están con `descripcion: None` en `actividades_portafolio`:
  - *Callejera Madrid*: 66.745 tripletas RDF, 3.197 entidades, 1.170 enlaces a Wikidata, licencia CC BY 4.0.
  - *Art Déco Santiago*: 44 edificios patrimoniales, Omeka S + Apache Jena Fuseki + WebAR, WCAG.
  - *Mármoles y Bronces*: 18.845 agentes, 21.727 viajes (nota: el CV dice que cubre 1882-1920, pero el título del proyecto FONDECYT dice 1829-1929 — vale la pena que confirmes si es un subconjunto de datos o una inconsistencia del propio CV).
  - *Episodio Monvoisin* (logística): 74 obras, 6 regiones, 14 instituciones, pólizas por $1.273 millones CLP.
- **Idiomas con certificación** (IELTS 6.0, TOEFL iBT 76, catalán nivel inicial) — no hay ningún campo en tu esquema para esto hoy.
- **Jurado completo del Premio TyPA**: el CV nombra a Giovanna Fontenelle (Wikimedia Foundation) además de Mignolo y Castilla — no está en la base.
- **Rol/subtítulo**: tu base (`personas_roles`) dice *"Innovación Patrimonial & Arquitectura de datos | Historiador del Arte | Curador de Colecciones"*; el CV actual dice *"Historiador del Arte | Investigador en Humanidades Digitales | Gestor de Colecciones y Proyectos Patrimoniales"* — son formulaciones distintas, no necesariamente contradictorias, pero no coinciden palabra por palabra. ¿Actualizo `personas_roles` al texto del CV nuevo?
- **`perfil_profesional`** en la base es un resumen de 2 frases; el CV tiene un perfil de 2 párrafos mucho más rico (menciona SPARQL, Apache Jena Fuseki, Omeka S, auditoría de sesgos coloniales/de género). ¿Lo reemplazo por el texto del CV?

---

## Qué necesito de ti para avanzar

Son demasiadas decisiones para tomarlas solo ("nunca adivinado"). Dime cuáles de estas quieres que aplique:
1. Corregir los 2 valores de `distincion` con dato real (EDU_0004, EDU_0006) — mecánico, bajo riesgo.
2. Vaciar o pedirte el dato real para los otros 2 (EDU_0012, EDU_0013).
3. Crear la exposición real "Desacatos. Prácticas artísticas femeninas 1835-1938" (MNBA, 2017) y corregir `REL_314`.
4. Separar `PRJ_0015` en 3 becas y `EDU_0015` en 3 cursos.
5. Confirmar o corregir el cargo `CAR_0012` (PUDU).
6. Enriquecer los 4 proyectos digitales con las cifras del CV.
7. Actualizar `personas_roles` y/o `perfil_profesional` al texto del CV nuevo.
