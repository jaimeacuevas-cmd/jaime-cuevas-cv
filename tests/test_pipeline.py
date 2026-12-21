"""Pruebas del pipeline ETL completo (Excel -> SQLite -> grafo).

Restablecen, de forma automatizada, los criterios de éxito de
AUDITORIA_DATASET_2026-12-21.md: que ninguna relación explícita se pierda
en silencio durante la transformación y que los outputs públicos
(graph_data.json / cartografia.geojson / jaime_knowledge_graph.ttl) se
generen correctamente.
"""

import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from etl.ingestion import SQLiteReader  # noqa: E402
from etl.transformation import DataTransformer  # noqa: E402
from etl.validation import DataValidator  # noqa: E402
from etl.output_generator import OutputGenerator  # noqa: E402


@pytest.fixture(scope="module")
def grafo_completo(base_de_datos_migrada):
    reader = SQLiteReader(base_de_datos_migrada)
    raw_entities = reader.read_all_sheets()
    relations_raw = reader.read_relations()
    transformer = DataTransformer()
    nodes, links = transformer.transform(raw_entities, relations_raw)
    return {
        "db_path": base_de_datos_migrada,
        "relations_raw": relations_raw,
        "nodes": nodes,
        "links": links,
    }


def test_transformacion_no_descarta_relaciones_explicitas(grafo_completo):
    explicitos = [l for l in grafo_completo["links"] if l["_sheet_name"] == "Relaciones_Grafo_LOD"]
    total = len(grafo_completo["relations_raw"])
    assert len(explicitos) == total, (
        f"Se transformaron {len(explicitos)} de {total} relaciones explícitas "
        "(antes de la migración a SQLite se perdía el 29%, ver AUDITORIA_DATASET_2026-12-21.md §1)"
    )


def test_todos_los_predicados_estan_en_el_vocabulario_permitido(grafo_completo):
    conn = sqlite3.connect(str(grafo_completo["db_path"]))
    validos = {r[0] for r in conn.execute("SELECT predicado FROM predicados_permitidos")}
    conn.close()

    fuera_de_vocabulario = {l["predicate"] for l in grafo_completo["links"]} - validos
    assert fuera_de_vocabulario == set(), f"Predicados fuera de vocabulario: {fuera_de_vocabulario}"


def test_pipeline_genera_outputs_no_vacios(grafo_completo):
    validator = DataValidator()
    report = validator.validate(grafo_completo["nodes"], grafo_completo["links"])

    generator = OutputGenerator()
    graph_data = generator.generate_graph_json(grafo_completo["nodes"], grafo_completo["links"], report)
    geo_data = generator.generate_geojson(grafo_completo["nodes"], grafo_completo["links"])
    turtle_data = generator.generate_turtle(grafo_completo["nodes"], grafo_completo["links"])

    assert graph_data["nodes"], "graph_data.json no tiene nodos"
    assert graph_data["links"], "graph_data.json no tiene links"
    assert geo_data["features"], "cartografia.geojson no tiene features"
    assert "@prefix" in turtle_data, "el TTL generado no tiene prefijos válidos"


def test_per_0001_jaime_esta_en_el_grafo_y_conectado(grafo_completo):
    nodes, links = grafo_completo["nodes"], grafo_completo["links"]
    assert any(n["id"] == "PER_0001" for n in nodes), "PER_0001 (Jaime) no está en el grafo completo"

    conexiones = [l for l in links if l["source"] == "PER_0001" or l["target"] == "PER_0001"]
    assert conexiones, "PER_0001 (Jaime) no tiene ninguna conexión en el grafo completo"
