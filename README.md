# 👋 Hola, soy Jaime Cuevas Pérez

**Historiador del Arte | Investigador en Humanidades Digitales | Especialista en Infraestructuras Semánticas Patrimoniales**

---

### 🏛️ Sobre mí
Historiador del arte con más de diez años de trayectoria en museos e instituciones culturales públicas, especializado en el diseño de infraestructuras digitales para el patrimonio cultural, la gestión de colecciones y la investigación historiográfica con perspectiva crítica, decolonial y de género [1, 3, 7, 8].

* 🎓 **Formación Académica:**
  * **Máster Universitario en Humanidades Digitales** — Universitat de Barcelona (UB) [1, 9].
  * **Magíster en Historia del Arte** — Universidad Adolfo Ibáñez (UAI) [4, 5].
  * **Licenciado en Artes (Teoría e Historia del Arte)** — Universidad de Chile [4, 10].
* 🏛️ **Experiencia Institucional:** Ex-investigador de colecciones y gestor patrimonial en el **Museo Nacional de Bellas Artes de Chile (MNBA)** [1, 3, 5] y evaluador técnico de proyectos en **FONDART** (2018–2025) [5, 11, 12].

---

### 🌐 Ecosistemas Digitales e Infraestructuras de Datos

* 🏛️ **[Mármoles y Bronces](https://marmoles-y-bronces.vercel.app):** Base de datos histórica y ecosistema de presencia sobre la inmigración de artesanos y el patrimonio escultórico en América Latina (1882–1920) [13, 14].
* 🗺️ **[Callejera Madrid](https://callejera-madrid.vercel.app):** Grafo de Conocimiento (Knowledge Graph) que procesa 66.745 tripletas RDF bajo el estándar **CIDOC-CRM (ISO 21127)** e integración a **Wikidata** para auditar asimetrías de género en el espacio público [1].
* 🖼️ **[QUINSAC](https://quinsac.mnba.gob.cl):** Catálogo razonado transnacional y plataforma digital para centralizar la investigación sobre Raymond Monvoisin en Sudamérica (más de 460 obras registradas) [15, 16].
* 🏢 **[Arquitectura Art Déco en Santiago](https://artdeco-santiago.cl):** Proyecto FONDART N° 826072 que transpone el inventario arquitectónico a un ecosistema semántico con Omeka S, Apache Jena Fuseki, IIIF y mediación sonora accesible (WCAG) [6, 14, 17, 18].
* 📜 **[Cartografía Monvoisin](https://www.bibliotecanacionaldigital.gob.cl/visor/BND:666450):** Cápsula geohistórica e interactiva desarrollada en ArcGIS StoryMaps para la Biblioteca Nacional Digital [3, 19].

---

### 🛠️ Stack Tecnológico y Estándares Patrimoniales

* **Modelado Semántico y Grafos:** CIDOC-CRM (ISO 21127), RDF / Turtle, SPARQL Endpoints, Wikidata Integration, Linked Open Data (LOD) [1, 6, 18].
* **Gestión de Contenidos y Servidores de Medios:** Omeka S, Apache Jena Fuseki, Protocolo IIIF (Cantaloupe) [6, 18].
* **Georreferenciación y Experiencia de Usuario:** ArcGIS StoryMaps, Leaflet / Carto, WebAR, Mediación Sonora Inclusiva (WCAG) [14, 18, 20, 21].
* **Bases de Datos y Catalogación:** SURDOC, Archivos Notariales y Censales, Modelado Relacional [1, 22, 23].

---

### 📚 Líneas de Investigación
* Historiografía del arte chileno y latinoamericano (siglos XIX y XX) [1, 2].
* Visualidad afromestiza, representación indígena y decolonialidad del saber [1, 7, 8].
* Coleccionismo privado, salones de arte y mercado artístico decimonónico [2, 4, 24].
* Accesibilidad universal, mediación didáctica y preservación digital en dominio público [6, 14, 25].

---

✉️ **Contacto:** jaime.acuevas@gmail.com  
📄 **ORCID:** [0000-0002-2563-6676](https://orcid.org/0000-0002-2563-6676)

# Jaime Arnaldo Cuevas Pérez — CV Interactivo & Grafo de Conocimiento (LOD)

[![CIDOC-CRM](https://img.shields.io/badge/Ontology-CIDOC--CRM%20ISO%2021127-blue.svg)](http://www.cidoc-crm.org/)
[![Linked Open Data](https://img.shields.io/badge/Data-Linked%20Open%20Data-orange.svg)](https://www.w3.org/standards/semanticweb/data)
[![ORCID](https://img.shields.io/badge/ORCID-0000--0002--2563--6676-green.svg)](https://orcid.org/0000-0002-2563-6676)
[![License: CC BY 4.0](https://img.shields.io/badge/Data%20License-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

Plataforma web interactiva e infraestructura crítica de datos que modela la trayectoria profesional, académica e investigativa de **Jaime Arnaldo Cuevas Pérez** (Historiador del Arte, Curador y Especialista en Humanidades Digitales).

## 🏛️ Arquitectura y Modelo de Datos
- **CIDOC-CRM (ISO 21127):** Modelado relacional ontológico para eventos curatoriales, personas, instituciones y patrimonio.
- **Linked Open Data (LOD):** Enlaces canónicos controlados hacia Wikidata, ORCID y AAT Getty.
- **Glifos Ontológicos:** `⊙` Personas, `☵` Cargos, `▣` Instituciones, `✦` Proyectos, `⧉` Curatorías, `☲` Publicaciones, `Δ` Formación, `⚯` Portafolio HD.

## 🚀 Despliegue Rápido
1. Clonar el repositorio: `git clone https://github.com/jaimecuevas/cv-interactivo.git`
2. Abrir `dist/index.html` en cualquier navegador web o iniciar un servidor local: `python3 -m http.server 8000`.

## 📚 Fuentes y Bibliografía de Fundamentos
Este proyecto se nutre de la biblioteca privada **`bibliografia_central`**, compartida entre todos los proyectos de investigación del autor, donde cada fuente se identifica por hash SHA-256 (sin duplicar archivos). El registro de fuentes adoptadas y una revisión temática de la bibliografía sobre bases de datos y grafos de conocimiento (CIDOC-CRM, Linked Art, PROV-O, Wikidata/SKOS, modelo relacional) está en [`BIBLIOGRAFIA_FUNDAMENTOS.md`](./BIBLIOGRAFIA_FUNDAMENTOS.md) y `data/fuentes_del_proyecto.csv`.
