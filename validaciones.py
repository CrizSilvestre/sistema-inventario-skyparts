"""Módulo de validación y utilidades para el sistema de inventario.

Contiene las funciones de validación y normalización usadas por el
sistema de gestión de inventario de SkyParts RD (distribución de
tecnología aeronáutica: aviónica, equipo de piloto, drones y
comunicación).
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Sequence


def validar_nombre(nombre: str, min_largo: int = 3) -> str:
    """
    Valida y normaliza el nombre de un producto.

    Elimina espacios al inicio y al final.
    Lanza ValueError si el nombre es demasiado corto.

    Args:
        nombre: Nombre crudo del producto, tal como viene del CSV.
        min_largo: Longitud mínima aceptada tras eliminar espacios.

    Returns:
        El nombre normalizado (sin espacios sobrantes).

    Raises:
        ValueError: Si el nombre queda vacío o por debajo de min_largo
            caracteres después de normalizar.
    """
    nombre_limpio = nombre.strip()
    if len(nombre_limpio) < min_largo:
        raise ValueError(
            f"Nombre de producto inválido: '{nombre}' tiene menos de "
            f"{min_largo} caracteres útiles"
        )
    return nombre_limpio


def validar_precio(precio_raw: str | float | Decimal) -> Decimal:
    """
    Convierte precio_raw a Decimal con dos decimales.

    Lanza ValueError si no es numérico o si es <= 0.

    Args:
        precio_raw: Valor crudo del precio (texto, float o Decimal).

    Returns:
        El precio como Decimal, redondeado a dos decimales.

    Raises:
        ValueError: Si el valor no puede convertirse a Decimal o si el
            resultado es menor o igual a cero.
    """
    try:
        precio = Decimal(str(precio_raw)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(
            f"Precio inválido: '{precio_raw}' no es un valor numérico"
        ) from exc

    if precio <= 0:
        raise ValueError(
            f"Precio inválido: {precio} debe ser mayor que cero"
        )
    return precio


def validar_stock(stock_raw: str | int) -> int:
    """
    Convierte stock_raw a entero.

    Lanza ValueError si no es entero o si es negativo.

    Args:
        stock_raw: Valor crudo del stock (texto o entero).

    Returns:
        El stock como entero no negativo.

    Raises:
        ValueError: Si el valor no puede convertirse a entero o si es
            negativo.
    """
    try:
        stock = int(str(stock_raw).strip())
    except ValueError as exc:
        raise ValueError(
            f"Stock inválido: '{stock_raw}' no es un número entero"
        ) from exc

    if stock < 0:
        raise ValueError(f"Stock inválido: {stock} no puede ser negativo")
    return stock


def normalizar_categoria(nombre: str) -> str:
    """
    Normaliza el nombre de la categoría.

    Elimina espacios y aplica formato Título a cada palabra.
    Ejemplo: ' TECNOLOGÍA ' → 'Tecnología'.

    Args:
        nombre: Nombre crudo de la categoría.

    Returns:
        El nombre de la categoría en formato Título, sin espacios
        sobrantes.

    Raises:
        ValueError: Si el nombre queda vacío después de normalizar.
    """
    nombre_limpio = nombre.strip()
    if not nombre_limpio:
        raise ValueError("Categoría inválida: el nombre no puede estar vacío")
    return nombre_limpio.title()


def calcular_valor_inventario(
    precios: Sequence[Decimal],
    stocks: Sequence[int],
) -> Decimal:
    """
    Calcula el valor total del inventario como suma de precio * stock.

    Lanza ValueError si las secuencias tienen longitudes diferentes.

    Args:
        precios: Secuencia de precios unitarios (Decimal).
        stocks: Secuencia de cantidades en stock (int), en el mismo
            orden que precios.

    Returns:
        El valor total del inventario (Decimal).

    Raises:
        ValueError: Si precios y stocks no tienen la misma longitud.
    """
    if len(precios) != len(stocks):
        raise ValueError(
            f"Secuencias de longitud distinta: {len(precios)} precios "
            f"vs {len(stocks)} stocks"
        )
    return sum(
        (Decimal(precio) * Decimal(stock) for precio, stock in zip(precios, stocks)),
        start=Decimal("0.00"),
    )
