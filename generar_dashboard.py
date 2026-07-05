"""Genera un dashboard HTML interactivo a partir de catalogo.db.

Uso:
    python generar_dashboard.py

Requisitos:
    Solo usa la biblioteca estándar de Python (sqlite3, pathlib, json, textwrap).
    No requiere instalar paquetes adicionales.

Salida:
    dashboard.html — archivo HTML autocontenido con gráficos Chart.js (cargado
    desde CDN) y diseño glassmorphism oscuro. Se abre directamente en cualquier
    navegador.
"""

from __future__ import annotations

import json
import sqlite3
import pathlib
import textwrap
from datetime import datetime

# ── Configuración ────────────────────────────────────────────────────
DB_PATH = pathlib.Path("catalogo.db")
OUTPUT  = pathlib.Path("dashboard.html")
UMBRAL_BAJO_STOCK = 6  # coherente con el cuaderno

if not DB_PATH.exists():
    raise FileNotFoundError(
        f"Base de datos no encontrada: {DB_PATH}\n"
        "Ejecute primero el cuaderno Silvestre_Criz_U3.ipynb completo."
    )


# ── Consultas ────────────────────────────────────────────────────────
conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

# 1. KPIs globales
total_productos  = conn.execute("SELECT COUNT(*) FROM productos").fetchone()[0]
total_categorias = conn.execute("SELECT COUNT(*) FROM categorias").fetchone()[0]
valor_total      = conn.execute(
    "SELECT SUM(precio * stock) FROM productos"
).fetchone()[0] or 0
bajo_stock_count = conn.execute(
    "SELECT COUNT(*) FROM productos WHERE stock < ?", (UMBRAL_BAJO_STOCK,)
).fetchone()[0]
total_movimientos = conn.execute(
    "SELECT COUNT(*) FROM movimientos_inventario"
).fetchone()[0]

# 2. Productos por categoría
cat_rows = conn.execute("""
    SELECT c.nombre, COUNT(p.id), ROUND(AVG(p.precio), 2)
    FROM categorias c
    JOIN productos p ON p.categoria_id = c.id
    GROUP BY c.nombre
    ORDER BY c.nombre
""").fetchall()

cat_nombres  = [r[0] for r in cat_rows]
cat_conteos  = [r[1] for r in cat_rows]
cat_promedios = [float(r[2]) for r in cat_rows]

# 3. Valor del inventario por categoría
val_rows = conn.execute("""
    SELECT c.nombre, SUM(p.precio * p.stock) AS valor
    FROM categorias c
    JOIN productos p ON p.categoria_id = c.id
    GROUP BY c.nombre
    ORDER BY valor DESC
""").fetchall()

val_nombres = [r[0] for r in val_rows]
val_valores = [float(r[1]) for r in val_rows]

# 4. Productos con bajo stock
bajo_rows = conn.execute("""
    SELECT p.nombre, c.nombre, p.stock
    FROM productos p
    JOIN categorias c ON c.id = p.categoria_id
    WHERE p.stock < ?
    ORDER BY p.stock
""", (UMBRAL_BAJO_STOCK,)).fetchall()

bajo_productos = [r[0] for r in bajo_rows]
bajo_cats      = [r[1] for r in bajo_rows]
bajo_stocks    = [r[2] for r in bajo_rows]

# 5. Movimientos agrupados
mov_rows = conn.execute("""
    SELECT p.nombre, m.tipo, SUM(m.cantidad)
    FROM movimientos_inventario m
    JOIN productos p ON p.id = m.producto_id
    GROUP BY p.nombre, m.tipo
    ORDER BY p.nombre
""").fetchall()

# Agrupar movimientos para gráfico
mov_productos_set: list[str] = []
mov_entradas: list[int] = []
mov_salidas: list[int] = []

