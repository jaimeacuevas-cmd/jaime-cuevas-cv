#!/usr/bin/env python3
"""Genera un explorador visual HTML autocontenido de la base de datos relacional SQLite (db/jaime_cuevas.db).

Adaptado del mismo patrón ya usado en el proyecto hermano `coleccion_maturana`
(scripts/generar_visor_db.py): lee en vivo las 26 tablas de `db/jaime_cuevas.db`
y genera `productos/visor_base_jaime_cuevas.html` (funciona 100% offline
abriéndolo con doble clic en cualquier navegador moderno, sin servidor ni
dependencias). `cargar_db()` es genérica (introspección PRAGMA, sin asumir
nombres de tabla) y se reutiliza casi sin cambios; el resto -- bloques,
entidades con ficha relacional, badges, KPIs y consultas -- se reescribió
para el esquema propio de este proyecto (ver MODELO_ENTIDAD_RELACION.md).

Uso:
    python3 -I scripts/build.py          (regenera db/jaime_cuevas.db primero)
    python3 -I scripts/generar_visor_db.py
"""
from __future__ import annotations

import datetime
import json
import sqlite3
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DB_PATH = RAIZ / "db" / "jaime_cuevas.db"
OUT_PATH = RAIZ / "productos" / "visor_base_jaime_cuevas.html"

BLOQUES = {
    "Bloque 1 · Núcleo (Personas, Organizaciones, Lugares)": [
        "personas", "organizaciones", "lugares", "personas_identificadores",
        "personas_roles", "personas_nacionalidades",
    ],
    "Bloque 2 · Actividades (E7_Activity unificada)": [
        "tipos_actividad", "actividades",
        "actividades_formacion", "actividades_publicacion", "actividades_exposicion",
        "actividades_medio", "actividades_portafolio",
        "actividades_agentes", "actividades_palabras_clave", "actividades_lugares",
    ],
    "Bloque 3 · Geografía (Cartografía)": [
        "eventos_geograficos", "eventos_geograficos_escalas", "eventos_geograficos_conceptos",
    ],
    "Bloque 4 · Autoridades Externas (Wikidata/ORCID/GeoNames)": [
        "personas_autoridades", "organizaciones_autoridades", "lugares_autoridades",
    ],
    "Bloque 5 · Tesauro y Gobernanza RDF": [
        "tesauro_facetas", "tesauro_conceptos", "tesauro_conceptos_alt_labels",
        "tesauro_conceptos_relaciones", "predicados_permitidos", "relaciones_grafo_lod",
    ],
}

# Este esquema no define vistas SQL (a diferencia de coleccion_maturana).
VISTAS: list[str] = []


