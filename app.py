"""Servidor Flask para el Dashboard Interactivo de SkyParts RD.

Uso:
    pip install flask
    python app.py

Abre http://localhost:5000 en el navegador.
"""
from __future__ import annotations

import sqlite3
from decimal import Decimal, InvalidOperation
from pathlib import Path

from flask import Flask, jsonify, request, send_file

app = Flask(__name__)
DB = Path("catalogo.db")
UMBRAL_BAJO_STOCK = 6


# ── Helpers ──────────────────────────────────────────────────────────
def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def row_to_dict(row: sqlite3.Row) -> dict:
    return dict(row)


# ── Página principal ─────────────────────────────────────────────────
@app.route("/")
def index():
    return send_file("dashboard_crud.html")


# ── API: datos completos del dashboard ───────────────────────────────
@app.route("/api/dashboard")
def api_dashboard():
    conn = get_conn()
    try:
        # KPIs
        total_prod = conn.execute("SELECT COUNT(*) FROM productos").fetchone()[0]
        total_cat = conn.execute("SELECT COUNT(*) FROM categorias").fetchone()[0]
        valor_total = conn.execute(
            "SELECT COALESCE(SUM(precio * stock), 0) FROM productos"
        ).fetchone()[0]
        bajo_stock = conn.execute(
            "SELECT COUNT(*) FROM productos WHERE stock < ?", (UMBRAL_BAJO_STOCK,)
        ).fetchone()[0]
        total_mov = conn.execute(
            "SELECT COUNT(*) FROM movimientos_inventario"
        ).fetchone()[0]

        # Categorías
        cats = [
            row_to_dict(r)
            for r in conn.execute(
                "SELECT * FROM categorias ORDER BY nombre"
            ).fetchall()
        ]

        # Productos con categoría
        prods = [
            row_to_dict(r)
            for r in conn.execute(
                """SELECT p.id, p.nombre, p.precio, p.stock, p.activo,
                          p.descripcion, p.categoria_id,
                          c.nombre AS categoria
                   FROM productos p
                   JOIN categorias c ON c.id = p.categoria_id
                   ORDER BY c.nombre, p.nombre"""
            ).fetchall()
        ]

        # Movimientos
        movs = [
            row_to_dict(r)
            for r in conn.execute(
                """SELECT m.id, m.tipo, m.cantidad, m.descripcion,
                          m.producto_id, p.nombre AS producto
                   FROM movimientos_inventario m
                   JOIN productos p ON p.id = m.producto_id
                   ORDER BY m.id DESC"""
            ).fetchall()
        ]

        # Consultas agregadas
        valor_por_cat = [
            row_to_dict(r)
            for r in conn.execute(
                """SELECT c.nombre AS categoria,
                          SUM(p.precio * p.stock) AS valor
                   FROM categorias c
                   JOIN productos p ON p.categoria_id = c.id
                   GROUP BY c.nombre
                   ORDER BY valor DESC"""
            ).fetchall()
        ]

        prod_por_cat = [
            row_to_dict(r)
            for r in conn.execute(
                """SELECT c.nombre AS categoria,
                          COUNT(p.id) AS n,
                          ROUND(AVG(p.precio), 2) AS promedio
                   FROM categorias c
                   JOIN productos p ON p.categoria_id = c.id
                   GROUP BY c.nombre
                   ORDER BY c.nombre"""
            ).fetchall()
        ]

        mov_por_prod = [
            row_to_dict(r)
            for r in conn.execute(
                """SELECT p.nombre AS producto, m.tipo,
                          SUM(m.cantidad) AS total
                   FROM movimientos_inventario m
                   JOIN productos p ON p.id = m.producto_id
                   GROUP BY p.nombre, m.tipo
                   ORDER BY p.nombre"""
            ).fetchall()
        ]

        return jsonify(
            {
                "stats": {
                    "total_productos": total_prod,
                    "total_categorias": total_cat,
                    "valor_total": float(valor_total),
                    "bajo_stock": bajo_stock,
                    "total_movimientos": total_mov,
                    "umbral": UMBRAL_BAJO_STOCK,
                },
                "categorias": cats,
                "productos": prods,
                "movimientos": movs,
                "valor_por_categoria": valor_por_cat,
                "productos_por_categoria": prod_por_cat,
                "movimientos_por_producto": mov_por_prod,
            }
        )
    finally:
        conn.close()


