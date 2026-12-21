# Changelog

Todos los cambios notables en este proyecto serán documentados en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/), y el versionado respeta [Semantic Versioning](https://semver.org/lang/es/).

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
