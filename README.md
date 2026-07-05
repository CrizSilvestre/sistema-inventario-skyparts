# Sistema de Gestión de Inventario — SkyParts RD

**Estudiante:** Cris Silvestre · Matrícula 100098661
**Asignatura:** Programación en Python (MBD-107-S02) · Unidad 3
**Facilitador:** Luis Eduardo Bayonet Robles, PhD

## Instalación

```bash
pip install "sqlalchemy>=2.0,<3.0"
```

O, dentro del cuaderno (recomendado, funciona igual en Jupyter local o
Google Colab):

```python
%pip install "sqlalchemy>=2.0,<3.0"
```

## Orden de ejecución

Ejecutar `Silvestre_Criz_U3.ipynb` de arriba hacia abajo con
**Kernel → Restart & Run All**. Las fases se ejecutan en este orden y
cada una depende de que la anterior haya corrido en la misma sesión:

1. **Fase 1** — instala/verifica el entorno e importa `validaciones.py`.
2. **Fase 2** — lee y valida `productos.csv`, recrea `catalogo.db` desde
   cero con `sqlite3` y agrega la columna `activo` con `ALTER TABLE`.
3. **Fase 3** — define los modelos SQLAlchemy ORM, crea la tabla
   `movimientos_inventario` (sin tocar las tablas ya cargadas) y ejecuta
   el CRUD completo (CREATE, READ, UPDATE, DELETE).
4. **Fase 4** — ejecuta las cuatro consultas agregadas y exporta
   `reporte_inventario.csv`.

No se requiere ningún orden manual adicional: el cuaderno es
autocontenido y reproducible.

## Estructura y propósito de cada archivo

| Archivo | Propósito |
|---|---|
| `Silvestre_Criz_U3.ipynb` | Cuaderno ejecutable con las cinco fases del proyecto. |
| `validaciones.py` | Módulo con las cinco funciones de validación (único `.py` adicional). |
| `productos.csv` | Datos de entrada: 12 productos propios en 4 categorías. |
| `catalogo.db` | Base de datos SQLite generada por el cuaderno (no editar a mano). |
| `reporte_inventario.csv` | Reporte agregado exportado por la Fase 4. |
| `Silvestre_Criz_U3_informe.docx` | Fuente editable del informe (portada, tablas de resultados, sección de retos y aprendizajes). |
| `Silvestre_Criz_U3_informe.pdf` | Informe de decisiones de diseño (695 palabras), exportado desde el `.docx`. |
| `generar_informe.py` | Script que genera el `.docx` y lo exporta a `.pdf` (requiere Word o LibreOffice instalado). |
| `README.md` | Este documento. |

## Decisiones técnicas principales

- Valores monetarios en `Decimal` / `Numeric(12,2)`, nunca `float`.
- Restricciones de negocio (`precio > 0`, `stock >= 0`, `tipo IN (...)`)
  aplicadas en la base de datos, no solo en Python.
- Claves foráneas activadas explícitamente (`PRAGMA foreign_keys = ON`)
  tanto en `sqlite3` como en cada conexión de SQLAlchemy.
- `cascade='all, delete-orphan'` en `Categoria.productos` y
  `Producto.movimientos`, justificado en el informe.
- Base de datos recreada desde cero en cada ejecución (solo válido en
  entorno académico) para garantizar reproducibilidad total.

Ver el informe (`Silvestre_Criz_U3_informe.pdf`) para el detalle
completo de cada decisión y la interpretación de negocio de los
resultados.

## Editar el informe

El informe se edita directamente en `Silvestre_Criz_U3_informe.docx`
(abrir con Word) y luego se exporta a PDF con **Archivo → Guardar
como → PDF**. Si prefieres regenerarlo desde cero con el contenido
fijo del script, corre:

```bash
python generar_informe.py
```

Esto reescribe el `.docx` y lo reconvierte a `.pdf` automáticamente
(usa Word en macOS vía AppleScript, o LibreOffice si está disponible).

## Enlace al video

El enlace al video demostrativo se entrega en el campo de texto de la
plataforma y también se incluye en la Sección 6 del informe.
