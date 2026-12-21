#!/usr/bin/env python3
"""
Exportación única (un solo uso) de db/jaime_cuevas.db v1 (esquema de
CHANGELOG [1.3.0]) a data/csv/*.csv en el esquema v2 (CHANGELOG [1.4.0]):
una tabla de actividades unificada (E7_Activity) en vez de 7 tablas, y
tablas de unión para los campos '|'-separados que v1 no había normalizado.

Este script se corre UNA VEZ, contra la base v1 ya migrada y corregida
(incluye el fix de ORG_0038/DIG_0006). A partir de ahí, data/csv/*.csv pasa
a ser la interfaz de edición humana, y scripts/migrar_csv_a_sqlite.py es el
que regenera la base en cada build — este script no se vuelve a correr.

Ver MODELO_ENTIDAD_RELACION.md para el mapeo completo tabla-por-tabla y
AUDITORIA_DATASET_2026-12-21.md §9 para las cifras que lo motivaron.
"""
import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# NOTA: db/jaime_cuevas.db ya fue regenerado con el esquema v2 por
# scripts/migrar_csv_a_sqlite.py. Esta exportación de una sola vía debe
# apuntar a la última base v1 conservada (ver DB_V1_PATH); si no existe,
# usa db/jaime_cuevas.db solo como último recurso (fallará si ya es v2).
import os
DB_V1_PATH = Path(os.environ.get("DB_V1_PATH", ROOT / "db" / "jaime_cuevas.db"))
CSV_DIR = ROOT / "data" / "csv"

# Discriminador de rol de organización por tabla de origen (ver
# MODELO_ENTIDAD_RELACION.md, cruce de `actividades.rol_organizacion`).
ROL_ORGANIZACION_POR_TABLA = {
    "formacion_academica": "formadora",
    "trayectoria_laboral": "empleadora",
    "publicaciones": "editorial",
    "exposiciones_curadurias": "sede",
    "proyectos_y_fondos": "financiera",
    "medios_y_congresos": "medio",
    "portafolio_digital": "asociada",
}


def _split_pipe(valor):
    if not valor:
        return []
    return [v.strip() for v in valor.split("|") if v.strip()]


def escribir_csv(nombre, columnas, filas):
    ruta = CSV_DIR / f"{nombre}.csv"
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(columnas)
        w.writerows(filas)
    print(f"  {nombre}.csv: {len(filas)} filas")


