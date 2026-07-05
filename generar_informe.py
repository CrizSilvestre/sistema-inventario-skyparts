"""Genera Silvestre_Criz_U3_informe.docx (y su PDF) a partir de contenido fijo.

Produce el informe de decisiones de diseño con una estructura visual más
clara que un PDF plano: portada centrada, encabezados jerárquicos,
tablas para los resultados agregados y encabezado/pie de página.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Pt, Cm, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

AZUL_UAPA = RGBColor(0x1F, 0x3A, 0x63)
GRIS_TEXTO = RGBColor(0x22, 0x22, 0x22)

FUENTE = "Times New Roman"
TAMANO_BASE = Pt(12)

OUT_DOCX = Path("Silvestre_Criz_U3_informe.docx")
OUT_PDF = Path("Silvestre_Criz_U3_informe.pdf")


def set_base_style(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = FUENTE
    style.font.size = TAMANO_BASE
    style.font.color.rgb = GRIS_TEXTO
    pf = style.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(8)
    # Fuente para texto en Asia/complex script (evita fallback a Calibri)
    rpr = style.element.get_or_add_rPr()
    rFonts = rpr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rpr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), FUENTE)


def add_heading(doc: Document, text: str, level: int) -> None:
    p = doc.add_heading(level=level)
    run = p.add_run(text)
    run.font.name = FUENTE
    run.font.color.rgb = AZUL_UAPA
    run.font.bold = True
    run.font.size = Pt(16 if level == 1 else 13 if level == 2 else 12)
    p.paragraph_format.space_before = Pt(14 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True


def add_body(doc: Document, runs: list[tuple[str, bool]]) -> None:
    """runs: lista de (texto, negrita)."""
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for text, bold in runs:
        r = p.add_run(text)
        r.font.name = FUENTE
        r.font.size = TAMANO_BASE
        r.font.bold = bold


def shade_header_row(table, color_hex: str = "1F3A63") -> None:
    for cell in table.rows[0].cells:
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), color_hex)
        cell._tc.get_or_add_tcPr().append(shd)


def add_table(doc: Document, headers: list[str], rows: list[list[str]],
              bold_last_row: bool = False):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        r = p.add_run(h)
        r.font.bold = True
        r.font.name = FUENTE
        r.font.size = Pt(11)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    shade_header_row(table)
    for row_i, row in enumerate(rows):
        cells = table.add_row().cells
        is_last = bold_last_row and row_i == len(rows) - 1
        for i, val in enumerate(row):
            p = cells[i].paragraphs[0]
            r = p.add_run(val)
            r.font.name = FUENTE
            r.font.size = Pt(11)
            r.font.bold = is_last
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return table


def add_header_footer(doc: Document) -> None:
    section = doc.sections[0]
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)

    header = section.header
    hp = header.paragraphs[0]
    hp.text = ""
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = hp.add_run("SkyParts RD · Informe de Decisiones de Diseño · Unidad 3")
    r.font.size = Pt(9)
    r.font.name = FUENTE
    r.font.color.rgb = RGBColor(0x60, 0x60, 0x60)
    r.italic = True

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run()
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = "PAGE"
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run.font.size = Pt(9)
    run.font.name = FUENTE


def build_cover(doc: Document) -> None:
    def centered(text: str, size: int, bold: bool = False, color=None,
                 space_after: int = 6) -> None:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(space_after)
        r = p.add_run(text)
        r.font.name = FUENTE
        r.font.size = Pt(size)
        r.font.bold = bold
        if color:
            r.font.color.rgb = color

    for _ in range(4):
        doc.add_paragraph()
    centered("UNIVERSIDAD ABIERTA PARA ADULTOS (UAPA)", 15, True, AZUL_UAPA)
    centered("Vicerrectoría de Investigación y Postgrado", 12)
    for _ in range(3):
        doc.add_paragraph()
    centered("Informe de Decisiones de Diseño", 17, True, AZUL_UAPA, 2)
    centered("Sistema de Gestión de Inventario Comercial — SkyParts RD", 13, False, None, 2)
    for _ in range(4):
        doc.add_paragraph()
    centered("Estudiante: Cris Silvestre", 12, True)
    centered("Matrícula: 100098661", 12)
    centered("Asignatura: Programación en Python (MBD-107-S02)", 12)
    centered("Unidad: Unidad 3 — Funciones, Módulos y Archivos con Python", 12)
    centered("Facilitador: Luis Eduardo Bayonet Robles, PhD", 12)
    centered("Fecha: 4 de julio de 2026", 12)
    doc.add_page_break()


def build_body(doc: Document) -> None:
    add_heading(doc, "1. Introducción", 1)
    add_body(doc, [(
        "SkyParts RD es una distribuidora dominicana de tecnología aeronáutica: "
        "aviónica, equipo de piloto, drones/UAV y equipos de comunicación para "
        "aviación general. El objetivo de este sistema es reemplazar el control "
        "manual del inventario por una solución reproducible que valide los datos "
        "de entrada, mantenga la integridad referencial del catálogo y produzca "
        "reportes agregados que apoyen decisiones de reposición y de negocio.", False)])

    add_heading(doc, "2. Decisiones de diseño", 1)

    add_heading(doc, "Decimal vs. float", 2)
    add_body(doc, [(
        "Los valores monetarios usan Decimal y columnas Numeric(12,2), nunca "
        "float: el punto flotante binario no representa con exactitud la mayoría "
        "de las fracciones decimales, y en un sistema que multiplica precio por "
        "stock y suma por categoría, ese error se acumula y distorsiona el valor "
        "reportado del inventario.", False)])

    add_heading(doc, "Restricciones SQL", 2)
    add_body(doc, [(
        "La tabla productos aplica CHECK(precio > 0) y CHECK(stock >= 0) en "
        "sqlite3 (Fase 2) y CheckConstraint en MovimientoInventario (Fase 3): la "
        "regla de negocio se cumple en la base de datos, no solo en Python. La FK "
        "categoria_id con REFERENCES categorias(id), junto con PRAGMA "
        "foreign_keys = ON en cada conexión, evita productos huérfanos.", False)])

    add_heading(doc, "Relaciones ORM y cascade", 2)
    add_body(doc, [(
        "Categoria.productos y Producto.movimientos usan cascade='all, "
        "delete-orphan' porque ni un producto tiene sentido sin su categoría ni "
        "un movimiento sin su producto. back_populates se prefirió sobre backref "
        "porque obliga a declarar explícitamente ambos lados de la relación.", False)])

    add_heading(doc, "Reproducibilidad", 2)
    add_body(doc, [(
        "catalogo.db se elimina y recrea al inicio de la Fase 2 (válido solo en "
        "entorno académico; en producción se usarían migraciones como Alembic). "
        "La Fase 3 nunca reinserta categorías ni productos: solo agrega "
        "movimientos_inventario si no existe, sin drop_all(), por lo que "
        "Kernel → Restart & Run All no genera duplicados.", False)])

    add_heading(doc, "3. Validaciones", 1)
    add_body(doc, [
        ("Las cinco funciones lanzan ValueError", True),
        (", la excepción estándar de Python para un valor sintácticamente "
         "correcto pero semánticamente inválido. ", False),
        ("validar_nombre", True), (" rechaza nombres de menos de 3 caracteres "
         "(ej. \"ab\"). ", False),
        ("validar_precio", True), (" convierte a Decimal con dos decimales y "
         "rechaza valores no numéricos o ≤ 0 (ej. \"-500\"). ", False),
        ("validar_stock", True), (" convierte a entero y rechaza negativos "
         "(ej. \"-3\"). ", False),
        ("normalizar_categoria", True), (" aplica formato Título y rechaza "
         "cadenas vacías. ", False),
        ("calcular_valor_inventario", True), (" rechaza secuencias de precios "
         "y stocks de longitud distinta. El módulo se importa en la Fase 1 con "
         "from validaciones import ... y se reutiliza en la Fase 2 para validar "
         "cada fila del CSV.", False),
    ])

    add_heading(doc, "4. Resultados", 1)
    add_body(doc, [(
        "El reporte agregado (reporte_inventario.csv) muestra un valor total de "
        "inventario de RD$3,327,900.00 en cuatro categorías:", False)])
    add_table(doc, ["Categoría", "Valor del inventario (RD$)"], [
        ["Aviónica", "1,592,000.00"],
        ["Drones y UAV", "915,000.00"],
        ["Equipo de Piloto", "458,500.00"],
        ["Comunicación", "362,400.00"],
        ["Total", "3,327,900.00"],
    ], bold_last_row=True)
    add_body(doc, [(
        "Aunque Drones y UAV tiene el precio promedio más alto por unidad, "
        "Aviónica concentra más stock acumulado, es decir, más capital de "
        "SkyParts RD inmovilizado ahí. La consulta de bajo stock (umbral < 6 "
        "unidades) identificó tres candidatos a reposición inmediata:", False)])
    add_table(doc, ["Producto", "Categoría", "Stock"], [
        ["Altímetro digital Kollsman", "Aviónica", "3"],
        ["Casco de vuelo Gentex", "Equipo de Piloto", "3"],
        ["Auriculares Bose A20", "Equipo de Piloto", "5"],
    ])
    add_body(doc, [(
        "Los dos últimos son de alto valor unitario, así que un quiebre de "
        "stock ahí representa una pérdida de venta considerable por unidad, no "
        "solo un problema de volumen.", False)])

    add_heading(doc, "5. sqlite3 vs. SQLAlchemy ORM", 1)
    add_body(doc, [(
        "sqlite3 se usó en la Fase 2 para la carga masiva con executemany y "
        "para el cambio de esquema (ALTER TABLE), operaciones de bajo nivel que "
        "el ORM no ejecuta: create_all() solo crea tablas que no existen. "
        "SQLAlchemy ORM se usó en la Fase 3 para el CRUD relacional porque "
        "expresa las relaciones Categoria–Producto–Movimiento como objetos "
        "Python en vez de JOINs manuales, y gestiona sesión y transacciones. En "
        "resumen: sqlite3 para infraestructura de datos; SQLAlchemy ORM para la "
        "lógica de negocio del día a día.", False)])

    add_heading(doc, "6. Retos y aprendizajes del proyecto", 1)
    add_body(doc, [(
        "El mayor reto no fue la sintaxis sino mantener una sola fuente de "
        "verdad entre sqlite3 y el ORM: la Fase 3 debía leer las categorías y "
        "productos ya cargados en la Fase 2 sin reinsertarlos, así que aprendí a "
        "recuperar objetos con select() por atributos únicos (categoría + "
        "nombre) en lugar de asumir id=1. También tuve que entender que el "
        "DetachedInstanceError no aparece por hacer commit, sino por acceder a "
        "una relación de carga diferida (como producto.movimientos) después de "
        "cerrar la Session; la solución fue consultar los datos dentro del "
        "bloque with Session(engine) as session, antes de que la sesión se "
        "cierre. Provocar el rollback de forma controlada, en vez de simplemente "
        "capturarlo, me obligó a diseñar a propósito un registro que violara una "
        "restricción real (precio ≤ 0), lo cual reforzó por qué cada regla de "
        "negocio debe existir también como CHECK en la base de datos y no solo "
        "como validación en Python.", False)])

    add_heading(doc, "7. Enlace al video", 1)
    add_body(doc, [(
        "Video demostrativo (aprox. 6–7 min): [enlace pendiente de publicar — "
        "se completará antes de la entrega final, según indique la plataforma].",
        False)])


def main() -> None:
    doc = Document()
    set_base_style(doc)
    add_header_footer(doc)
    build_cover(doc)
    build_body(doc)
    doc.save(OUT_DOCX)
    print(f"Generado: {OUT_DOCX}")
    convert_to_pdf()
    print(f"Generado: {OUT_PDF}")


def convert_to_pdf() -> None:
    """Exporta OUT_DOCX a OUT_PDF: intenta LibreOffice y cae a Word (macOS)."""
    docx_abs = Path(OUT_DOCX).resolve()
    pdf_abs = Path(OUT_PDF).resolve()

    try:
        result = subprocess.run(
            ["soffice", "--headless", "--convert-to", "pdf", str(docx_abs)],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode == 0 and pdf_abs.exists():
            return
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    script = f'''
    tell application "Microsoft Word"
        open POSIX file "{docx_abs}"
        set theDoc to active document
        save as theDoc file name "{pdf_abs}" file format format PDF
        close theDoc saving no
    end tell
    '''
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