# ── API: CRUD de productos ───────────────────────────────────────────
@app.route("/api/productos", methods=["POST"])
def crear_producto():
    data = request.json or {}
    nombre = (data.get("nombre") or "").strip()
    precio_raw = data.get("precio", "")
    stock_raw = data.get("stock", 0)
    categoria_id = data.get("categoria_id")
    descripcion = (data.get("descripcion") or "").strip()

    # Validaciones
    if len(nombre) < 3:
        return jsonify({"error": "El nombre debe tener al menos 3 caracteres"}), 400
    try:
        precio = Decimal(str(precio_raw)).quantize(Decimal("0.01"))
        if precio <= 0:
            raise ValueError
    except (InvalidOperation, ValueError):
        return jsonify({"error": "El precio debe ser un número mayor que cero"}), 400
    try:
        stock = int(stock_raw)
        if stock < 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "El stock debe ser un entero no negativo"}), 400
    if not categoria_id:
        return jsonify({"error": "Debe seleccionar una categoría"}), 400

    conn = get_conn()
    try:
        conn.execute(
            """INSERT INTO productos (nombre, precio, stock, categoria_id,
                                       descripcion, activo)
               VALUES (?, ?, ?, ?, ?, 1)""",
            (nombre, str(precio), stock, categoria_id, descripcion),
        )
        conn.commit()
        return jsonify({"ok": True, "msg": f"Producto '{nombre}' creado"})
    except sqlite3.IntegrityError as e:
        conn.rollback()
        return jsonify({"error": f"Error de integridad: {e}"}), 409
    finally:
        conn.close()


@app.route("/api/productos/<int:pid>", methods=["PUT"])
def actualizar_producto(pid: int):
    data = request.json or {}
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM productos WHERE id = ?", (pid,)).fetchone()
        if not row:
            return jsonify({"error": "Producto no encontrado"}), 404

        nombre = (data.get("nombre") or row["nombre"]).strip()
        precio_raw = data.get("precio", row["precio"])
        stock_raw = data.get("stock", row["stock"])
        categoria_id = data.get("categoria_id", row["categoria_id"])
        descripcion = (data.get("descripcion", row["descripcion"]) or "").strip()
        activo = data.get("activo", row["activo"])

        if len(nombre) < 3:
            return (
                jsonify({"error": "El nombre debe tener al menos 3 caracteres"}),
                400,
            )
        try:
            precio = Decimal(str(precio_raw)).quantize(Decimal("0.01"))
            if precio <= 0:
                raise ValueError
        except (InvalidOperation, ValueError):
            return (
                jsonify({"error": "El precio debe ser un número mayor que cero"}),
                400,
            )
        try:
            stock = int(stock_raw)
            if stock < 0:
                raise ValueError
        except (ValueError, TypeError):
            return (
                jsonify({"error": "El stock debe ser un entero no negativo"}),
                400,
            )

        conn.execute(
            """UPDATE productos
               SET nombre=?, precio=?, stock=?, categoria_id=?,
                   descripcion=?, activo=?
               WHERE id=?""",
            (nombre, str(precio), stock, categoria_id, descripcion, activo, pid),
        )
        conn.commit()
        return jsonify({"ok": True, "msg": f"Producto '{nombre}' actualizado"})
    except sqlite3.IntegrityError as e:
        conn.rollback()
        return jsonify({"error": f"Error de integridad: {e}"}), 409
    finally:
        conn.close()