def main():
    if not DB_V1_PATH.exists():
        sys.exit(f"No se encontró {DB_V1_PATH}. Este script exporta desde la base v1 ya migrada.")
    CSV_DIR.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_V1_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    print(f"Exportando {DB_V1_PATH} (v1) -> {CSV_DIR} (v2)")

    # --- predicados_permitidos: sin cambio de forma ---
    cur.execute("SELECT predicado, namespace, descripcion FROM predicados_permitidos")
    escribir_csv("predicados_permitidos", ["predicado", "namespace", "descripcion"],
                 [tuple(r) for r in cur.fetchall()])

    # --- tipos_actividad: vocabulario nuevo, con descripciones fijas ---
    tipos_actividad = [
        ("formacion_academica", "E7_Activity", "Formación académica o capacitación"),
        ("trayectoria_laboral", "E7_Activity", "Cargo o rol laboral"),
        ("publicacion", "E7_Activity", "Publicación académica o editorial"),
        ("exposicion_curaduria", "E7_Activity", "Exposición o curaduría"),
        ("proyecto_fondo", "E7_Activity", "Proyecto, fondo o premio adjudicado"),
        ("medio_congreso", "E7_Activity", "Aparición en medios o congreso"),
        ("portafolio_digital", "E7_Activity", "Proyecto de portafolio digital"),
    ]
    escribir_csv("tipos_actividad", ["tipo_actividad", "clase_cidoc", "descripcion"], tipos_actividad)

    # --- personas: se quitan las 5 columnas de identificadores ---
    cur.execute("""SELECT id_agente, nombre_completo, nombre_corto, rol_principal, tipo_agente,
                          nacionalidad, periodo_actividad, orcid, url_perfil_o_bio, wikidata_id,
                          perfil_profesional,
                          linkedin_url, academia_edu_url, google_scholar_url, arteinformado_url, github_url
                   FROM personas""")
    personas_rows = cur.fetchall()
    escribir_csv("personas",
                 ["id_agente", "nombre_completo", "nombre_corto", "rol_principal", "tipo_agente",
                  "nacionalidad", "periodo_actividad", "orcid", "url_perfil_o_bio", "wikidata_id",
                  "perfil_profesional"],
                 [tuple(r[:11]) for r in personas_rows])

    # --- personas_identificadores: generaliza las 5 columnas anteriores ---
    tipo_por_columna = {
        11: "linkedin", 12: "academia_edu", 13: "google_scholar", 14: "arteinformado", 15: "github",
    }
    identificadores = []
    for r in personas_rows:
        for idx, tipo in tipo_por_columna.items():
            valor = r[idx]
            if valor:
                identificadores.append((r["id_agente"], tipo, valor))
    escribir_csv("personas_identificadores", ["id_agente", "tipo", "valor"], identificadores)

    # --- organizaciones: se corrige a mano la única fila con '|' en tipo_institucion ---
    cur.execute("SELECT id_organizacion, sigla, nombre_oficial, tipo_institucion, ciudad, pais, url_oficial, wikidata_id FROM organizaciones")
    org_rows = []
    for r in cur.fetchall():
        tipo = r["tipo_institucion"]
        if tipo and "|" in tipo:
            # ORG_0038 ("PUDU. Cultural Data Lab"): "Centro de Investigación | Laboratorio".
            # Se elige "Laboratorio" (más específico; coincide con "Data Lab" del nombre oficial).
            # Ver AUDITORIA_DATASET_2026-12-21.md §9.
            assert r["id_organizacion"] == "ORG_0038", f"Fila inesperada con '|' en tipo_institucion: {r['id_organizacion']}"
            tipo = "Laboratorio"
        org_rows.append((r["id_organizacion"], r["sigla"], r["nombre_oficial"], tipo,
                          r["ciudad"], r["pais"], r["url_oficial"], r["wikidata_id"]))
    escribir_csv("organizaciones",
                 ["id_organizacion", "sigla", "nombre_oficial", "tipo_institucion", "ciudad", "pais", "url_oficial", "wikidata_id"],
                 org_rows)

    # --- lugares: sin cambio de forma ---
    cur.execute("""SELECT id_lugar, toponimo, tipo_lugar, comuna_distrito, ciudad, pais, latitud, longitud,
                          geonames_id, wikidata_id, parent_org_id, is_user_primary, precision_type,
                          descripcion, why_relevant, micro_summary, is_core
                   FROM lugares""")
    escribir_csv("lugares",
                 ["id_lugar", "toponimo", "tipo_lugar", "comuna_distrito", "ciudad", "pais", "latitud", "longitud",
                  "geonames_id", "wikidata_id", "parent_org_id", "is_user_primary", "precision_type",
                  "descripcion", "why_relevant", "micro_summary", "is_core"],
                 [tuple(r) for r in cur.fetchall()])

    # --- tesauro_conceptos / tesauro_conceptos_alt_labels ---
    cur.execute("SELECT id_concepto, termino_preferente, terminos_alternativos, definicion_alcance, uri_aat_getty, esquema_clasificacion FROM tesauro_conceptos")
    tesauro_rows = cur.fetchall()
    escribir_csv("tesauro_conceptos",
                 ["id_concepto", "termino_preferente", "definicion_alcance", "uri_aat_getty", "esquema_clasificacion"],
                 [(r["id_concepto"], r["termino_preferente"], r["definicion_alcance"], r["uri_aat_getty"], r["esquema_clasificacion"])
                  for r in tesauro_rows])
    alt_labels = []
    concepto_por_termino = {}
    for r in tesauro_rows:
        concepto_por_termino[r["termino_preferente"].strip().lower()] = r["id_concepto"]
        for alt in _split_pipe(r["terminos_alternativos"]):
            alt_labels.append((r["id_concepto"], alt))
    escribir_csv("tesauro_conceptos_alt_labels", ["id_concepto", "termino_alternativo"], alt_labels)
    # índice adicional para resolver eventos_geograficos_conceptos más abajo
    alt_por_termino = {}
    for id_c, alt in alt_labels:
        alt_por_termino[alt.strip().lower()] = id_c

    def resolver_concepto(texto):
        clave = texto.strip().lower()
        return concepto_por_termino.get(clave) or alt_por_termino.get(clave)

    # --- actividades + extensiones + uniones, por cada una de las 7 tablas v1 ---
    actividades = []
    ext_formacion, ext_publicacion, ext_exposicion, ext_medio, ext_portafolio = [], [], [], [], []
    agentes = []
    palabras = []  # (id_actividad, palabra)
    lugares_act = []  # (id_actividad, rol_lugar, id_lugar)

    def agregar_palabras(id_actividad, texto, categoria="tematica"):
        for p in _split_pipe(texto):
            palabras.append((id_actividad, categoria, p))

    # formacion_academica
    cur.execute("SELECT * FROM formacion_academica")
    for r in cur.fetchall():
        actividades.append((r["id_formacion"], "formacion_academica", r["id_agente"], r["nombre_programa"],
                             None, r["id_organizacion"],
                             "formadora" if r["id_organizacion"] else None,
                             r["institucion"], r["ano_inicio"], r["ano_fin"], None, r["url_institucional_programa"]))
        ext_formacion.append((r["id_formacion"], r["nivel_formativo"], r["distincion"]))

    # trayectoria_laboral
    cur.execute("SELECT * FROM trayectoria_laboral")
    for r in cur.fetchall():
        actividades.append((r["id_cargo"], "trayectoria_laboral", r["id_agente"], r["cargo_o_rol"],
                             None, r["id_organizacion"],
                             "empleadora" if r["id_organizacion"] else None,
                             r["institucion"], r["periodo_inicio"], r["periodo_fin"], None, r["url_institucion"]))
        agregar_palabras(r["id_cargo"], r["competencias_y_herramientas"], categoria="competencia")
        agregar_palabras(r["id_cargo"], r["logros_destacados"], categoria="logro")

    # publicaciones
    cur.execute("SELECT * FROM publicaciones")
    for r in cur.fetchall():
        actividades.append((r["id_publicacion"], "publicacion", r["id_agente"], r["titulo_publicacion"],
                             None, r["id_organizacion_editorial"],
                             "editorial" if r["id_organizacion_editorial"] else None,
                             r["editorial_institucion"], r["ano"], None, r["abstract_resumen"], r["url_publicacion_o_catalogo"]))
        ext_publicacion.append((r["id_publicacion"], r["tipo_publicacion"], r["isbn_identificador"], r["indexacion"], r["drive_pdf_url"]))
        agregar_palabras(r["id_publicacion"], r["palabras_clave"])
    cur.execute("SELECT id_publicacion, orden, id_agente, nombre_libre FROM publicaciones_autores")
    for r in cur.fetchall():
        agentes.append((r["id_publicacion"], r["orden"], "autor", r["id_agente"], r["nombre_libre"]))

    # exposiciones_curadurias (ano se descarta: 100% derivable de fecha_inicio, ver auditoría §9)
    cur.execute("SELECT * FROM exposiciones_curadurias")
    for r in cur.fetchall():
        actividades.append((r["id_exposicion"], "exposicion_curaduria", r["id_agente"], r["titulo_exposicion"],
                             r["rol_desempenado"], r["id_organizacion_sede"],
                             "sede" if r["id_organizacion_sede"] else None,
                             r["institucion_lugar"], r["fecha_inicio"], r["fecha_fin"],
                             r["texto_curatorial_resumen"], r["url_cartelera_o_registro"]))
        ext_exposicion.append((r["id_exposicion"], r["drive_dossier_url"]))
        agregar_palabras(r["id_exposicion"], r["palabras_clave_curatoria"])
        if r["id_lugar_origen"]:
            lugares_act.append((r["id_exposicion"], "origen", r["id_lugar_origen"]))
        if r["id_lugar_destino"]:
            lugares_act.append((r["id_exposicion"], "destino", r["id_lugar_destino"]))
    cur.execute("SELECT id_exposicion, orden, id_agente, valor_libre FROM exposiciones_cocuradores")
    for r in cur.fetchall():
        agentes.append((r["id_exposicion"], r["orden"], "cocurador", r["id_agente"], r["valor_libre"]))
    cur.execute("SELECT id_exposicion, orden, id_agente, valor_libre FROM exposiciones_artistas")
    for r in cur.fetchall():
        agentes.append((r["id_exposicion"], r["orden"], "artista", r["id_agente"], r["valor_libre"]))

    # proyectos_y_fondos
    cur.execute("SELECT * FROM proyectos_y_fondos")
    for r in cur.fetchall():
        actividades.append((r["id_proyecto"], "proyecto_fondo", r["id_agente"], r["nombre_proyecto_o_premio"],
                             r["rol_desempenado"], r["id_organizacion_financiera"],
                             "financiera" if r["id_organizacion_financiera"] else None,
                             r["institucion_agencia_financiamiento"], r["ano_adjudicacion"], None, None,
                             r["url_proyecto_o_resolucion"]))

    # medios_y_congresos
    cur.execute("SELECT * FROM medios_y_congresos")
    for r in cur.fetchall():
        actividades.append((r["id_comunicacion"], "medio_congreso", r["id_agente"], r["tema_titulo"],
                             None, r["id_organizacion_medio"],
                             "medio" if r["id_organizacion_medio"] else None,
                             r["evento_o_medio"], r["ano"], None, None, r["url_medio_o_registro"]))
        ext_medio.append((r["id_comunicacion"], r["formato"]))

    # portafolio_digital
    cur.execute("SELECT * FROM portafolio_digital")
    for r in cur.fetchall():
        actividades.append((r["id_digital"], "portafolio_digital", r["id_agente"], r["nombre_proyecto"],
                             None, r["id_organizacion_asociada"],
                             "asociada" if r["id_organizacion_asociada"] else None,
                             r["institucion_o_url"], None, None, r["impacto_o_descripcion"], r["url_plataforma_web"]))
        ext_portafolio.append((r["id_digital"], r["repo_o_sparql_url"], r["texto_alternativo_wcag"]))
        agregar_palabras(r["id_digital"], r["tipo_proyecto"])

    escribir_csv("actividades",
                 ["id_actividad", "tipo_actividad", "id_agente", "titulo", "rol_desempenado", "id_organizacion",
                  "rol_organizacion", "institucion_libre", "periodo_inicio", "periodo_fin", "descripcion", "url_principal"],
                 actividades)
    escribir_csv("actividades_formacion", ["id_actividad", "nivel_formativo", "distincion"], ext_formacion)
    escribir_csv("actividades_publicacion", ["id_actividad", "tipo_publicacion", "isbn_identificador", "indexacion", "drive_pdf_url"], ext_publicacion)
    escribir_csv("actividades_exposicion", ["id_actividad", "drive_dossier_url"], ext_exposicion)
    escribir_csv("actividades_medio", ["id_actividad", "formato"], ext_medio)
    escribir_csv("actividades_portafolio", ["id_actividad", "repo_o_sparql_url", "texto_alternativo_wcag"], ext_portafolio)
    escribir_csv("actividades_agentes", ["id_actividad", "orden", "rol", "id_agente", "nombre_libre"], agentes)
    # dedupe palabras (id_actividad, palabra) por si una misma palabra aparece en más de un campo origen
    palabras_unicas = sorted(set(palabras))
    escribir_csv("actividades_palabras_clave", ["id_actividad", "categoria", "palabra"], palabras_unicas)
    escribir_csv("actividades_lugares", ["id_actividad", "rol_lugar", "id_lugar"], lugares_act)

    # --- eventos_geograficos (id_entidad v1 == id_actividad v2, sin remapeo) ---
    cur.execute("SELECT id_evento_geo, id_entidad, nodo_origen, coordenadas_origen, nodo_destino, coordenadas_destino, tipo_geometria, escala_territorial, concepto_espacial FROM eventos_geograficos")
    eventos_rows = cur.fetchall()
    escribir_csv("eventos_geograficos",
                 ["id_evento_geo", "id_actividad", "nodo_origen", "coordenadas_origen", "nodo_destino", "coordenadas_destino", "tipo_geometria"],
                 [(r["id_evento_geo"], r["id_entidad"], r["nodo_origen"], r["coordenadas_origen"],
                   r["nodo_destino"], r["coordenadas_destino"], r["tipo_geometria"]) for r in eventos_rows])

    escalas = []
    for r in eventos_rows:
        for e in _split_pipe(r["escala_territorial"]):
            escalas.append((r["id_evento_geo"], e))
    escribir_csv("eventos_geograficos_escalas", ["id_evento_geo", "escala"], sorted(set(escalas)))

    conceptos = []
    sin_resolver_conceptos = []
    for r in eventos_rows:
        for c in _split_pipe(r["concepto_espacial"]):
            id_concepto = resolver_concepto(c)
            conceptos.append((r["id_evento_geo"], id_concepto, c))
            if not id_concepto:
                sin_resolver_conceptos.append((r["id_evento_geo"], c))
    escribir_csv("eventos_geograficos_conceptos",
                 ["id_evento_geo_concepto", "id_evento_geo", "id_concepto", "concepto_libre"],
                 [(i + 1, eg, idc, lib) for i, (eg, idc, lib) in enumerate(conceptos)])

    # --- relaciones_grafo_lod: se separa en derivadas (match verificado fila
    # por fila contra las columnas estructurales) vs editable. IMPORTANTE:
    # no alcanza con mirar el nombre del predicado -- una primera versión de
    # este script asumía que TODO crm:P14i_performed/P14_carried_out_by y
    # crm:P7_took_place_at era redundante por el solo nombre del predicado,
    # y al verificar fila por fila contra las columnas reales resultó falso
    # para el 63% de esos casos (p. ej. PER_0001 -> ORG_0001 no es "el
    # agente de una actividad", es una relación propia sin columna
    # estructural). Ver AUDITORIA_DATASET_2026-12-21.md §9.1 para el detalle
    # de esta corrección.
    agente_por_actividad = {a[0]: a[2] for a in actividades}  # id_actividad -> id_agente
    organizacion_sede_por_actividad = {
        a[0]: a[5] for a in actividades if a[6] == "sede"
    }  # id_actividad -> id_organizacion, solo rol_organizacion='sede'
    lugares_por_actividad = {}
    for id_act, rol_lugar, id_lugar in lugares_act:
        lugares_por_actividad.setdefault(id_act, set()).add(id_lugar)

    def es_redundante(predicado, origen, destino):
        if predicado in ("crm:P14i_performed", "crm:P14_carried_out_by"):
            return agente_por_actividad.get(destino) == origen or agente_por_actividad.get(origen) == destino
        if predicado == "crm:P7_took_place_at":
            return (organizacion_sede_por_actividad.get(origen) == destino
                    or destino in lugares_por_actividad.get(origen, set()))
        return False

    cur.execute("SELECT * FROM relaciones_grafo_lod")
    editable, derivadas = [], []
    for r in cur.fetchall():
        fila = (r["id_relacion"], r["id_origen"], r["predicado_cidoc"], r["id_destino"], r["anio_edtf"], r["descripcion_semantica"])
        if es_redundante(r["predicado_cidoc"], r["id_origen"], r["id_destino"]):
            derivadas.append(fila)
        else:
            editable.append(fila)
    escribir_csv("relaciones_grafo_lod", ["id_relacion", "id_origen", "predicado_cidoc", "id_destino", "anio_edtf", "descripcion_semantica"], editable)

    reportes_dir = ROOT / "data" / "reportes"
    reportes_dir.mkdir(parents=True, exist_ok=True)
    with open(reportes_dir / "relaciones_derivadas_automaticamente.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id_relacion", "id_origen", "predicado_cidoc", "id_destino", "anio_edtf", "descripcion_semantica", "motivo"])
        for fila in derivadas:
            w.writerow(list(fila) + ["Verificado fila por fila: coincide exactamente con actividades.id_agente, con id_organizacion (rol_organizacion='sede') o con actividades_lugares; se deriva automáticamente al construir el grafo (ver MODELO_ENTIDAD_RELACION.md §4)."])
    print(f"  relaciones_derivadas_automaticamente.csv: {len(derivadas)} filas retiradas de relaciones_grafo_lod.csv ({len(derivadas)}/{len(derivadas)+len(editable)} = {len(derivadas)/(len(derivadas)+len(editable)):.0%})")

    if sin_resolver_conceptos:
        with open(reportes_dir / "conceptos_espaciales_sin_resolver.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id_evento_geo", "concepto_libre"])
            w.writerows(sin_resolver_conceptos)
        print(f"  conceptos_espaciales_sin_resolver.csv: {len(sin_resolver_conceptos)} filas (concepto_espacial sin match en tesauro_conceptos, preservado en concepto_libre)")

    print("\nExportación completa.")


if __name__ == "__main__":
    main()