productos_mov: dict[str, dict[str, int]] = {}
for nombre, tipo, cantidad in mov_rows:
    if nombre not in productos_mov:
        productos_mov[nombre] = {"ENTRADA": 0, "SALIDA": 0}
    productos_mov[nombre][tipo] = int(cantidad)

for nombre in sorted(productos_mov):
    mov_productos_set.append(nombre)
    mov_entradas.append(productos_mov[nombre]["ENTRADA"])
    mov_salidas.append(productos_mov[nombre]["SALIDA"])

# 6. Top 5 productos por valor (precio × stock)
top_rows = conn.execute("""
    SELECT p.nombre, p.precio * p.stock AS valor, c.nombre
    FROM productos p
    JOIN categorias c ON c.id = p.categoria_id
    ORDER BY valor DESC
    LIMIT 5
""").fetchall()

top_nombres = [r[0] for r in top_rows]
top_valores = [float(r[1]) for r in top_rows]
top_cats    = [r[2] for r in top_rows]

# 7. Todos los productos (tabla)
all_rows = conn.execute("""
    SELECT p.nombre, c.nombre, p.precio, p.stock, p.activo,
           COALESCE(p.descripcion, '')
    FROM productos p
    JOIN categorias c ON c.id = p.categoria_id
    ORDER BY c.nombre, p.nombre
""").fetchall()

conn.close()

# ── Generar HTML ─────────────────────────────────────────────────────
fecha = datetime.now().strftime("%d/%m/%Y %H:%M")