@app.route("/api/productos/<int:pid>", methods=["DELETE"])
def eliminar_producto(pid: int):
    conn = get_conn()
    try:
        row = conn.execute("SELECT nombre FROM productos WHERE id = ?", (pid,)).fetchone()
        if not row:
            return jsonify({"error": "Producto no encontrado"}), 404
        nombre = row["nombre"]
        conn.execute("DELETE FROM movimientos_inventario WHERE producto_id = ?", (pid,))
        conn.execute("DELETE FROM productos WHERE id = ?", (pid,))
        conn.commit()
        return jsonify({"ok": True, "msg": f"Producto '{nombre}' eliminado"})
    except sqlite3.IntegrityError as e:
        conn.rollback()
        return jsonify({"error": f"Error de integridad: {e}"}), 409
    finally:
        conn.close()


# ── API: Movimientos ─────────────────────────────────────────────────
@app.route("/api/movimientos", methods=["POST"])
def crear_movimiento():
    data = request.json or {}
    producto_id = data.get("producto_id")
    tipo = (data.get("tipo") or "").upper()
    cantidad_raw = data.get("cantidad", 0)
    descripcion = (data.get("descripcion") or "").strip()

    if tipo not in ("ENTRADA", "SALIDA"):
        return jsonify({"error": "El tipo debe ser ENTRADA o SALIDA"}), 400
    try:
        cantidad = int(cantidad_raw)
        if cantidad <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "La cantidad debe ser un entero positivo"}), 400
    if not producto_id:
        return jsonify({"error": "Debe seleccionar un producto"}), 400

    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT nombre, stock FROM productos WHERE id = ?", (producto_id,)
        ).fetchone()
        if not row:
            return jsonify({"error": "Producto no encontrado"}), 404

        stock_actual = row["stock"]
        if tipo == "SALIDA" and cantidad > stock_actual:
            return (
                jsonify(
                    {
                        "error": f"Stock insuficiente: hay {stock_actual}, "
                        f"se solicitan {cantidad}"
                    }
                ),
                400,
            )

        nuevo_stock = stock_actual + cantidad if tipo == "ENTRADA" else stock_actual - cantidad

        conn.execute(
            """INSERT INTO movimientos_inventario (tipo, cantidad, producto_id,
                                                    descripcion)
               VALUES (?, ?, ?, ?)""",
            (tipo, cantidad, producto_id, descripcion),
        )
        conn.execute(
            "UPDATE productos SET stock = ? WHERE id = ?", (nuevo_stock, producto_id)
        )
        conn.commit()
        return jsonify(
            {
                "ok": True,
                "msg": f"{tipo} de {cantidad} unidades registrada para '{row['nombre']}'. "
                f"Stock: {stock_actual} → {nuevo_stock}",
            }
        )
    except sqlite3.IntegrityError as e:
        conn.rollback()
        return jsonify({"error": f"Error de integridad: {e}"}), 409
    finally:
        conn.close()


# ── API: Categorías ──────────────────────────────────────────────────
@app.route("/api/categorias", methods=["POST"])
def crear_categoria():
    data = request.json or {}
    nombre = (data.get("nombre") or "").strip().title()
    if len(nombre) < 2:
        return jsonify({"error": "El nombre de categoría es demasiado corto"}), 400

    conn = get_conn()
    try:
        conn.execute("INSERT INTO categorias (nombre) VALUES (?)", (nombre,))
        conn.commit()
        return jsonify({"ok": True, "msg": f"Categoría '{nombre}' creada"})
    except sqlite3.IntegrityError:
        conn.rollback()
        return jsonify({"error": f"La categoría '{nombre}' ya existe"}), 409
    finally:
        conn.close()


# ── Main ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if not DB.exists():
        print(
            "ERROR: No se encuentra catalogo.db.\n"
            "Ejecute primero el cuaderno Silvestre_Criz_U3.ipynb completo."
        )
        raise SystemExit(1)
    print("✈  SkyParts RD — Dashboard Interactivo")
    print("   http://localhost:5000")
    print("   Ctrl+C para detener\n")
    app.run(debug=True, port=5000)