def cargar_db(db_path: Path) -> dict:
    if not db_path.exists():
        raise FileNotFoundError(f"No existe {db_path}. Ejecuta primero: python3 -I scripts/build.py")
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    tablas_db = [r[0] for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )]
    vistas_db = [r[0] for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type='view' ORDER BY name"
    )]

    tables_data = {}
    columns_meta = {}
    fk_meta = {}

    for t in tablas_db:
        cols = [r[1] for r in cur.execute(f"PRAGMA table_info({t})")]
        fks = [
            {"from": r[3], "table": r[2], "to": r[4]}
            for r in cur.execute(f"PRAGMA foreign_key_list({t})")
        ]
        rows = [dict(r) for r in cur.execute(f"SELECT * FROM {t}")]
        columns_meta[t] = cols
        fk_meta[t] = fks
        tables_data[t] = rows

    views_data = {}
    for v in vistas_db:
        rows = [dict(r) for r in cur.execute(f"SELECT * FROM {v}")]
        cols = [d[0] for d in cur.execute(f"SELECT * FROM {v} LIMIT 0").description]
        columns_meta[v] = cols
        views_data[v] = rows

    n_triggers = cur.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='trigger'").fetchone()[0]
    con.close()

    return {
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "db_name": db_path.name,
        "n_tables": len(tablas_db),
        "n_views": len(vistas_db),
        "n_triggers": n_triggers,
        "bloques": BLOQUES,
        "vistas": [v for v in VISTAS if v in vistas_db] + [v for v in vistas_db if v not in VISTAS],
        "columns": columns_meta,
        "fks": fk_meta,
        "tables": tables_data,
        "views": views_data,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Explorador Relacional 3FN — Dataset Maestro de Jaime Cuevas</title>
<style>
  :root {
    --bg: #f4f6f9;
    --surface: #ffffff;
    --surface-alt: #f8fafc;
    --navy: #1b365d;
    --navy-light: #2c5282;
    --accent: #2563eb;
    --accent-soft: #eff6ff;
    --border: #d8e0ea;
    --text: #1a202c;
    --muted: #5a6778;
    --ok-bg: #dcfce7; --ok-fg: #166534;
    --warn-bg: #fef3c7; --warn-fg: #92400e;
    --info-bg: #dbeafe; --info-fg: #1e40af;
    --err-bg: #fee2e2; --err-fg: #991b1b;
    --purple-bg: #f3e8ff; --purple-fg: #6b21a8;
    --radius: 8px;
    --font: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    --mono: ui-monospace, SFMono-Regular, Consolas, monospace;
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; background: var(--bg); color: var(--text); font-family: var(--font); font-size: 14px; line-height: 1.45; }

  .sr-only {
    position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
    overflow: hidden; clip-path: inset(50%); white-space: nowrap; border: 0;
  }

  header.app-header {
    background: var(--navy); color: #fff; padding: 14px 22px;
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
    border-block-end: 3px solid #c69214;
  }
  .brand h1 { margin: 0; font-size: 1.15rem; font-weight: 700; letter-spacing: 0.01em; }
  .brand p { margin: 2px 0 0; font-size: 0.82rem; color: #cbd5e1; }
  .header-meta { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
  .pill {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 3px 10px; border-radius: 999px; font-size: 0.78rem; font-weight: 600;
    background: rgba(255,255,255,0.14); color: #fff;
  }
  .pill.ok { background: #166534; }

  .tabs-bar {
    background: var(--surface); border-block-end: 1px solid var(--border);
    padding: 0 22px; display: flex; align-items: center; justify-content: space-between; gap: 12px;
  }
  .tablist { display: flex; overflow-x: auto; gap: 4px; }
  .tablist [role="tab"] {
    position: relative; flex: none; background: transparent; border: 0;
    padding: 12px 16px; cursor: pointer; font: inherit; font-weight: 600; color: var(--muted);
    white-space: nowrap;
  }
  .tablist [role="tab"]:hover { color: var(--navy); }
  .tablist [role="tab"]:focus-visible { outline: 2px solid var(--accent); outline-offset: -3px; }
  .tablist [role="tab"][aria-selected="true"] { color: var(--navy); }
  .tablist [role="tab"][aria-selected="true"]::after {
    content: ""; position: absolute; inset: auto 0 0; border-block-end: 3px solid var(--navy);
  }
  .nav-back-btn {
    padding: 6px 12px; border-radius: 6px; border: 1px solid var(--border); background: var(--surface-alt);
    color: var(--navy); font: inherit; font-size: 0.82rem; font-weight: 600; cursor: pointer;
  }
  .nav-back-btn:disabled { opacity: 0.45; cursor: not-allowed; }
  .nav-back-btn:not(:disabled):hover { background: var(--accent-soft); border-color: var(--accent); }

  main { padding: 18px 22px 40px; max-width: 1680px; margin: 0 auto; }
  [role="tabpanel"][hidden] { display: none; }

  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 12px; margin-block-end: 18px; }
  .kpi {
    background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
    padding: 14px 16px; cursor: pointer; transition: border-color 0.15s;
  }
  .kpi:hover { border-color: var(--accent); }
  .kpi .num { font-size: 1.65rem; font-weight: 700; color: var(--navy); line-height: 1.1; }
  .kpi .lbl { font-size: 0.8rem; color: var(--muted); margin-top: 4px; font-weight: 600; }
  .kpi .sub { font-size: 0.75rem; color: var(--muted); margin-top: 4px; }

  .dash-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 16px; }
  .card {
    background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
    padding: 16px 18px; margin-block-end: 14px;
  }
  .card h2, .card h3 { margin: 0 0 12px; font-size: 1rem; color: var(--navy); }
  .bar-row { display: grid; grid-template-columns: 185px 1fr 78px; align-items: center; gap: 10px; margin-block-end: 7px; font-size: 0.84rem; }
  .bar-track { height: 10px; background: #e2e8f0; border-radius: 99px; overflow: hidden; }
  .bar-fill { height: 100%; background: var(--navy); border-radius: 99px; }
  .bar-fill.ok { background: #16a34a; }
  .bar-fill.warn { background: #d97706; }

  .split { display: grid; grid-template-columns: 360px 1fr; gap: 16px; align-items: start; }
  @media (max-width: 960px) { .split { grid-template-columns: 1fr; } }

  .sidebar {
    background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
    padding: 12px; position: sticky; top: 12px; max-height: calc(100vh - 90px);
    display: flex; flex-direction: column; gap: 10px;
  }
  .entity-switch { display: flex; flex-wrap: wrap; gap: 5px; }
  .entity-btn {
    padding: 5px 10px; border-radius: 6px; border: 1px solid var(--border); background: var(--surface-alt);
    font: inherit; font-size: 0.8rem; font-weight: 600; color: var(--text); cursor: pointer;
  }
  .entity-btn.active { background: var(--navy); color: #fff; border-color: var(--navy); }

  .filters { display: flex; flex-direction: column; gap: 6px; }
  .filters input, .filters select, .toolbar input, .toolbar select {
    width: 100%; padding: 7px 10px; border: 1px solid var(--border); border-radius: 6px;
    font: inherit; font-size: 0.85rem; background: #fff; color: var(--text);
  }
  .filter-row { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
  .list-count { font-size: 0.78rem; color: var(--muted); font-weight: 600; }

  .item-list { overflow-y: auto; flex: 1; border-top: 1px solid var(--border); padding-top: 6px; }
  .list-item {
    width: 100%; text-align: left; background: transparent; border: 1px solid transparent;
    border-radius: 6px; padding: 8px 10px; cursor: pointer; display: block; margin-block-end: 4px;
    font: inherit; color: var(--text);
  }
  .list-item:hover { background: var(--surface-alt); border-color: var(--border); }
  .list-item.active { background: var(--accent-soft); border-color: var(--accent); }
  .list-item .item-title { font-weight: 600; font-size: 0.88rem; color: var(--navy); }
  .list-item .item-meta { font-size: 0.76rem; color: var(--muted); margin-top: 2px; display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }

  .detail-pane { min-width: 0; }
  .detail-header {
    background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
    padding: 16px 20px; margin-block-end: 14px; border-inline-start: 4px solid var(--navy);
  }
  .detail-header .id-line { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 6px; }
  .detail-header h2 { margin: 0 0 8px; font-size: 1.25rem; color: var(--navy); }
  .kv-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 10px 16px; margin-top: 10px; }
  .kv { font-size: 0.85rem; }
  .kv .k { font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.03em; color: var(--muted); font-weight: 700; }
  .kv .v { margin-top: 2px; word-break: break-word; }

  .badge {
    display: inline-block; padding: 2px 7px; border-radius: 4px; font-size: 0.73rem; font-weight: 700;
    font-family: var(--mono); vertical-align: middle;
  }
  .b-id { background: #e2e8f0; color: #1e293b; }
  .b-ok { background: var(--ok-bg); color: var(--ok-fg); }
  .b-warn { background: var(--warn-bg); color: var(--warn-fg); }
  .b-info { background: var(--info-bg); color: var(--info-fg); }
  .b-err { background: var(--err-bg); color: var(--err-fg); }
  .b-purple { background: var(--purple-bg); color: var(--purple-fg); }

  .fk-link {
    display: inline-flex; align-items: center; gap: 4px; padding: 1px 6px;
    border-radius: 4px; border: 1px solid #bfdbfe; background: #eff6ff; color: #1d4ed8;
    font-family: var(--mono); font-size: 0.78rem; font-weight: 600; cursor: pointer;
    text-decoration: none;
  }
  .fk-link:hover { background: #dbeafe; border-color: #2563eb; }
  .fk-label { font-family: var(--font); font-weight: 500; color: var(--text); margin-inline-start: 4px; }
  .edtf-val { display: inline-flex; align-items: baseline; flex-wrap: wrap; gap: 4px; }
  .edtf-val code {
    font-family: var(--mono); font-size: 0.8rem; background: #f1f5f9;
    padding: 1px 5px; border-radius: 4px; color: #1e293b; border-bottom: 1px dotted #94a3b8;
    cursor: help;
  }
  .edtf-hint { font-size: 0.76rem; color: var(--muted); font-style: italic; }

  .sqlite-layout { display: grid; grid-template-columns: 300px 1fr; gap: 16px; align-items: start; }
  @media (max-width: 960px) { .sqlite-layout { grid-template-columns: 1fr; } }
  .tbl-nav {
    background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
    padding: 10px; position: sticky; top: 12px; max-height: calc(100vh - 90px); overflow-y: auto;
  }
  .tbl-group-title {
    font-size: 0.73rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em;
    color: var(--muted); padding: 10px 6px 4px;
  }
  .tbl-btn {
    width: 100%; display: flex; justify-content: space-between; align-items: center;
    padding: 5px 8px; border: 0; border-radius: 5px; background: transparent;
    font-family: var(--mono); font-size: 0.8rem; color: var(--text); cursor: pointer; text-align: left;
  }
  .tbl-btn:hover { background: var(--surface-alt); }
  .tbl-btn.active { background: var(--navy); color: #fff; }
  .tbl-btn .cnt { font-size: 0.72rem; opacity: 0.8; padding: 1px 6px; border-radius: 99px; background: rgba(100,116,139,0.16); }
  .tbl-btn.active .cnt { background: rgba(255,255,255,0.22); }

  .toolbar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-block-end: 10px; }
  .toolbar input { flex: 1; min-width: 220px; }
  .toolbar select { width: auto; min-width: 160px; }

  .table-wrapper {
    overflow: auto; max-inline-size: 100%; max-block-size: min(68vh, 660px);
    border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface);
    container-type: inline-size;
  }
  table.data-table {
    width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.82rem;
    min-inline-size: 620px;
  }
  table.data-table caption {
    text-align: left; padding: 8px 12px; font-weight: 700; color: var(--navy);
    background: var(--surface-alt); border-block-end: 1px solid var(--border);
  }
  table.data-table thead { position: sticky; inset-block-start: 0; z-index: 2; }
  table.data-table th {
    background: #eef2f7; color: var(--navy); font-weight: 700; text-align: left;
    border-block-end: 2px solid var(--border); border-inline-end: 1px solid #e2e8f0;
    padding: 7px 10px; white-space: nowrap;
  }
  table.data-table th:has(> button) { padding: 0; }
  table.data-table th > button {
    width: 100%; min-height: 30px; padding: 7px 10px; border: 0; background: transparent;
    font: inherit; color: inherit; cursor: pointer; display: flex; align-items: center; justify-content: space-between; gap: 6px;
    text-align: left;
  }
  table.data-table th > button:hover { background: #e2e8f0; }
  table.data-table th > button:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
  table.data-table th[aria-sort="ascending"] > button::after { content: "▲"; font-size: 0.7rem; }
  table.data-table th[aria-sort="descending"] > button::after { content: "▼"; font-size: 0.7rem; }
  table.data-table th:not([aria-sort]) > button::after { content: "⇅"; opacity: 0.35; font-size: 0.7rem; }

  table.data-table td {
    padding: 6px 10px; border-block-end: 1px solid #edf2f7; border-inline-end: 1px solid #f1f5f9;
    vertical-align: top; max-width: 340px; overflow-wrap: anywhere;
  }
  table.data-table tbody tr:nth-child(even) td { background: #fafbfd; }
  table.data-table tbody tr:hover td { background: #eff6ff; }
  .cell-trunc { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }

  .query-pills { display: flex; flex-wrap: wrap; gap: 8px; margin-block-end: 14px; }
  .q-btn {
    padding: 8px 14px; border-radius: 6px; border: 1px solid var(--border); background: var(--surface);
    font: inherit; font-size: 0.84rem; font-weight: 600; color: var(--navy); cursor: pointer;
  }
  .q-btn:hover { border-color: var(--accent); background: var(--accent-soft); }
  .q-btn.active { background: var(--navy); color: #fff; border-color: var(--navy); }
  .empty-state { padding: 24px; text-align: center; color: var(--muted); font-style: italic; }
</style>
</head>
<body>
<header class="app-header">
  <div class="brand">
    <h1>Explorador Relacional 3FN — Dataset Maestro de Jaime Cuevas</h1>
    <p>Simulación fiel e interactiva de <code>db/jaime_cuevas.db</code> · Solo lectura (no edita nada) · Navegación por claves foráneas</p>
  </div>
  <div class="header-meta" id="header-meta"></div>
</header>

<div class="tabs-bar">
  <div class="tablist" role="tablist" aria-label="Modos de exploración de la base de datos">
    <button type="button" role="tab" id="tab-resumen" aria-selected="true">1. Resumen y Diagnóstico</button>
    <button type="button" role="tab" id="tab-fichas" aria-selected="false">2. Fichas Relacionales (Personas, Organizaciones, Lugares, Actividades)</button>
    <button type="button" role="tab" id="tab-sqlite" aria-selected="false">3. Explorador SQLite</button>
    <button type="button" role="tab" id="tab-consultas" aria-selected="false">4. Consultas Analíticas Rápidas</button>
  </div>
  <button type="button" class="nav-back-btn" id="btn-back" disabled>← Volver</button>
</div>

<div id="live-status" role="status" class="sr-only"></div>

<main>
  <!-- TAB 1: RESUMEN -->
  <section role="tabpanel" id="panel-resumen" aria-labelledby="tab-resumen">
    <div class="kpi-grid" id="kpi-grid"></div>
    <div class="dash-grid">
      <div class="card">
        <h2 id="dash-actividades-title">Cobertura de las Actividades</h2>
        <div id="dash-actividades"></div>
      </div>
      <div class="card">
        <h2>Estado de Verificación de Autoridades Externas</h2>
        <div id="dash-autoridades"></div>
      </div>
      <div class="card">
        <h2>Personas por <code>tipo_agente</code></h2>
        <div id="dash-tipo-agente"></div>
      </div>
      <div class="card">
        <h2>Actividades por <code>tipo_actividad</code> (E7_Activity)</h2>
        <div id="dash-tipo-actividad"></div>
      </div>
    </div>
  </section>

  <!-- TAB 2: FICHAS RELACIONALES -->
  <section role="tabpanel" id="panel-fichas" aria-labelledby="tab-fichas" hidden>
    <div class="split">
      <aside class="sidebar">
        <div class="entity-switch" id="entity-switch"></div>
        <div class="filters">
          <input type="search" id="ficha-search" placeholder="Buscar por nombre, título, ID…" aria-label="Buscar registro">
          <div class="filter-row" id="ficha-extra-filters"></div>
        </div>
        <div class="list-count" id="ficha-count"></div>
        <div class="item-list" id="ficha-list"></div>
      </aside>
      <div class="detail-pane" id="ficha-detail">
        <div class="card empty-state">Selecciona un registro en la lista izquierda para inspeccionar todas sus relaciones.</div>
      </div>
    </div>
  </section>

  <!-- TAB 3: EXPLORADOR SQLITE -->
  <section role="tabpanel" id="panel-sqlite" aria-labelledby="tab-sqlite" hidden>
    <div class="sqlite-layout">
      <nav class="tbl-nav" id="tbl-nav" aria-label="Tablas de SQLite"></nav>
      <div style="min-width:0;">
        <div class="toolbar">
          <input type="search" id="sql-search" placeholder="Filtrar filas en la tabla actual…" aria-label="Filtrar filas">
          <select id="sql-filter-verif" aria-label="Filtrar por estado de verificación">
            <option value="">Verificación: todas</option>
            <option value="verificado">Solo verificado</option>
            <option value="sin_verificar">Solo sin_verificar</option>
            <option value="descartado">Solo descartado</option>
          </select>
        </div>
        <div id="sql-table-container"></div>
      </div>
    </div>
  </section>

  <!-- TAB 4: CONSULTAS RÁPIDAS -->
  <section role="tabpanel" id="panel-consultas" aria-labelledby="tab-consultas" hidden>
    <div class="card">
      <h2>Consultas analíticas predefinidas sobre la base viva</h2>
      <p style="margin:0 0 12px; color:var(--muted);">Haz clic en cualquier consulta para auditar la base y saltar directamente a cada ficha.</p>
      <div class="query-pills" id="query-pills"></div>
      <div id="query-output"></div>
    </div>
  </section>
</main>

<script type="application/json" id="db-payload">__JSON_PAYLOAD__</script>
<script>
(() => {
  const DB = JSON.parse(document.getElementById('db-payload').textContent);
  const T = DB.tables;
  const collator = new Intl.Collator('es', { numeric: true, sensitivity: 'base' });
  const liveStatus = document.getElementById('live-status');

  // --- Indexes for fast O(1) relational JOIN lookups ---
  const byId = {
    personas: Object.fromEntries(T.personas.map(r => [r.id_agente, r])),
    organizaciones: Object.fromEntries(T.organizaciones.map(r => [r.id_organizacion, r])),
    lugares: Object.fromEntries(T.lugares.map(r => [r.id_lugar, r])),
    actividades: Object.fromEntries(T.actividades.map(r => [r.id_actividad, r])),
    tesauro_conceptos: Object.fromEntries(T.tesauro_conceptos.map(r => [r.id_concepto, r])),
    actividades_formacion: Object.fromEntries(T.actividades_formacion.map(r => [r.id_actividad, r])),
    actividades_publicacion: Object.fromEntries(T.actividades_publicacion.map(r => [r.id_actividad, r])),
    actividades_exposicion: Object.fromEntries(T.actividades_exposicion.map(r => [r.id_actividad, r])),
    actividades_medio: Object.fromEntries(T.actividades_medio.map(r => [r.id_actividad, r])),
    actividades_portafolio: Object.fromEntries(T.actividades_portafolio.map(r => [r.id_actividad, r])),
  };

  // rol_principal/nacionalidad salen de personas (ver db/schema.sql §9): se
  // reagrupan aquí en {id_agente: [valores en orden]} para mostrarlas igual
  // que antes (lista ordenada), ya reflejando la atomización real.
  const rolesPorPersona = {};
  T.personas_roles.slice().sort((a,b)=>a.orden-b.orden).forEach(r => (rolesPorPersona[r.id_agente] ||= []).push(r.rol));
  const nacionalidadesPorPersona = {};
  T.personas_nacionalidades.slice().sort((a,b)=>a.orden-b.orden).forEach(r => (nacionalidadesPorPersona[r.id_agente] ||= []).push(r.nacionalidad));

  const PREFIX_MAP = {
    'PER_': 'personas', 'ORG_': 'organizaciones', 'LOC_': 'lugares', 'VOC_': 'tesauro_conceptos',
    'EDU_': 'actividades', 'CAR_': 'actividades', 'PUB_': 'actividades', 'EXP_': 'actividades',
    'PRJ_': 'actividades', 'COM_': 'actividades', 'DIG_': 'actividades',
  };
  const ID_RE = /^(PER|ORG|LOC|VOC|EDU|CAR|PUB|EXP|PRJ|COM|DIG)_\d+$/;

  function esc(val) {
    if (val === null || val === undefined) return '';
    return String(val)
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;')
      .replaceAll("'", '&#39;');
  }

  function labelFor(id) {
    if (!id || typeof id !== 'string') return '';
    const pref = id.slice(0, 4);
    const tbl = PREFIX_MAP[pref];
    if (!tbl || !byId[tbl] || !byId[tbl][id]) return '';
    const r = byId[tbl][id];
    if (tbl === 'personas') return r.nombre_completo;
    if (tbl === 'organizaciones') return r.nombre_oficial;
    if (tbl === 'lugares') return r.toponimo;
    if (tbl === 'actividades') return r.titulo;
    if (tbl === 'tesauro_conceptos') return r.termino_preferente;
    return '';
  }

  function conceptLabel(cid) {
    return cid && byId.tesauro_conceptos[cid] ? byId.tesauro_conceptos[cid].termino_preferente : (cid || '—');
  }

  function fkHtml(id, showLabel = true) {
    if (!id) return '<span style="color:var(--muted)">—</span>';
    const pref = String(id).slice(0, 4);
    const tbl = PREFIX_MAP[pref];
    const lbl = labelFor(id);
    if (!tbl || !lbl) return `<span class="badge b-id">${esc(id)}</span>`;
    const shortLbl = lbl.length > 68 ? lbl.slice(0, 65) + '…' : lbl;
    return `<button type="button" class="fk-link" data-jump-tbl="${esc(tbl)}" data-jump-id="${esc(id)}">${esc(id)}</button>` +
      (showLabel ? `<span class="fk-label">${esc(shortLbl)}</span>` : '');
  }

  function formatRichText(text) {
    if (text === null || text === undefined || text === '') return '';
    return esc(text).replaceAll('\n', '<br>');
  }

  function edtfHuman(raw) {
    if (!raw || typeof raw !== 'string') return '';
    const s = raw.trim();
    if (!s) return '';
    const parsePart = (p) => {
      if (!p) return '';
      const approx = p.endsWith('~');
      const unc = p.endsWith('?');
      const both = p.endsWith('%');
      const core = (approx || unc || both) ? p.slice(0, -1) : p;
      let txt = core;
      if (/^\d{2}XX$/i.test(core)) {
        const cent = parseInt(core.slice(0, 2), 10) + 1;
        txt = `siglo ${cent}`;
      } else if (/^\d{3}X$/i.test(core)) {
        txt = `década de ${core.slice(0, 3)}0`;
      }
      if (both) return `aprox. ${txt} (incierto)`;
      if (approx) return `aprox. ${txt}`;
      if (unc) return `${txt} (incierto)`;
      return txt;
    };
    if (s.startsWith('../')) return `anterior o hasta ${parsePart(s.slice(3))}`;
    if (s.endsWith('/..')) return `desde ${parsePart(s.slice(0, -3))} en adelante`;
    if (s.includes('/')) {
      const [a, b] = s.split('/');
      return `entre ${parsePart(a)} y ${parsePart(b)}`;
    }
    if (/[~?%X]/i.test(s)) return parsePart(s);
    return '';
  }

  function formatEdtf(raw) {
    if (raw === null || raw === undefined || raw === '') return '<span style="color:var(--muted)">—</span>';
    const s = String(raw).trim();
    const human = edtfHuman(s);
    if (!human) return `<span title="Fecha EDTF: ${esc(s)}">${esc(s)}</span>`;
    return `<span class="edtf-val" title="EDTF: ${esc(s)} → ${esc(human)}"><code>${esc(s)}</code><span class="edtf-hint">(${esc(human)})</span></span>`;
  }

  function formatEdtfRange(a, b) {
    if (!a && !b) return '<span style="color:var(--muted)">—</span>';
    if (a && b) return `${formatEdtf(a)} → ${formatEdtf(b)}`;
    return formatEdtf(a || b);
  }

  function badgeVerif(v) {
    if (!v) return '';
    const cls = v === 'verificado' ? 'b-ok' : v === 'descartado' ? 'b-err' : 'b-warn';
    return `<span class="badge ${cls}">${esc(v)}</span>`;
  }
  function badgeBool(v) {
    return v ? '<span class="badge b-ok">Sí</span>' : '<span class="badge b-id">No</span>';
  }

  // --- Navigation History ---
  const navStack = [];
  const btnBack = document.getElementById('btn-back');
  let activeTab = 'resumen';
  let activeEntity = 'personas';
  let activeRecordId = T.personas[0]?.id_agente || null;
  let activeSqlTable = 'personas';

  function pushHistory() {
    navStack.push({ activeTab, activeEntity, activeRecordId, activeSqlTable });
    if (navStack.length > 40) navStack.shift();
    btnBack.disabled = navStack.length === 0;
  }

  btnBack.addEventListener('click', () => {
    const prev = navStack.pop();
    btnBack.disabled = navStack.length === 0;
    if (!prev) return;
    activeEntity = prev.activeEntity;
    activeRecordId = prev.activeRecordId;
    activeSqlTable = prev.activeSqlTable;
    selectTab(prev.activeTab, false);
    if (prev.activeTab === 'fichas') { renderEntitySwitch(); renderFichaFilters(); renderFichaList(); renderFichaDetail(); }
    if (prev.activeTab === 'sqlite') { renderSqlNav(); renderSqlTable(); }
  });

  document.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-jump-tbl]');
    if (!btn) return;
    jumpTo(btn.dataset.jumpTbl, btn.dataset.jumpId);
  });

  function jumpTo(tbl, id) {
    pushHistory();
    if (['personas', 'organizaciones', 'lugares', 'actividades'].includes(tbl)) {
      activeEntity = tbl;
      activeRecordId = id;
      selectTab('fichas', false);
      renderEntitySwitch();
      document.getElementById('ficha-search').value = '';
      renderFichaFilters();
      renderFichaList();
      renderFichaDetail();
    } else {
      activeSqlTable = tbl;
      selectTab('sqlite', false);
      document.getElementById('sql-search').value = id;
      renderSqlNav();
      renderSqlTable();
    }
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  // --- Tabs with keyboard arrow support ---
  const tabBtns = [...document.querySelectorAll('.tablist [role="tab"]')];
  const tabIds = ['resumen', 'fichas', 'sqlite', 'consultas'];

  function selectTab(name, recordHistory = true) {
    if (recordHistory && name !== activeTab) pushHistory();
    activeTab = name;
    tabIds.forEach((t, idx) => {
      const btn = tabBtns[idx];
      const panel = document.getElementById('panel-' + t);
      const isSel = t === name;
      btn.setAttribute('aria-selected', String(isSel));
      btn.tabIndex = isSel ? 0 : -1;
      panel.hidden = !isSel;
    });
  }

  tabBtns.forEach((btn, idx) => {
    btn.addEventListener('click', () => selectTab(tabIds[idx]));
    btn.addEventListener('keydown', (e) => {
      let next = null;
      if (e.key === 'ArrowRight') next = (idx + 1) % tabBtns.length;
      if (e.key === 'ArrowLeft') next = (idx - 1 + tabBtns.length) % tabBtns.length;
      if (e.key === 'Home') next = 0;
      if (e.key === 'End') next = tabBtns.length - 1;
      if (next !== null) {
        e.preventDefault();
        tabBtns[next].focus();
        selectTab(tabIds[next]);
      }
    });
  });

  // --- Header Meta ---
  const totalRows = Object.values(T).reduce((acc, arr) => acc + arr.length, 0);
  document.getElementById('header-meta').innerHTML = `
    <span class="pill">${DB.n_tables} tablas · ${DB.n_triggers} disparadores</span>
    <span class="pill">${totalRows.toLocaleString('es-CL')} registros</span>
    <span class="pill">Corte: ${esc(DB.generated_at)}</span>
  `;

  // =========================================================================
  // TAB 1: DASHBOARD / RESUMEN
  // =========================================================================
  function renderDashboard() {
    const autoridadesAll = [...T.personas_autoridades, ...T.organizaciones_autoridades, ...T.lugares_autoridades];
    const nLugaresConCoords = T.lugares.filter(l => l.latitud !== null && l.longitud !== null).length;

    const kpis = [
      { num: T.personas.length, lbl: 'Personas', sub: `${new Set(T.personas.map(p=>p.tipo_agente)).size} tipos de agente`, action: () => jumpTo('personas', T.personas[0]?.id_agente) },
      { num: T.organizaciones.length, lbl: 'Organizaciones', sub: 'Museos, universidades, medios…', action: () => jumpTo('organizaciones', T.organizaciones[0]?.id_organizacion) },
      { num: T.lugares.length, lbl: 'Lugares', sub: `${nLugaresConCoords}/${T.lugares.length} con coordenadas`, action: () => jumpTo('lugares', T.lugares[0]?.id_lugar) },
      { num: T.actividades.length, lbl: 'Actividades (E7_Activity)', sub: `${T.tipos_actividad.length} tipos distintos`, action: () => jumpTo('actividades', T.actividades[0]?.id_actividad) },
      { num: autoridadesAll.length, lbl: 'Identificadores de autoridad externa', sub: `${autoridadesAll.filter(a=>a.estado_verificacion==='verificado').length}/${autoridadesAll.length} verificados`, action: () => { activeSqlTable='personas_autoridades'; selectTab('sqlite'); renderSqlNav(); renderSqlTable(); } },
      { num: T.tesauro_conceptos.length, lbl: 'Conceptos del tesauro (SKOS)', sub: `${T.tesauro_facetas.length} facetas · ${T.tesauro_conceptos_alt_labels.length} alt_labels`, action: () => { activeSqlTable='tesauro_conceptos'; selectTab('sqlite'); renderSqlNav(); renderSqlTable(); } },
      { num: T.relaciones_grafo_lod.length, lbl: 'Relaciones LOD (no derivables)', sub: `${new Set(T.relaciones_grafo_lod.map(r=>r.predicado_cidoc)).size} predicados distintos`, action: () => { activeSqlTable='relaciones_grafo_lod'; selectTab('sqlite'); renderSqlNav(); renderSqlTable(); } },
      { num: T.personas_identificadores.length, lbl: 'Identificadores de perfil', sub: 'LinkedIn, Academia.edu, Google Scholar…', action: () => { activeSqlTable='personas_identificadores'; selectTab('sqlite'); renderSqlNav(); renderSqlTable(); } },
    ];
    const kpiGrid = document.getElementById('kpi-grid');
    kpiGrid.innerHTML = '';
    kpis.forEach(k => {
      const d = document.createElement('div');
      d.className = 'kpi';
      d.tabIndex = 0;
      d.innerHTML = `<div class="num">${k.num}</div><div class="lbl">${esc(k.lbl)}</div><div class="sub">${esc(k.sub)}</div>`;
      d.addEventListener('click', k.action);
      d.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); k.action(); } });
      kpiGrid.appendChild(d);
    });

    const nA = T.actividades.length || 1;
    document.getElementById('dash-actividades-title').textContent = `Cobertura de las Actividades (${T.actividades.length} registros)`;
    const covActividades = [
      ['Con organización asociada', T.actividades.filter(a => a.id_organizacion).length],
      ['Con lugar vinculado', new Set(T.actividades_lugares.map(x=>x.id_actividad)).size],
      ['Con agentes adicionales', new Set(T.actividades_agentes.map(x=>x.id_actividad)).size],
      ['Con palabras clave', new Set(T.actividades_palabras_clave.map(x=>x.id_actividad)).size],
      ['Con periodo de inicio', T.actividades.filter(a => a.periodo_inicio).length],
      ['Con URL principal', T.actividades.filter(a => a.url_principal).length],
    ];
    document.getElementById('dash-actividades').innerHTML = covActividades.map(([lbl, v]) => {
      const pct = Math.round((v / nA) * 100);
      return `<div class="bar-row"><span>${esc(lbl)}</span><div class="bar-track"><div class="bar-fill ${pct>=60?'ok':pct<25?'warn':''}" style="width:${pct}%"></div></div><span><b>${v}/${nA}</b> (${pct}%)</span></div>`;
    }).join('');

    const nAut = autoridadesAll.length || 1;
    const verifCounts = { verificado: 0, sin_verificar: 0, descartado: 0 };
    autoridadesAll.forEach(a => { verifCounts[a.estado_verificacion] = (verifCounts[a.estado_verificacion] || 0) + 1; });
    document.getElementById('dash-autoridades').innerHTML = Object.entries(verifCounts).map(([k, v]) => {
      const pct = Math.round((v / nAut) * 100);
      return `<div class="bar-row"><span>${badgeVerif(k)}</span><div class="bar-track"><div class="bar-fill ${k==='verificado'?'ok':k==='descartado'?'warn':''}" style="width:${pct}%"></div></div><span><b>${v}</b> (${pct}%)</span></div>`;
    }).join('');

    const nP = T.personas.length || 1;
    const tipoAgenteCounts = {};
    T.personas.forEach(p => { tipoAgenteCounts[p.tipo_agente] = (tipoAgenteCounts[p.tipo_agente] || 0) + 1; });
    document.getElementById('dash-tipo-agente').innerHTML = Object.entries(tipoAgenteCounts).sort((a,b)=>b[1]-a[1]).map(([k, v]) => {
      const pct = Math.round((v / nP) * 100);
      return `<div class="bar-row"><span>${esc(k)}</span><div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div><span><b>${v}</b> (${pct}%)</span></div>`;
    }).join('');

    const tipoActividadCounts = {};
    T.actividades.forEach(a => { tipoActividadCounts[a.tipo_actividad] = (tipoActividadCounts[a.tipo_actividad] || 0) + 1; });
    document.getElementById('dash-tipo-actividad').innerHTML = Object.entries(tipoActividadCounts).sort((a,b)=>b[1]-a[1]).map(([k, v]) => {
      const pct = Math.round((v / nA) * 100);
      return `<div class="bar-row"><span><code>${esc(k)}</code></span><div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div><span><b>${v}</b> (${pct}%)</span></div>`;
    }).join('');
  }

  // =========================================================================
  // TAB 2: FICHAS RELACIONALES NAVEGABLES
  // =========================================================================
  const ENTITIES = [
    { key: 'personas', label: 'Personas', pk: 'id_agente' },
    { key: 'organizaciones', label: 'Organizaciones', pk: 'id_organizacion' },
    { key: 'lugares', label: 'Lugares', pk: 'id_lugar' },
    { key: 'actividades', label: 'Actividades', pk: 'id_actividad' },
  ];

  function renderEntitySwitch() {
    const el = document.getElementById('entity-switch');
    el.innerHTML = ENTITIES.map(e =>
      `<button type="button" class="entity-btn ${e.key===activeEntity?'active':''}" data-ent="${e.key}">${e.label} (${T[e.key].length})</button>`
    ).join('');
    el.querySelectorAll('button').forEach(b => b.addEventListener('click', () => {
      activeEntity = b.dataset.ent;
      const pk = ENTITIES.find(x=>x.key===activeEntity).pk;
      activeRecordId = T[activeEntity][0]?.[pk] || null;
      document.getElementById('ficha-search').value = '';
      renderEntitySwitch();
      renderFichaFilters();
      renderFichaList();
      renderFichaDetail();
    }));
  }

  function renderFichaFilters() {
    const box = document.getElementById('ficha-extra-filters');
    if (activeEntity === 'personas') {
      const tipos = [...new Set(T.personas.map(p => p.tipo_agente))].sort();
      box.innerHTML = `
        <select id="flt-1" aria-label="Tipo de agente">
          <option value="">Tipo: todos</option>
          ${tipos.map(t => `<option value="${esc(t)}">${esc(t)}</option>`).join('')}
        </select>
        <select id="flt-2" aria-label="Filtro adicional">
          <option value="">Filtro: todos</option>
          <option value="con_actividades">Con actividades realizadas</option>
          <option value="sin_actividades">Sin actividades realizadas</option>
          <option value="con_autoridad_sin_verificar">Con autoridad sin_verificar</option>
        </select>`;
    } else if (activeEntity === 'organizaciones') {
      const tipos = [...new Set(T.organizaciones.map(o => o.tipo_institucion).filter(Boolean))].sort();
      box.innerHTML = `
        <select id="flt-1" aria-label="Tipo de institución">
          <option value="">Tipo: todos</option>
          ${tipos.map(t => `<option value="${esc(t)}">${esc(t)}</option>`).join('')}
        </select>
        <select id="flt-2" aria-label="Filtro adicional">
          <option value="">Filtro: todos</option>
          <option value="con_actividades">Con actividades asociadas</option>
          <option value="con_lugar_propio">Con lugar propio en 'lugares'</option>
          <option value="sin_lugar_propio">Sin lugar propio en 'lugares'</option>
        </select>`;
    } else if (activeEntity === 'lugares') {
      const tipos = [...new Set(T.lugares.map(l => l.tipo_lugar).filter(Boolean))].sort();
      box.innerHTML = `
        <select id="flt-1" aria-label="Tipo de lugar">
          <option value="">Tipo: todos</option>
          ${tipos.map(t => `<option value="${esc(t)}">${esc(t)}</option>`).join('')}
        </select>
        <select id="flt-2" aria-label="Filtro adicional">
          <option value="">Filtro: todos</option>
          <option value="con_coordenadas">Con coordenadas</option>
          <option value="sin_coordenadas">Sin coordenadas</option>
          <option value="is_core">Solo lugares núcleo (is_core)</option>
        </select>`;
    } else {
      const tipos = [...new Set(T.actividades.map(a => a.tipo_actividad))].sort();
      box.innerHTML = `
        <select id="flt-1" aria-label="Tipo de actividad">
          <option value="">Tipo: todos</option>
          ${tipos.map(t => `<option value="${esc(t)}">${esc(t)}</option>`).join('')}
        </select>
        <select id="flt-2" aria-label="Filtro adicional">
          <option value="">Filtro: todos</option>
          <option value="con_organizacion">Con organización asociada</option>
          <option value="sin_organizacion">Sin organización asociada</option>
          <option value="con_lugar">Con lugar vinculado</option>
          <option value="sin_lugar">Sin lugar vinculado</option>
        </select>`;
    }
    box.querySelectorAll('select').forEach(s => s.addEventListener('change', renderFichaList));
  }

  document.getElementById('ficha-search').addEventListener('input', renderFichaList);

  function renderFichaList() {
    const q = document.getElementById('ficha-search').value.trim().toLowerCase();
    const f1 = document.getElementById('flt-1')?.value || '';
    const f2 = document.getElementById('flt-2')?.value || '';
    const ent = ENTITIES.find(x => x.key === activeEntity);

    const actConOrg = new Set(T.actividades.filter(a=>a.id_organizacion).map(a=>a.id_organizacion));
    const lugaresConParentOrg = new Set(T.lugares.map(l=>l.parent_org_id).filter(Boolean));
    const actConAgenteAdicional = new Set(T.actividades_agentes.filter(x=>x.id_agente).map(x=>x.id_agente));
    const autoridadesSinVerificarPersona = new Set(T.personas_autoridades.filter(a=>a.estado_verificacion==='sin_verificar').map(a=>a.id_agente));
    const actConLugar = new Set(T.actividades_lugares.map(x=>x.id_actividad));

    const items = T[activeEntity].filter(r => {
      if (q) {
        const hay = Object.values(r).filter(Boolean).join(' ').toLowerCase();
        if (!hay.includes(q)) return false;
      }
      if (activeEntity === 'personas') {
        if (f1 && r.tipo_agente !== f1) return false;
        if (f2 === 'con_actividades' && !T.actividades.some(a=>a.id_agente===r.id_agente)) return false;
        if (f2 === 'sin_actividades' && T.actividades.some(a=>a.id_agente===r.id_agente)) return false;
        if (f2 === 'con_autoridad_sin_verificar' && !autoridadesSinVerificarPersona.has(r.id_agente)) return false;
      } else if (activeEntity === 'organizaciones') {
        if (f1 && r.tipo_institucion !== f1) return false;
        if (f2 === 'con_actividades' && !actConOrg.has(r.id_organizacion)) return false;
        if (f2 === 'con_lugar_propio' && !lugaresConParentOrg.has(r.id_organizacion)) return false;
        if (f2 === 'sin_lugar_propio' && lugaresConParentOrg.has(r.id_organizacion)) return false;
      } else if (activeEntity === 'lugares') {
        if (f1 && r.tipo_lugar !== f1) return false;
        if (f2 === 'con_coordenadas' && !(r.latitud !== null && r.longitud !== null)) return false;
        if (f2 === 'sin_coordenadas' && (r.latitud !== null && r.longitud !== null)) return false;
        if (f2 === 'is_core' && !r.is_core) return false;
      } else {
        if (f1 && r.tipo_actividad !== f1) return false;
        if (f2 === 'con_organizacion' && !r.id_organizacion) return false;
        if (f2 === 'sin_organizacion' && r.id_organizacion) return false;
        if (f2 === 'con_lugar' && !actConLugar.has(r.id_actividad)) return false;
        if (f2 === 'sin_lugar' && actConLugar.has(r.id_actividad)) return false;
      }
      return true;
    });

    document.getElementById('ficha-count').textContent = `Mostrando ${items.length} de ${T[activeEntity].length}`;
    const listEl = document.getElementById('ficha-list');
    if (!items.length) {
      listEl.innerHTML = '<div class="empty-state">Sin coincidencias</div>';
      return;
    }
    listEl.innerHTML = items.map(r => {
      const id = r[ent.pk];
      let title = '', meta = '';
      if (activeEntity === 'personas') {
        title = r.nombre_completo;
        const nAct = T.actividades.filter(a=>a.id_agente===id).length;
        meta = `<span class="badge b-id">${esc(id)}</span> <span>${esc(r.tipo_agente)}</span> · <span>${esc((nacionalidadesPorPersona[id]||[]).join(', ') || '—')}</span> · <span>${nAct} actividades</span>`;
      } else if (activeEntity === 'organizaciones') {
        title = r.nombre_oficial;
        meta = `<span class="badge b-id">${esc(id)}</span> <span>${esc(r.tipo_institucion || '—')}</span> · <span>${esc([r.ciudad, r.pais].filter(Boolean).join(', ') || '—')}</span>`;
      } else if (activeEntity === 'lugares') {
        title = r.toponimo;
        meta = `<span class="badge b-id">${esc(id)}</span> <span>${esc(r.tipo_lugar || '—')}</span> · <span>${esc([r.ciudad, r.pais].filter(Boolean).join(', ') || '—')}</span> ${(r.latitud!==null && r.longitud!==null) ? '<span class="badge b-ok">coords</span>' : ''}`;
      } else {
        title = r.titulo;
        meta = `<span class="badge b-id">${esc(id)}</span> <span><code>${esc(r.tipo_actividad)}</code></span> · <span>${esc([r.periodo_inicio, r.periodo_fin].filter(Boolean).join(' – ') || 's/f')}</span>`;
      }
      return `<button type="button" class="list-item ${id===activeRecordId?'active':''}" data-pick="${esc(id)}">
        <div class="item-title">${esc(title)}</div>
        <div class="item-meta">${meta}</div>
      </button>`;
    }).join('');

    listEl.querySelectorAll('[data-pick]').forEach(b => b.addEventListener('click', () => {
      activeRecordId = b.dataset.pick;
      listEl.querySelectorAll('.list-item').forEach(x => x.classList.toggle('active', x.dataset.pick === activeRecordId));
      renderFichaDetail();
    }));
  }

  function miniTable(headers, rowsHtml) {
    if (!rowsHtml.length) return '<p style="color:var(--muted); margin:0;">Sin registros vinculados.</p>';
    return `<div class="table-wrapper" tabindex="0" role="region" aria-label="Tabla relacionada" style="max-block-size:320px;">
      <table class="data-table">
        <thead><tr>${headers.map(h => `<th scope="col">${esc(h)}</th>`).join('')}</tr></thead>
        <tbody>${rowsHtml.join('')}</tbody>
      </table>
    </div>`;
  }

  const EXTENSION_LABELS = {
    formacion_academica: ['actividades_formacion', ['nivel_formativo', 'distincion']],
    publicacion: ['actividades_publicacion', ['tipo_publicacion', 'isbn_identificador', 'indexacion', 'drive_pdf_url']],
    exposicion_curaduria: ['actividades_exposicion', ['drive_dossier_url']],
    medio_congreso: ['actividades_medio', ['formato']],
    portafolio_digital: ['actividades_portafolio', ['repo_o_sparql_url', 'texto_alternativo_wcag']],
  };

  function renderFichaDetail() {
    const pane = document.getElementById('ficha-detail');
    if (!activeRecordId) { pane.innerHTML = '<div class="card empty-state">Selecciona un registro.</div>'; return; }

    if (activeEntity === 'personas') {
      const p = byId.personas[activeRecordId];
      if (!p) return;
      const ids = T.personas_identificadores.filter(x => x.id_agente === p.id_agente);
      const auts = T.personas_autoridades.filter(x => x.id_agente === p.id_agente);
      const actRealizadas = T.actividades.filter(x => x.id_agente === p.id_agente);
      const otrosRoles = T.actividades_agentes.filter(x => x.id_agente === p.id_agente);
      const roles = rolesPorPersona[p.id_agente] || [];
      const nacionalidades = nacionalidadesPorPersona[p.id_agente] || [];

      pane.innerHTML = `
        <div class="detail-header">
          <div class="id-line">
            <span class="badge b-id">${esc(p.id_agente)}</span>
            <span class="badge b-info">${esc(p.tipo_agente)}</span>
            ${nacionalidades.map(n => `<span class="badge b-id">${esc(n)}</span>`).join(' ')}
          </div>
          <h2>${esc(p.nombre_completo)}</h2>
          <div class="kv-grid">
            <div class="kv"><div class="k">Nombre corto</div><div class="v">${esc(p.nombre_corto || '—')}</div></div>
            <div class="kv"><div class="k">Roles — <code>personas_roles</code></div><div class="v">${roles.length ? roles.map(r => `<span class="badge b-info">${esc(r)}</span>`).join(' ') : '—'}</div></div>
            <div class="kv"><div class="k">Periodo de actividad</div><div class="v">${esc(p.periodo_actividad || '—')}</div></div>
            <div class="kv"><div class="k">Perfil / bio (URL)</div><div class="v">${p.url_perfil_o_bio ? `<a href="${esc(p.url_perfil_o_bio)}" target="_blank" rel="noopener">${esc(p.url_perfil_o_bio)}</a>` : '—'}</div></div>
          </div>
          ${p.perfil_profesional ? `<p style="margin:10px 0 0; font-size:0.84rem; color:var(--muted);"><b>Perfil profesional:</b> ${formatRichText(p.perfil_profesional)}</p>` : ''}
        </div>

        <div class="card">
          <h3>Identificadores de perfil — <code>personas_identificadores</code> (${ids.length})</h3>
          ${miniTable(['Tipo', 'Valor'], ids.map(i => `<tr><td><b>${esc(i.tipo)}</b></td><td><a href="${esc(i.valor)}" target="_blank" rel="noopener">${esc(i.valor)}</a></td></tr>`))}
        </div>

        <div class="card">
          <h3>Autoridades externas — <code>personas_autoridades</code> (${auts.length})</h3>
          ${miniTable(['Fuente', 'Identificador', 'Estado', 'Fecha', 'Observaciones'], auts.map(a => `<tr>
            <td><code>${esc(a.fuente_autoridad)}</code></td>
            <td><code>${esc(a.identificador_externo)}</code></td>
            <td>${badgeVerif(a.estado_verificacion)}</td>
            <td>${esc(a.fecha_consulta_edtf || '—')}</td>
            <td>${formatRichText(a.observaciones || '')}</td>
          </tr>`))}
        </div>

        <div class="dash-grid">
          <div class="card">
            <h3>Actividades realizadas — <code>actividades.id_agente</code> (${actRealizadas.length})</h3>
            ${miniTable(['Actividad', 'Tipo', 'Periodo', 'Organización'], actRealizadas.map(a => `<tr>
              <td>${fkHtml(a.id_actividad)}</td>
              <td><code>${esc(a.tipo_actividad)}</code></td>
              <td>${formatEdtfRange(a.periodo_inicio, a.periodo_fin)}</td>
              <td>${a.id_organizacion ? fkHtml(a.id_organizacion, false) : esc(a.institucion_libre || '—')}</td>
            </tr>`))}
          </div>
          <div class="card">
            <h3>Participación en otras actividades — <code>actividades_agentes</code> (${otrosRoles.length})</h3>
            ${miniTable(['Actividad', 'Rol', 'Orden'], otrosRoles.map(r => `<tr><td>${fkHtml(r.id_actividad)}</td><td><code>${esc(r.rol)}</code></td><td>#${esc(r.orden)}</td></tr>`))}
          </div>
        </div>
      `;
    }
    else if (activeEntity === 'organizaciones') {
      const o = byId.organizaciones[activeRecordId];
      if (!o) return;
      const auts = T.organizaciones_autoridades.filter(x => x.id_organizacion === o.id_organizacion);
      const acts = T.actividades.filter(x => x.id_organizacion === o.id_organizacion);
      const lugaresPropios = T.lugares.filter(x => x.parent_org_id === o.id_organizacion);

      pane.innerHTML = `
        <div class="detail-header">
          <div class="id-line">
            <span class="badge b-id">${esc(o.id_organizacion)}</span>
            ${o.tipo_institucion ? `<span class="badge b-info">${esc(o.tipo_institucion)}</span>` : ''}
          </div>
          <h2>${esc(o.nombre_oficial)}${o.sigla ? ` (${esc(o.sigla)})` : ''}</h2>
          <div class="kv-grid">
            <div class="kv"><div class="k">Ciudad / País</div><div class="v">${esc([o.ciudad, o.pais].filter(Boolean).join(', ') || '—')}</div></div>
            <div class="kv"><div class="k">URL oficial</div><div class="v">${o.url_oficial ? `<a href="${esc(o.url_oficial)}" target="_blank" rel="noopener">${esc(o.url_oficial)}</a>` : '—'}</div></div>
          </div>
        </div>

        <div class="card">
          <h3>Autoridades externas — <code>organizaciones_autoridades</code> (${auts.length})</h3>
          ${miniTable(['Fuente', 'Identificador', 'Estado', 'Fecha', 'Observaciones'], auts.map(a => `<tr>
            <td><code>${esc(a.fuente_autoridad)}</code></td>
            <td><code>${esc(a.identificador_externo)}</code></td>
            <td>${badgeVerif(a.estado_verificacion)}</td>
            <td>${esc(a.fecha_consulta_edtf || '—')}</td>
            <td>${formatRichText(a.observaciones || '')}</td>
          </tr>`))}
        </div>

        <div class="dash-grid">
          <div class="card">
            <h3>Actividades asociadas — <code>actividades.id_organizacion</code> (${acts.length})</h3>
            ${miniTable(['Actividad', 'Rol de la organización', 'Agente', 'Periodo'], acts.map(a => `<tr>
              <td>${fkHtml(a.id_actividad)}</td>
              <td><code>${esc(a.rol_organizacion || '—')}</code></td>
              <td>${fkHtml(a.id_agente, false)}</td>
              <td>${formatEdtfRange(a.periodo_inicio, a.periodo_fin)}</td>
            </tr>`))}
          </div>
          <div class="card">
            <h3>Lugares con esta organización como entidad matriz — <code>lugares.parent_org_id</code> (${lugaresPropios.length})</h3>
            ${miniTable(['Lugar', 'Tipo', 'Ciudad / País'], lugaresPropios.map(l => `<tr><td>${fkHtml(l.id_lugar)}</td><td>${esc(l.tipo_lugar || '—')}</td><td>${esc([l.ciudad, l.pais].filter(Boolean).join(', ') || '—')}</td></tr>`))}
          </div>
        </div>
      `;
    }
    else if (activeEntity === 'lugares') {
      const l = byId.lugares[activeRecordId];
      if (!l) return;
      const auts = T.lugares_autoridades.filter(x => x.id_lugar === l.id_lugar);
      const actLugares = T.actividades_lugares.filter(x => x.id_lugar === l.id_lugar);

      pane.innerHTML = `
        <div class="detail-header">
          <div class="id-line">
            <span class="badge b-id">${esc(l.id_lugar)}</span>
            ${l.tipo_lugar ? `<span class="badge b-info">${esc(l.tipo_lugar)}</span>` : ''}
            ${l.is_core ? '<span class="badge b-ok">núcleo</span>' : ''}
          </div>
          <h2>${esc(l.toponimo)}</h2>
          <div class="kv-grid">
            <div class="kv"><div class="k">Comuna / distrito</div><div class="v">${esc(l.comuna_distrito || '—')}</div></div>
            <div class="kv"><div class="k">Ciudad / País</div><div class="v">${esc([l.ciudad, l.pais].filter(Boolean).join(', ') || '—')}</div></div>
            <div class="kv"><div class="k">Coordenadas</div><div class="v">${(l.latitud!==null && l.longitud!==null) ? `${esc(l.latitud)}, ${esc(l.longitud)}` : '—'}</div></div>
            <div class="kv"><div class="k">Organización matriz</div><div class="v">${l.parent_org_id ? fkHtml(l.parent_org_id) : '—'}</div></div>
            <div class="kv"><div class="k">Tipo de precisión geográfica</div><div class="v">${esc(l.precision_type || '—')}</div></div>
          </div>
          ${l.descripcion ? `<p style="margin:10px 0 0; font-size:0.84rem;"><b>Descripción:</b> ${formatRichText(l.descripcion)}</p>` : ''}
          ${l.why_relevant ? `<p style="margin:6px 0 0; font-size:0.84rem; color:var(--muted);"><b>Por qué es relevante:</b> ${formatRichText(l.why_relevant)}</p>` : ''}
          ${l.micro_summary ? `<p style="margin:6px 0 0; font-size:0.84rem; color:var(--muted);"><b>Resumen:</b> ${formatRichText(l.micro_summary)}</p>` : ''}
        </div>

        <div class="card">
          <h3>Autoridades externas — <code>lugares_autoridades</code> (${auts.length})</h3>
          ${miniTable(['Fuente', 'Identificador', 'Estado', 'Fecha', 'Observaciones'], auts.map(a => `<tr>
            <td><code>${esc(a.fuente_autoridad)}</code></td>
            <td><code>${esc(a.identificador_externo)}</code></td>
            <td>${badgeVerif(a.estado_verificacion)}</td>
            <td>${esc(a.fecha_consulta_edtf || '—')}</td>
            <td>${formatRichText(a.observaciones || '')}</td>
          </tr>`))}
        </div>

        <div class="card">
          <h3>Actividades vinculadas — <code>actividades_lugares</code> (${actLugares.length})</h3>
          ${miniTable(['Actividad', 'Rol del lugar'], actLugares.map(a => `<tr><td>${fkHtml(a.id_actividad)}</td><td><code>${esc(a.rol_lugar)}</code></td></tr>`))}
        </div>
      `;
    }
    else {
      const a = byId.actividades[activeRecordId];
      if (!a) return;
      const agentesAdic = T.actividades_agentes.filter(x => x.id_actividad === a.id_actividad).sort((x,y)=>x.orden-y.orden);
      const palabrasClave = T.actividades_palabras_clave.filter(x => x.id_actividad === a.id_actividad);
      const lugares = T.actividades_lugares.filter(x => x.id_actividad === a.id_actividad);
      const geo = T.eventos_geograficos.filter(x => x.id_actividad === a.id_actividad);

      const ext = EXTENSION_LABELS[a.tipo_actividad];
      let extHtml = '';
      if (ext) {
        const [tabla, campos] = ext;
        const row = byId[tabla]?.[a.id_actividad];
        if (row) {
          extHtml = `<div class="card"><h3>Extensión específica — <code>${esc(tabla)}</code></h3><div class="kv-grid">${campos.map(c => `<div class="kv"><div class="k">${esc(c)}</div><div class="v">${row[c] ? (String(row[c]).startsWith('http') ? `<a href="${esc(row[c])}" target="_blank" rel="noopener">${esc(row[c])}</a>` : esc(row[c])) : '—'}</div></div>`).join('')}</div></div>`;
        }
      }

      const palabrasPorCategoria = {};
      palabrasClave.forEach(p => { (palabrasPorCategoria[p.categoria] ||= []).push(p.palabra); });

      pane.innerHTML = `
        <div class="detail-header">
          <div class="id-line">
            <span class="badge b-id">${esc(a.id_actividad)}</span>
            <span class="badge b-info"><code>${esc(a.tipo_actividad)}</code></span>
          </div>
          <h2>${esc(a.titulo)}</h2>
          <div class="kv-grid">
            <div class="kv"><div class="k">Agente — crm:P14_carried_out_by</div><div class="v">${fkHtml(a.id_agente)}</div></div>
            <div class="kv"><div class="k">Rol desempeñado</div><div class="v">${esc(a.rol_desempenado || '—')}</div></div>
            <div class="kv"><div class="k">Organización asociada</div><div class="v">${a.id_organizacion ? fkHtml(a.id_organizacion) : '—'} ${a.rol_organizacion ? `<code>(${esc(a.rol_organizacion)})</code>` : ''}</div></div>
            <div class="kv"><div class="k">Institución (texto libre)</div><div class="v">${esc(a.institucion_libre || '—')}</div></div>
            <div class="kv"><div class="k">Periodo EDTF</div><div class="v">${formatEdtfRange(a.periodo_inicio, a.periodo_fin)}</div></div>
            <div class="kv"><div class="k">URL principal</div><div class="v">${a.url_principal ? `<a href="${esc(a.url_principal)}" target="_blank" rel="noopener">${esc(a.url_principal)}</a>` : '—'}</div></div>
          </div>
          ${a.descripcion ? `<p style="margin:10px 0 0; font-size:0.84rem;">${formatRichText(a.descripcion)}</p>` : ''}
        </div>

        ${extHtml}

        <div class="dash-grid">
          <div class="card">
            <h3>Agentes adicionales — <code>actividades_agentes</code> (${agentesAdic.length})</h3>
            ${miniTable(['Rol', 'Orden', 'Agente'], agentesAdic.map(r => `<tr><td><code>${esc(r.rol)}</code></td><td>#${esc(r.orden)}</td><td>${r.id_agente ? fkHtml(r.id_agente) : `<span style="color:var(--muted);font-style:italic;">${esc(r.nombre_libre)}</span>`}</td></tr>`))}
          </div>
          <div class="card">
            <h3>Lugares vinculados — <code>actividades_lugares</code> (${lugares.length})</h3>
            ${miniTable(['Rol del lugar', 'Lugar'], lugares.map(l => `<tr><td><code>${esc(l.rol_lugar)}</code></td><td>${fkHtml(l.id_lugar)}</td></tr>`))}
          </div>
        </div>

        <div class="card">
          <h3>Palabras clave — <code>actividades_palabras_clave</code> (${palabrasClave.length})</h3>
          ${Object.keys(palabrasPorCategoria).length ? Object.entries(palabrasPorCategoria).map(([cat, ps]) =>
            `<p style="margin:0 0 8px;"><b>${esc(cat)}:</b> ${ps.map(p => `<span class="badge b-info">${esc(p)}</span>`).join(' ')}</p>`
          ).join('') : '<p style="color:var(--muted); margin:0;">Sin palabras clave registradas.</p>'}
        </div>

        <div class="card">
          <h3>Geolocalización — <code>eventos_geograficos</code> (${geo.length})</h3>
          ${miniTable(['Nodo origen', 'Coord. origen', 'Nodo destino', 'Coord. destino', 'Geometría'], geo.map(g => `<tr>
            <td>${esc(g.nodo_origen || '—')}</td><td>${esc(g.coordenadas_origen || '—')}</td>
            <td>${esc(g.nodo_destino || '—')}</td><td>${esc(g.coordenadas_destino || '—')}</td>
            <td>${esc(g.tipo_geometria || '—')}</td>
          </tr>`))}
        </div>
      `;
    }
  }

  // =========================================================================
  // TAB 3: EXPLORADOR SQLITE
  // =========================================================================
  function renderSqlNav() {
    const nav = document.getElementById('tbl-nav');
    let html = '';
    for (const [grp, tbls] of Object.entries(DB.bloques)) {
      html += `<div class="tbl-group-title">${esc(grp)}</div>`;
      for (const t of tbls) {
        if (!(t in T)) continue;
        html += `<button type="button" class="tbl-btn ${t===activeSqlTable?'active':''}" data-sqlt="${esc(t)}">
          <span>${esc(t)}</span><span class="cnt">${T[t].length}</span>
        </button>`;
      }
    }
    nav.innerHTML = html;
    nav.querySelectorAll('[data-sqlt]').forEach(b => b.addEventListener('click', () => {
      activeSqlTable = b.dataset.sqlt;
      document.getElementById('sql-search').value = '';
      document.getElementById('sql-filter-verif').value = '';
      renderSqlNav();
      renderSqlTable();
    }));
  }

  ['sql-search', 'sql-filter-verif'].forEach(id => {
    document.getElementById(id).addEventListener('input', renderSqlTable);
    document.getElementById(id).addEventListener('change', renderSqlTable);
  });

  function formatCell(col, val) {
    if (val === null || val === undefined || val === '') return '<span style="color:#cbd5e1">—</span>';
    const s = String(val);
    if (col === 'estado_verificacion') return badgeVerif(s);
    if (col === 'is_core' || col === 'is_user_primary') return badgeBool(val);
    if (col.endsWith('_edtf') || col === 'periodo_inicio' || col === 'periodo_fin') return formatEdtf(s);
    if (ID_RE.test(s)) return fkHtml(s, true);
    if (s.length > 140) return `<div class="cell-trunc" title="${esc(s)}">${esc(s)}</div>`;
    return esc(s);
  }

  function wireSortableTable(tableEl) {
    const tbody = tableEl.tBodies[0];
    const sortBy = (button) => {
      const th = button.closest('th');
      const dir = th.getAttribute('aria-sort') === 'ascending' ? 'descending' : 'ascending';
      for (const h of tableEl.tHead.rows[0].cells) h.removeAttribute('aria-sort');
      th.setAttribute('aria-sort', dir);
      const idx = th.cellIndex;
      const factor = dir === 'ascending' ? 1 : -1;
      const rows = [...tbody.rows].map(row => ({
        row,
        val: row.cells[idx].dataset.value ?? row.cells[idx].textContent.trim(),
      }));
      rows.sort((a, b) => factor * collator.compare(a.val, b.val));
      const useMoveBefore = typeof tbody.moveBefore === 'function';
      for (const { row } of rows) {
        if (useMoveBefore) tbody.moveBefore(row, null);
        else tbody.appendChild(row);
      }
      liveStatus.textContent = `Ordenado por ${button.textContent.trim()}, ${dir === 'ascending' ? 'ascendente' : 'descendente'}, ${rows.length} filas`;
    };
    tableEl.tHead.querySelectorAll('button[data-sort]').forEach(btn => {
      btn.addEventListener('click', () => sortBy(btn));
    });
  }

  function renderSqlTable() {
    const box = document.getElementById('sql-table-container');
    const allRows = T[activeSqlTable] || [];
    const cols = DB.columns[activeSqlTable] || [];
    const q = document.getElementById('sql-search').value.trim().toLowerCase();
    const fVerif = document.getElementById('sql-filter-verif').value;
    const hasVerifCol = cols.includes('estado_verificacion');

    const filtered = allRows.filter(r => {
      if (fVerif && hasVerifCol && r.estado_verificacion !== fVerif) return false;
      if (q) {
        const hay = cols.map(c => r[c]).filter(Boolean).join(' ').toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    const MAX_SHOW = 300;
    const shown = filtered.slice(0, MAX_SHOW);
    const capId = 'sql-cap';
    const fks = DB.fks[activeSqlTable] || [];
    const fkSummary = fks.length ? ` · FKs: ${fks.map(f=>`${f.from}→${f.table}`).join(', ')}` : '';

    if (!cols.length) { box.innerHTML = '<div class="card empty-state">Sin columnas.</div>'; return; }
    box.innerHTML = `
      <div class="table-wrapper" tabindex="0" role="region" aria-labelledby="${capId}">
        <table class="data-table" id="active-sql-table">
          <caption id="${capId}">TABLE <code>${esc(activeSqlTable)}</code> — ${filtered.length} filas${filtered.length > MAX_SHOW ? ` (mostrando ${MAX_SHOW}; usa el buscador para acotar)` : ''}${esc(fkSummary)}</caption>
          <thead>
            <tr>${cols.map(c => `<th scope="col"><button type="button" data-sort="1" aria-description="Ordenable">${esc(c)}</button></th>`).join('')}</tr>
          </thead>
          <tbody>
            ${shown.length ? shown.map(r => `<tr>${cols.map(c => `<td data-value="${esc(r[c] ?? '')}">${formatCell(c, r[c])}</td>`).join('')}</tr>`).join('')
              : `<tr><td colspan="${cols.length}" class="empty-state">Sin filas que coincidan con el filtro.</td></tr>`}
          </tbody>
        </table>
      </div>
    `;
    const tblEl = document.getElementById('active-sql-table');
    if (tblEl && shown.length) wireSortableTable(tblEl);
  }

  // =========================================================================
  // TAB 4: CONSULTAS ANALÍTICAS RÁPIDAS
  // =========================================================================
  const QUERIES = [
    {
      id: 'autoridades_sin_verificar', label: 'Autoridades externas sin verificar',
      run: () => {
        const rows = [];
        T.personas_autoridades.filter(a=>a.estado_verificacion==='sin_verificar').forEach(a => rows.push(['personas_autoridades', a.id_agente, a.fuente_autoridad, a.identificador_externo]));
        T.organizaciones_autoridades.filter(a=>a.estado_verificacion==='sin_verificar').forEach(a => rows.push(['organizaciones_autoridades', a.id_organizacion, a.fuente_autoridad, a.identificador_externo]));
        T.lugares_autoridades.filter(a=>a.estado_verificacion==='sin_verificar').forEach(a => rows.push(['lugares_autoridades', a.id_lugar, a.fuente_autoridad, a.identificador_externo]));
        return {
          title: `Identificadores de autoridad externa aún 'sin_verificar' (${rows.length})`,
          headers: ['Tabla', 'Entidad', 'Fuente', 'Identificador'],
          rows: rows.map(r => `<tr><td><code>${esc(r[0])}</code></td><td>${fkHtml(r[1])}</td><td><code>${esc(r[2])}</code></td><td><code>${esc(r[3])}</code></td></tr>`),
        };
      }
    },
    {
      id: 'autoridades_descartadas', label: 'Autoridades descartadas (evidencia histórica)',
      run: () => {
        const rows = [];
        T.personas_autoridades.filter(a=>a.estado_verificacion==='descartado').forEach(a => rows.push(['personas_autoridades', a.id_agente, a.identificador_externo, a.observaciones]));
        T.organizaciones_autoridades.filter(a=>a.estado_verificacion==='descartado').forEach(a => rows.push(['organizaciones_autoridades', a.id_organizacion, a.identificador_externo, a.observaciones]));
        T.lugares_autoridades.filter(a=>a.estado_verificacion==='descartado').forEach(a => rows.push(['lugares_autoridades', a.id_lugar, a.identificador_externo, a.observaciones]));
        return {
          title: `QIDs/identificadores descartados tras verificación en vivo, conservados como evidencia (${rows.length})`,
          headers: ['Tabla', 'Entidad', 'Identificador', 'Motivo (observaciones)'],
          rows: rows.map(r => `<tr><td><code>${esc(r[0])}</code></td><td>${fkHtml(r[1])}</td><td><span class="badge b-err">${esc(r[2])}</span></td><td>${formatRichText(r[3] || '—')}</td></tr>`),
        };
      }
    },
    {
      id: 'actividades_sin_organizacion', label: 'Actividades sin organización asociada',
      run: () => {
        const rows = T.actividades.filter(a => !a.id_organizacion);
        return {
          title: `Actividades sin id_organizacion (${rows.length})`,
          headers: ['Actividad', 'Tipo', 'Institución libre', 'Agente'],
          rows: rows.map(a => `<tr><td>${fkHtml(a.id_actividad)}</td><td><code>${esc(a.tipo_actividad)}</code></td><td>${esc(a.institucion_libre || '—')}</td><td>${fkHtml(a.id_agente, false)}</td></tr>`),
        };
      }
    },
    {
      id: 'actividades_sin_lugar', label: 'Actividades sin lugar vinculado',
      run: () => {
        const conLugar = new Set(T.actividades_lugares.map(x => x.id_actividad));
        const rows = T.actividades.filter(a => !conLugar.has(a.id_actividad));
        return {
          title: `Actividades sin ninguna fila en actividades_lugares (${rows.length})`,
          headers: ['Actividad', 'Tipo', 'Periodo'],
          rows: rows.map(a => `<tr><td>${fkHtml(a.id_actividad)}</td><td><code>${esc(a.tipo_actividad)}</code></td><td>${formatEdtfRange(a.periodo_inicio, a.periodo_fin)}</td></tr>`),
        };
      }
    },
    {
      id: 'lugares_sin_coordenadas', label: 'Lugares sin coordenadas',
      run: () => {
        const rows = T.lugares.filter(l => l.latitud === null || l.longitud === null);
        return {
          title: `Lugares sin latitud/longitud (${rows.length})`,
          headers: ['Lugar', 'Tipo', 'Ciudad / País'],
          rows: rows.map(l => `<tr><td>${fkHtml(l.id_lugar)}</td><td>${esc(l.tipo_lugar || '—')}</td><td>${esc([l.ciudad, l.pais].filter(Boolean).join(', ') || '—')}</td></tr>`),
        };
      }
    },
    {
      id: 'organizaciones_sin_lugar_propio', label: "Organizaciones sin lugar propio en 'lugares'",
      run: () => {
        const conLugar = new Set(T.lugares.map(l => l.parent_org_id).filter(Boolean));
        const rows = T.organizaciones.filter(o => !conLugar.has(o.id_organizacion));
        return {
          title: `Organizaciones nunca referenciadas como parent_org_id de ningún lugar (${rows.length}/${T.organizaciones.length}) — MODELO_ENTIDAD_RELACION.md §5`,
          headers: ['Organización', 'Tipo', 'Ciudad / País (atributo propio)'],
          rows: rows.map(o => `<tr><td>${fkHtml(o.id_organizacion)}</td><td>${esc(o.tipo_institucion || '—')}</td><td>${esc([o.ciudad, o.pais].filter(Boolean).join(', ') || '—')}</td></tr>`),
        };
      }
    },
    {
      id: 'tesauro_sin_alt_labels', label: 'Conceptos del tesauro sin términos alternativos',
      run: () => {
        const conAlt = new Set(T.tesauro_conceptos_alt_labels.map(x => x.id_concepto));
        const rows = T.tesauro_conceptos.filter(c => !conAlt.has(c.id_concepto));
        return {
          title: `Conceptos sin ninguna fila en tesauro_conceptos_alt_labels (${rows.length})`,
          headers: ['Concepto', 'Faceta', 'Definición'],
          rows: rows.map(c => `<tr><td>${fkHtml(c.id_concepto)}</td><td>${esc(c.id_faceta || '—')}</td><td>${esc((c.definicion_alcance||'').slice(0,80) || '—')}</td></tr>`),
        };
      }
    },
    {
      id: 'relaciones_por_predicado', label: 'Relaciones LOD por predicado CIDOC',
      run: () => {
        const cnt = {};
        T.relaciones_grafo_lod.forEach(r => { cnt[r.predicado_cidoc] = (cnt[r.predicado_cidoc] || 0) + 1; });
        const sorted = Object.entries(cnt).sort((a,b) => b[1] - a[1]);
        return {
          title: `Relaciones LOD no-derivables agrupadas por predicado (${T.relaciones_grafo_lod.length} filas, ${sorted.length} predicados)`,
          headers: ['Predicado', 'N.º de relaciones'],
          rows: sorted.map(([pred, n]) => `<tr><td><code>${esc(pred)}</code></td><td><b>${n}</b></td></tr>`),
        };
      }
    },
  ];

  function renderQueries(selectedId = QUERIES[0].id) {
    const pills = document.getElementById('query-pills');
    pills.innerHTML = QUERIES.map(q => `<button type="button" class="q-btn ${q.id===selectedId?'active':''}" data-qid="${q.id}">${esc(q.label)}</button>`).join('');
    pills.querySelectorAll('button').forEach(b => b.addEventListener('click', () => renderQueries(b.dataset.qid)));
    const q = QUERIES.find(x => x.id === selectedId);
    const res = q.run();
    document.getElementById('query-output').innerHTML = `
      <h3 style="margin:6px 0 10px; color:var(--navy);">${esc(res.title)}</h3>
      ${miniTable(res.headers, res.rows)}
    `;
  }

  // Init
  renderDashboard();
  renderEntitySwitch();
  renderFichaFilters();
  renderFichaList();
  renderFichaDetail();
  renderSqlNav();
  renderSqlTable();
  renderQueries();
})();
</script>
</body>
</html>
"""


def main() -> int:
    data = cargar_db(DB_PATH)
    # Safe JSON embedding inside <script type="application/json"> (escape </ to prevent script breakout)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = HTML_TEMPLATE.replace("__JSON_PAYLOAD__", payload)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(html, encoding="utf-8")
    print(f"OK: Visor HTML generado en {OUT_PATH} ({OUT_PATH.stat().st_size:,} B) | {data['n_tables']} tablas, {sum(len(v) for v in data['tables'].values())} filas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