html = textwrap.dedent(f"""\
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Dashboard — SkyParts RD · Inventario</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js"></script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
/* ── Reset & Vars ──────────────────────────────────────────────── */
*, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

:root {{
  --bg-primary:   #0a0e1a;
  --bg-card:      rgba(255,255,255,0.04);
  --bg-card-hover:rgba(255,255,255,0.07);
  --border-card:  rgba(255,255,255,0.08);
  --text-primary: #e8eaf0;
  --text-secondary:#8b8fa4;
  --accent-blue:  #3b82f6;
  --accent-purple:#8b5cf6;
  --accent-cyan:  #06b6d4;
  --accent-emerald:#10b981;
  --accent-amber: #f59e0b;
  --accent-rose:  #f43f5e;
  --accent-pink:  #ec4899;
  --radius:       16px;
  --radius-sm:    10px;
  --shadow-glow:  0 0 40px rgba(59,130,246,0.08);
  --font:         'Inter', -apple-system, sans-serif;
}}

body {{
  font-family: var(--font);
  background: var(--bg-primary);
  color: var(--text-primary);
  min-height: 100vh;
  overflow-x: hidden;
}}

/* ── Background blobs ──────────────────────────────────────────── */
body::before, body::after {{
  content: '';
  position: fixed;
  border-radius: 50%;
  filter: blur(120px);
  opacity: .25;
  z-index: -1;
  pointer-events: none;
}}
body::before {{
  width: 600px; height: 600px;
  background: var(--accent-purple);
  top: -200px; left: -100px;
}}
body::after {{
  width: 500px; height: 500px;
  background: var(--accent-cyan);
  bottom: -150px; right: -100px;
}}

/* ── Layout ────────────────────────────────────────────────────── */
.wrapper {{
  max-width: 1320px;
  margin: 0 auto;
  padding: 32px 24px 64px;
}}

header {{
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 36px;
  padding-bottom: 24px;
  border-bottom: 1px solid var(--border-card);
}}
header h1 {{
  font-size: 1.85rem;
  font-weight: 800;
  letter-spacing: -0.03em;
  background: linear-gradient(135deg, var(--accent-blue), var(--accent-purple));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}}
header .sub {{
  color: var(--text-secondary);
  font-size: .82rem;
}}
header .badge {{
  background: rgba(59,130,246,0.12);
  color: var(--accent-blue);
  padding: 6px 14px;
  border-radius: 999px;
  font-size: .75rem;
  font-weight: 600;
  border: 1px solid rgba(59,130,246,0.2);
}}

/* ── KPI Cards ─────────────────────────────────────────────────── */
.kpis {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
  margin-bottom: 32px;
}}
.kpi {{
  background: var(--bg-card);
  border: 1px solid var(--border-card);
  border-radius: var(--radius);
  padding: 24px;
  backdrop-filter: blur(12px);
  transition: transform .2s, background .2s;
  position: relative;
  overflow: hidden;
}}
.kpi:hover {{
  transform: translateY(-3px);
  background: var(--bg-card-hover);
}}
.kpi .icon {{
  width: 44px; height: 44px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.3rem;
  margin-bottom: 14px;
}}
.kpi .label {{
  color: var(--text-secondary);
  font-size: .78rem;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: .06em;
  margin-bottom: 6px;
}}
.kpi .value {{
  font-size: 1.7rem;
  font-weight: 700;
  letter-spacing: -0.02em;
}}
.kpi::after {{
  content: '';
  position: absolute;
  top: 0; left: 0;
  width: 100%; height: 3px;
}}
.kpi:nth-child(1) .icon {{ background: rgba(59,130,246,.12); }}
.kpi:nth-child(1)::after {{ background: linear-gradient(90deg, var(--accent-blue), transparent); }}
.kpi:nth-child(2) .icon {{ background: rgba(139,92,246,.12); }}
.kpi:nth-child(2)::after {{ background: linear-gradient(90deg, var(--accent-purple), transparent); }}
.kpi:nth-child(3) .icon {{ background: rgba(16,185,129,.12); }}
.kpi:nth-child(3)::after {{ background: linear-gradient(90deg, var(--accent-emerald), transparent); }}
.kpi:nth-child(4) .icon {{ background: rgba(244,63,94,.12); }}
.kpi:nth-child(4)::after {{ background: linear-gradient(90deg, var(--accent-rose), transparent); }}
.kpi:nth-child(5) .icon {{ background: rgba(245,158,11,.12); }}
.kpi:nth-child(5)::after {{ background: linear-gradient(90deg, var(--accent-amber), transparent); }}

/* ── Chart Cards ───────────────────────────────────────────────── */
.charts {{
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
  margin-bottom: 32px;
}}
.chart-card {{
  background: var(--bg-card);
  border: 1px solid var(--border-card);
  border-radius: var(--radius);
  padding: 28px;
  backdrop-filter: blur(12px);
  box-shadow: var(--shadow-glow);
}}
.chart-card h3 {{
  font-size: .95rem;
  font-weight: 600;
  margin-bottom: 20px;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  gap: 8px;
}}
.chart-card h3 span {{
  font-size: 1.1rem;
}}
.chart-card.full {{
  grid-column: 1 / -1;
}}

/* ── Table ─────────────────────────────────────────────────────── */
.table-card {{
  background: var(--bg-card);
  border: 1px solid var(--border-card);
  border-radius: var(--radius);
  padding: 28px;
  backdrop-filter: blur(12px);
  overflow-x: auto;
}}
.table-card h3 {{
  font-size: .95rem;
  font-weight: 600;
  margin-bottom: 20px;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  gap: 8px;
}}
table {{
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  font-size: .85rem;
}}
thead th {{
  text-align: left;
  padding: 12px 16px;
  color: var(--text-secondary);
  font-weight: 600;
  font-size: .75rem;
  text-transform: uppercase;
  letter-spacing: .05em;
  border-bottom: 1px solid var(--border-card);
}}
tbody td {{
  padding: 12px 16px;
  border-bottom: 1px solid rgba(255,255,255,0.03);
  vertical-align: middle;
}}
tbody tr {{
  transition: background .15s;
}}
tbody tr:hover {{
  background: rgba(255,255,255,0.03);
}}
.stock-badge {{
  padding: 3px 10px;
  border-radius: 999px;
  font-size: .75rem;
  font-weight: 600;
}}
.stock-ok {{
  background: rgba(16,185,129,.12);
  color: var(--accent-emerald);
}}
.stock-low {{
  background: rgba(244,63,94,.12);
  color: var(--accent-rose);
  animation: pulse-glow 2s infinite;
}}
@keyframes pulse-glow {{
  0%, 100% {{ opacity: 1; }}
  50% {{ opacity: .6; }}
}}
.cat-badge {{
  padding: 3px 10px;
  border-radius: 999px;
  font-size: .75rem;
  font-weight: 500;
  background: rgba(139,92,246,.1);
  color: var(--accent-purple);
  border: 1px solid rgba(139,92,246,.15);
}}
.precio {{
  font-variant-numeric: tabular-nums;
  font-weight: 500;
}}

/* ── Footer ────────────────────────────────────────────────────── */
footer {{
  text-align: center;
  color: var(--text-secondary);
  font-size: .75rem;
  padding: 32px 0 0;
  border-top: 1px solid var(--border-card);
  margin-top: 16px;
}}

/* ── Responsive ────────────────────────────────────────────────── */
@media (max-width: 900px) {{
  .charts {{ grid-template-columns: 1fr; }}
  header h1 {{ font-size: 1.4rem; }}
}}
@media (max-width: 600px) {{
  .kpis {{ grid-template-columns: repeat(2, 1fr); }}
  .wrapper {{ padding: 20px 12px 40px; }}
}}
</style>
</head>
<body>
<div class="wrapper">

<!-- ── Header ────────────────────────────────────────────────── -->
<header>
  <div>
    <h1>✈ SkyParts RD — Dashboard de Inventario</h1>
    <p class="sub">Sistema de Gestión de Inventario Comercial · Distribuidora de Tecnología Aeronáutica</p>
  </div>
  <span class="badge">📊 Generado: {fecha}</span>
</header>

<!-- ── KPIs ──────────────────────────────────────────────────── -->
<div class="kpis">
  <div class="kpi">
    <div class="icon">📦</div>
    <div class="label">Productos</div>
    <div class="value">{total_productos}</div>
  </div>
  <div class="kpi">
    <div class="icon">🏷️</div>
    <div class="label">Categorías</div>
    <div class="value">{total_categorias}</div>
  </div>
  <div class="kpi">
    <div class="icon">💰</div>
    <div class="label">Valor Total Inventario</div>
    <div class="value">RD${valor_total:,.0f}</div>
  </div>
  <div class="kpi">
    <div class="icon">⚠️</div>
    <div class="label">Stock Bajo (&lt;{UMBRAL_BAJO_STOCK})</div>
    <div class="value" style="color:var(--accent-rose)">{bajo_stock_count}</div>
  </div>
  <div class="kpi">
    <div class="icon">🔄</div>
    <div class="label">Movimientos</div>
    <div class="value">{total_movimientos}</div>
  </div>
</div>

<!-- ── Charts ────────────────────────────────────────────────── -->
<div class="charts">

  <!-- Valor del inventario por categoría -->
  <div class="chart-card">
    <h3><span>💎</span> Valor del Inventario por Categoría</h3>
    <canvas id="chartValor"></canvas>
  </div>

  <!-- Distribución de productos -->
  <div class="chart-card">
    <h3><span>🧩</span> Distribución de Productos</h3>
    <canvas id="chartDistribucion"></canvas>
  </div>

  <!-- Top 5 productos por valor -->
  <div class="chart-card">
    <h3><span>🏆</span> Top 5 Productos por Valor</h3>
    <canvas id="chartTop"></canvas>
  </div>

  <!-- Bajo stock -->
  <div class="chart-card">
    <h3><span>🚨</span> Alerta de Stock Bajo (&lt;{UMBRAL_BAJO_STOCK} unidades)</h3>
    <canvas id="chartBajo"></canvas>
  </div>

  <!-- Movimientos -->
  <div class="chart-card full">
    <h3><span>📈</span> Movimientos de Inventario por Producto</h3>
    <canvas id="chartMov" height="90"></canvas>
  </div>

</div>

<!-- ── Tabla de productos ────────────────────────────────────── -->
<div class="table-card">
  <h3><span>📋</span> Catálogo Completo de Productos</h3>
  <table>
    <thead>
      <tr>
        <th>Producto</th>
        <th>Categoría</th>
        <th style="text-align:right">Precio (RD$)</th>
        <th style="text-align:center">Stock</th>
        <th style="text-align:right">Valor</th>
        <th>Estado</th>
      </tr>
    </thead>
    <tbody>
""")

