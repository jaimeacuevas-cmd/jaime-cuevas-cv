# Lista corta: hallazgos que requieren tu criterio (21/12/2026)

Ninguno de estos bloquea el sitio ni la migración — son decisiones que necesitan tu
conocimiento como historiador del arte o tu memoria del dato original, no algo que
yo deba adivinar. Referencias completas en `AUDITORIA_DATASET_2026-12-21.md` y
`MODELO_ENTIDAD_RELACION.md §9`.

## 1. 36 conceptos nuevos del tesauro, sin definición

`eventos_geograficos_conceptos.concepto_libre` tenía 238/248 filas (96%) sin resolver
contra el tesauro (solo 21 conceptos). Promoví los 36 términos que se repetían 2+ veces
a `tesauro_conceptos` (`VOC_0022`–`VOC_0057`): *Descentralización* (×10), *Geografía
digital* (×6), *Subalternidad* (×5), *Geografía del coleccionismo privado* (×5), *Eje
Sur* (×5), y 31 más a ×2–3.

- **Qué falta**: `definicion_alcance` y `uri_aat_getty` están vacíos a propósito (nunca
  inventados). La faceta que les asigné (`id_faceta`) es un juicio mío, no verificado.
- **Qué necesito de ti**: revisar si la faceta asignada a cada uno tiene sentido, y si
  quieres escribir definiciones/cotejarlos contra Getty AAT, o dejarlos así por ahora
  (el dataset funciona igual sin eso).

## 2. 4 QIDs de Wikidata descartados sin reemplazo

`LOC_0003` (Casa Central U. de Chile), `LOC_0022` (Sala de Arte CCU), `LOC_0030`
(Colección Privada Vitacura), `LOC_0048` (Centro de Estudios Judaicos) tenían QIDs que
verifiqué en vivo contra la API y resultaron ser de otras cosas (un término de biología
celular, una radio de Montreal). Los descarté, pero no tengo forma de adivinar el QID
correcto.

- **Qué necesito de ti**: si sabes que alguno de estos 4 lugares sí tiene ficha en
  Wikidata, pásame el QID y lo verifico y cargo. Si no, quedan sin autoridad externa.

## 3. `EXP_0006`: sede sin resolver

La columna de sede traía dos URLs de prensa en vez de un nombre de institución. El
texto libre de la sede real (`institucion_lugar`) sí se conservó: *"Museo de la
Memoria y los DDHH, Estación Metro - Av. Matucana 501, Santiago"*. Lo que falta es
el `id_organizacion_sede` estructural.

- **Qué necesito de ti**: confirmar si la sede fue el Museo de la Memoria y los DDHH
  (y si corresponde crear esa organización en `organizaciones.csv` si no existe, o
  enlazar a una que ya exista).

## 4. `REL_314` / "EXP_DESACATOS": relación con ID inexistente

Una relación de `CAR_0017` apunta a una exposición `EXP_DESACATOS` que no existe como
ID. Hay una exposición real candidata (`EXP_0014`, "Desacatos: Serie de obras de Laura
Rodig", sede: Museo de Arte Contemporáneo), pero `CAR_0017.logros_destacados` menciona
el Museo Nacional de Bellas Artes para una exposición "Desacatos. Prácticas artísticas
femeninas 1835-1938" — no coinciden las sedes, así que no asumí que son la misma.

- **Qué necesito de ti**: ¿son la misma exposición (con una sede mal registrada en algún
  lado) o son dos exposiciones distintas con nombres parecidos?

## 5. 3 actividades con título compuesto

`EDU_0015`, `CAR_0012`, `PRJ_0015` mezclan más de un hecho en un solo campo de título
(ej. dos formaciones o dos cargos juntos con "y"/"&"). Partirlas en dos filas requiere
saber qué fechas/instituciones van con cada mitad — no es mecánico.

- **Qué necesito de ti**: si quieres que las separe, dime (o dame) los datos de cada
  mitad por separado.

## 6. 6 personas sin ninguna autoridad externa

Gregorio Torres, Oskar Trepte, Pedro Reszka Moreau, Aristodemo Lattanzi Borghini,
Wladymir Bernechea y Jesús Arana (todos "Artista Histórico/Contemporáneo") no tienen
Wikidata, ORCID ni GeoNames. No es un error, pero plausiblemente alguno sí tenga ficha
en Wikidata.

- **Qué necesito de ti**: si reconoces a alguno con entrada en Wikidata, dame el QID
  (o el nombre completo exacto, para buscarlo yo cuando la API deje de bloquearme).

---

## Aparte: defecto técnico ya revisado y corregido (no necesita tu criterio)

El campo "Temporalidad" de la ficha (`index.html`) estaba vacío para **toda**
Formación Académica, Exposición, Proyecto y Medio/Congreso del grafo (67 actividades),
pese a tener la fecha real en la base — un bug de transformación (`_transform_*`
pedían una columna `'periodo'` que nunca existía). Ya lo arreglé, verifiqué con 67/67
tests + build completo, y lo subí a la rama (`af8681c`). No requiere que decidas nada.
