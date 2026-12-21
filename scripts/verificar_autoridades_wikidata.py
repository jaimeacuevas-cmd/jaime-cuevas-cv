#!/usr/bin/env python3
"""Verifica en vivo, contra la API pública de Wikidata, los QID 'sin_verificar'
de personas_autoridades/organizaciones_autoridades/lugares_autoridades.

Diseñado para correr en lotes pequeños y espaciados (una sola petición HTTP
por ejecución, con varios QID por lote vía wbgetentities), no en un bucle
propio: la API de Wikidata limita este contenedor tras pocas peticidas
seguidas (HTTP 403/429), incluso con esperas de 45-60s entre ellas. La forma
de "espaciar" aquí es entre EJECUCIONES de este script (p. ej. una tarea
programada cada 30-60 min), no dentro de él.

Seguimiento de buenas prácticas de calidad iterativa de datos:
Centelles & Ferran-Ferrer (2025), "Using Wikidata's Ontology in Practice"
(bibliografia_central, ficha b39f83cb4254): "Quality control is iterative:
queries are rerun after batches of edits, results are discussed with domain
experts..." — este script es exactamente eso para las autoridades externas
de este dataset.

Este script NUNCA decide por sí solo que un QID es correcto o incorrecto
("nunca adivinado"): solo descarga la evidencia (label/description/P31 de
Wikidata) a un reporte legible, para que una revisión humana o de Claude
decida y aplique el cambio directamente en los CSV de *_autoridades.
"""

import csv
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
CSV_DIR = ROOT / "data" / "csv"
REPORTE = ROOT / "data" / "reportes" / "wikidata_evidencia_pendientes.csv"

TABLAS = {
    "personas_autoridades": "id_agente",
    "organizaciones_autoridades": "id_organizacion",
    "lugares_autoridades": "id_lugar",
}

USER_AGENT = "jaime-cuevas-cv-dataset-audit/1.0 (proyecto de investigacion; ver repo)"

ETIQUETA_POR_TABLA_ORIGEN = {
    "personas_autoridades": ("personas.csv", "id_agente", "nombre_completo"),
    "organizaciones_autoridades": ("organizaciones.csv", "id_organizacion", "nombre_oficial"),
    "lugares_autoridades": ("lugares.csv", "id_lugar", "toponimo"),
}


def leer_csv(ruta: Path) -> List[Dict[str, str]]:
    with open(ruta, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def etiquetas_locales() -> Dict[str, str]:
    """{id_entidad: etiqueta} para personas/organizaciones/lugares, para
    comparar contra el label que devuelva Wikidata."""
    etiquetas = {}
    for _, (archivo, id_col, label_col) in ETIQUETA_POR_TABLA_ORIGEN.items():
        for fila in leer_csv(CSV_DIR / archivo):
            etiquetas[fila[id_col]] = fila.get(label_col, "")
    return etiquetas


def pendientes() -> List[Tuple[str, str, str]]:
    """[(tabla, id_entidad, qid)] para cada fila sin_verificar de fuente wikidata."""
    resultado = []
    for tabla, id_col in TABLAS.items():
        for fila in leer_csv(CSV_DIR / f"{tabla}.csv"):
            if fila["fuente_autoridad"] == "wikidata" and fila["estado_verificacion"] == "sin_verificar":
                resultado.append((tabla, fila[id_col], fila["identificador_externo"]))
    return resultado


def ya_evidenciados() -> set:
    if not REPORTE.exists():
        return set()
    with open(REPORTE, newline="", encoding="utf-8") as f:
        return {(r["tabla"], r["id_entidad"], r["qid"]) for r in csv.DictReader(f)}


def consultar_wikidata(qids: List[str]) -> Dict[str, dict]:
    url = (
        "https://www.wikidata.org/w/api.php?action=wbgetentities"
        f"&ids={'|'.join(qids)}&format=json&props=labels%7Cdescriptions%7Cclaims"
        "&languages=es|en"
    )
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        datos = json.load(resp)
    return datos.get("entities", {})


def extraer_instance_of(entidad: dict) -> List[str]:
    claims = entidad.get("claims", {}).get("P31", [])
    out = []
    for c in claims:
        try:
            out.append(c["mainsnak"]["datavalue"]["value"]["id"])
        except (KeyError, TypeError):
            continue
    return out


def main():
    batch_size = int(sys.argv[1]) if len(sys.argv) > 1 else 8

    todos = pendientes()
    vistos = ya_evidenciados()
    cola = [p for p in todos if (p[0], p[1], p[2]) not in vistos]

    print(f"QID 'sin_verificar' totales: {len(todos)}; ya con evidencia descargada: {len(vistos)}; "
          f"quedan: {len(cola)}")

    if not cola:
        print("Nada pendiente de consultar. (Si hay filas 'sin_verificar' sin evidencia, "
              "revisa data/reportes/wikidata_evidencia_pendientes.csv a mano.)")
        return

    lote = cola[:batch_size]
    qids_lote = sorted({qid for _, _, qid in lote})
    print(f"Consultando {len(qids_lote)} QID en una sola petición: {', '.join(qids_lote)}")

    try:
        entidades = consultar_wikidata(qids_lote)
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code} de la API de Wikidata: {e.read()[:300]!r}")
        print("No se escribió evidencia nueva. Reintentar más tarde, espaciando esta ejecución "
              "de la anterior (p. ej. 30-60 min), no reintentando ahora.")
        return
    except Exception as e:
        print(f"Fallo de red/parseo: {e}")
        return

    etiquetas = etiquetas_locales()
    nuevas_filas = []
    for tabla, id_entidad, qid in lote:
        ent = entidades.get(qid, {})
        if not ent or "missing" in ent:
            label_es = label_en = desc_es = desc_en = "(QID no existe o fue borrado en Wikidata)"
            instance_of = ""
        else:
            label_es = ent.get("labels", {}).get("es", {}).get("value", "")
            label_en = ent.get("labels", {}).get("en", {}).get("value", "")
            desc_es = ent.get("descriptions", {}).get("es", {}).get("value", "")
            desc_en = ent.get("descriptions", {}).get("en", {}).get("value", "")
            instance_of = "|".join(extraer_instance_of(ent))
        nuevas_filas.append({
            "tabla": tabla,
            "id_entidad": id_entidad,
            "qid": qid,
            "etiqueta_local": etiquetas.get(id_entidad, ""),
            "wikidata_label_es": label_es,
            "wikidata_label_en": label_en,
            "wikidata_desc_es": desc_es,
            "wikidata_desc_en": desc_en,
            "wikidata_instance_of": instance_of,
            "fecha_consulta_edtf": "2026-12-21",
            "revisado": "no",
        })

    REPORTE.parent.mkdir(parents=True, exist_ok=True)
    existe = REPORTE.exists()
    with open(REPORTE, "a", newline="", encoding="utf-8") as f:
        campos = list(nuevas_filas[0].keys())
        writer = csv.DictWriter(f, fieldnames=campos)
        if not existe:
            writer.writeheader()
        writer.writerows(nuevas_filas)

    print(f"Evidencia de {len(nuevas_filas)} filas añadida a {REPORTE.relative_to(ROOT)}.")
    print(f"Quedan {len(cola) - len(lote)} filas 'sin_verificar' sin evidencia descargada todavía.")
    print("Nadie decide 'verificado'/'descartado' automáticamente aquí: revisar el reporte y "
          "aplicar el cambio a mano en *_autoridades.csv (nunca adivinado).")


if __name__ == "__main__":
    main()