# Generar filas de tabla
for nombre, cat, precio, stock, activo, desc in all_rows:
    valor_prod = float(precio) * stock
    badge_class = "stock-ok" if stock >= UMBRAL_BAJO_STOCK else "stock-low"
    badge_text  = f"{stock}" if stock >= UMBRAL_BAJO_STOCK else f"⚠ {stock}"
    html += f"""      <tr>
        <td><strong>{nombre}</strong></td>
        <td><span class="cat-badge">{cat}</span></td>
        <td class="precio" style="text-align:right">RD${float(precio):,.2f}</td>
        <td style="text-align:center"><span class="stock-badge {badge_class}">{badge_text}</span></td>
        <td class="precio" style="text-align:right">RD${valor_prod:,.2f}</td>
        <td>{'✅ Activo' if activo else '❌ Inactivo'}</td>
      </tr>
"""

html += textwrap.dedent(f"""\
    </tbody>
  </table>
</div>

<footer>
  SkyParts RD · Programación en Python (MBD-107-S02) · Unidad 3 · Cris Silvestre · Matrícula 100098661
</footer>

</div>

<!-- ── Charts JS ─────────────────────────────────────────────── -->
<script>
Chart.defaults.color = '#8b8fa4';
Chart.defaults.borderColor = 'rgba(255,255,255,0.06)';
Chart.defaults.font.family = "'Inter', sans-serif";

const palette = ['#3b82f6','#8b5cf6','#06b6d4','#10b981','#f59e0b','#f43f5e','#ec4899'];
const paletteBg = palette.map(c => c + '18');

// 1. Valor del inventario por categoría (barras horizontales)
new Chart(document.getElementById('chartValor'), {{
  type: 'bar',
  data: {{
    labels: {json.dumps(val_nombres)},
    datasets: [{{
      label: 'Valor (RD$)',
      data: {json.dumps(val_valores)},
      backgroundColor: palette.slice(0, {len(val_valores)}),
      borderRadius: 8,
      borderSkipped: false,
      barThickness: 32,
    }}]
  }},
  options: {{
    indexAxis: 'y',
    responsive: true,
    plugins: {{
      legend: {{ display: false }},
      tooltip: {{
        callbacks: {{
          label: ctx => 'RD$' + ctx.parsed.x.toLocaleString('es-DO', {{minimumFractionDigits:2}})
        }}
      }}
    }},
    scales: {{
      x: {{
        ticks: {{
          callback: v => 'RD$' + (v/1000).toFixed(0) + 'K',
          maxTicksLimit: 5
        }},
        grid: {{ color: 'rgba(255,255,255,0.03)' }}
      }},
      y: {{ grid: {{ display: false }} }}
    }}
  }}
}});

// 2. Distribución de productos (donut)
new Chart(document.getElementById('chartDistribucion'), {{
  type: 'doughnut',
  data: {{
    labels: {json.dumps(cat_nombres)},
    datasets: [{{
      data: {json.dumps(cat_conteos)},
      backgroundColor: palette.slice(0, {len(cat_conteos)}),
      borderWidth: 0,
      hoverOffset: 8,
    }}]
  }},
  options: {{
    responsive: true,
    cutout: '65%',
    plugins: {{
      legend: {{
        position: 'bottom',
        labels: {{ padding: 16, usePointStyle: true, pointStyle: 'circle' }}
      }}
    }}
  }}
}});

// 3. Top 5 productos por valor
new Chart(document.getElementById('chartTop'), {{
  type: 'bar',
  data: {{
    labels: {json.dumps([n[:25] + '…' if len(n) > 25 else n for n in top_nombres])},
    datasets: [{{
      label: 'Valor (RD$)',
      data: {json.dumps(top_valores)},
      backgroundColor: palette.slice(0, {len(top_valores)}),
      borderRadius: 8,
      borderSkipped: false,
      barThickness: 28,
    }}]
  }},
  options: {{
    indexAxis: 'y',
    responsive: true,
    plugins: {{
      legend: {{ display: false }},
      tooltip: {{
        callbacks: {{
          label: ctx => 'RD$' + ctx.parsed.x.toLocaleString('es-DO', {{minimumFractionDigits:2}})
        }}
      }}
    }},
    scales: {{
      x: {{
        ticks: {{
          callback: v => 'RD$' + (v/1000).toFixed(0) + 'K',
          maxTicksLimit: 5
        }},
        grid: {{ color: 'rgba(255,255,255,0.03)' }}
      }},
      y: {{ grid: {{ display: false }} }}
    }}
  }}
}});

// 4. Bajo stock
new Chart(document.getElementById('chartBajo'), {{
  type: 'bar',
  data: {{
    labels: {json.dumps(bajo_productos)},
    datasets: [{{
      label: 'Stock actual',
      data: {json.dumps(bajo_stocks)},
      backgroundColor: '#f43f5e22',
      borderColor: '#f43f5e',
      borderWidth: 2,
      borderRadius: 8,
      borderSkipped: false,
    }},
    {{
      label: 'Umbral ({UMBRAL_BAJO_STOCK})',
      data: {json.dumps([UMBRAL_BAJO_STOCK] * len(bajo_stocks))},
      type: 'line',
      borderColor: '#f59e0b',
      borderDash: [6, 4],
      borderWidth: 2,
      pointRadius: 0,
      fill: false,
    }}]
  }},
  options: {{
    responsive: true,
    plugins: {{
      legend: {{
        labels: {{ usePointStyle: true, pointStyle: 'circle', padding: 12 }}
      }}
    }},
    scales: {{
      y: {{
        beginAtZero: true,
        grid: {{ color: 'rgba(255,255,255,0.03)' }}
      }},
      x: {{ grid: {{ display: false }} }}
    }}
  }}
}});

// 5. Movimientos por producto
new Chart(document.getElementById('chartMov'), {{
  type: 'bar',
  data: {{
    labels: {json.dumps(mov_productos_set)},
    datasets: [
      {{
        label: 'Entradas',
        data: {json.dumps(mov_entradas)},
        backgroundColor: '#10b981',
        borderRadius: 6,
        borderSkipped: false,
      }},
      {{
        label: 'Salidas',
        data: {json.dumps(mov_salidas)},
        backgroundColor: '#f43f5e',
        borderRadius: 6,
        borderSkipped: false,
      }}
    ]
  }},
  options: {{
    responsive: true,
    plugins: {{
      legend: {{
        labels: {{ usePointStyle: true, pointStyle: 'circle', padding: 16 }}
      }}
    }},
    scales: {{
      y: {{
        beginAtZero: true,
        ticks: {{ stepSize: 1 }},
        grid: {{ color: 'rgba(255,255,255,0.03)' }}
      }},
      x: {{ grid: {{ display: false }} }}
    }}
  }}
}});
</script>
</body>
</html>
""")

OUTPUT.write_text(html, encoding="utf-8")
print(f"✅ Dashboard generado: {OUTPUT}  ({OUTPUT.stat().st_size:,} bytes)")
print(f"   Ábralo en su navegador para verlo.")
