"""Exportación de reportes a CSV, Excel (.xlsx) y PDF [CAR-07].

Todo en Python puro (csv, openpyxl, reportlab): sin dependencias del sistema.
Cada archivo incluye título, fecha de generación y los filtros aplicados.
"""

import csv
import io
from datetime import UTC, date, datetime, timedelta, timezone
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.modulos.reportes.definiciones import Reporte
from app.modulos.reportes.servicio import texto_celda

# Colombia: UTC-5 todo el año (no tiene horario de verano).
HORA_COLOMBIA = timezone(timedelta(hours=-5), "COT")

TIPOS_MIME = {
    "csv": "text/csv; charset=utf-8",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pdf": "application/pdf",
}


def _ahora_texto() -> str:
    return datetime.now(UTC).astimezone(HORA_COLOMBIA).strftime("%d/%m/%Y %H:%M (hora de Colombia)")


def _resumen_texto(resumen: dict[str, Any] | None) -> str:
    if not resumen:
        return ""
    return " · ".join(f"{k.replace('_', ' ')}: {v}" for k, v in resumen.items())


def a_csv(reporte: Reporte, filas: list[dict[str, Any]], *_: Any) -> bytes:
    """CSV con BOM UTF-8 para que Excel muestre bien las tildes."""
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow([c.titulo for c in reporte.columnas])
    for fila in filas:
        escritor.writerow([texto_celda(fila.get(c.clave), c.tipo) for c in reporte.columnas])
    return ("﻿" + salida.getvalue()).encode("utf-8")


def a_xlsx(
    reporte: Reporte,
    filas: list[dict[str, Any]],
    filtros: list[tuple[str, str]],
    resumen: dict[str, Any] | None,
) -> bytes:
    libro = Workbook()
    hoja = libro.active
    hoja.title = reporte.titulo[:31]
    hoja.append([f"Centro Cultural Lucy Tejada — {reporte.titulo}"])
    hoja["A1"].font = Font(bold=True, size=14)
    hoja.append([f"Generado: {_ahora_texto()}"])
    for nombre, valor in filtros:
        hoja.append([f"{nombre}: {valor}"])
    if resumen:
        hoja.append([_resumen_texto(resumen)])
    hoja.append([])

    fila_encabezado = hoja.max_row + 1
    hoja.append([c.titulo for c in reporte.columnas])
    for celda in hoja[fila_encabezado]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor="6A1B4D")
        celda.alignment = Alignment(vertical="center", wrap_text=True)

    for fila in filas:
        valores = []
        for c in reporte.columnas:
            valor = fila.get(c.clave)
            if c.tipo == "porcentaje" and valor is not None:
                valor = valor / 100  # se guarda como número con formato de porcentaje
            if isinstance(valor, datetime):
                valor = valor.replace(tzinfo=None)  # Excel no admite zona horaria
            valores.append(valor)
        hoja.append(valores)
        for celda, columna in zip(hoja[hoja.max_row], reporte.columnas, strict=True):
            if columna.tipo == "porcentaje":
                celda.number_format = "0.0%"
            elif columna.tipo == "fecha" and isinstance(celda.value, date | datetime):
                celda.number_format = "DD/MM/YYYY"

    hoja.freeze_panes = hoja.cell(row=fila_encabezado + 1, column=1)
    hoja.auto_filter.ref = (
        f"A{fila_encabezado}:{get_column_letter(len(reporte.columnas))}{hoja.max_row}"
    )
    for indice, columna in enumerate(reporte.columnas, start=1):
        largo = max(
            [len(columna.titulo)]
            + [len(texto_celda(f.get(columna.clave), columna.tipo)) for f in filas[:500]]
        )
        hoja.column_dimensions[get_column_letter(indice)].width = min(max(largo + 2, 8), 50)

    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


def a_pdf(
    reporte: Reporte,
    filas: list[dict[str, Any]],
    filtros: list[tuple[str, str]],
    resumen: dict[str, Any] | None,
) -> bytes:
    salida = io.BytesIO()
    documento = SimpleDocTemplate(
        salida,
        pagesize=landscape(A4),
        leftMargin=1.2 * cm,
        rightMargin=1.2 * cm,
        topMargin=1.2 * cm,
        bottomMargin=1.2 * cm,
        title=reporte.titulo,
        author="Centro Cultural Lucy Tejada",
    )
    estilos = getSampleStyleSheet()
    celda = estilos["BodyText"].clone("celda", fontSize=7, leading=8.5)
    encabezado = celda.clone("encabezado", textColor=colors.white, fontName="Helvetica-Bold")

    elementos: list[Any] = [
        Paragraph(f"Centro Cultural Lucy Tejada — {reporte.titulo}", estilos["Title"]),
        Paragraph(f"Generado: {_ahora_texto()}", estilos["Normal"]),
    ]
    for nombre, valor in filtros:
        elementos.append(Paragraph(f"{nombre}: {_escapar(valor)}", estilos["Normal"]))
    if resumen:
        elementos.append(Paragraph(_escapar(_resumen_texto(resumen)), estilos["Normal"]))
    elementos.append(Spacer(1, 0.4 * cm))

    datos = [[Paragraph(c.titulo, encabezado) for c in reporte.columnas]]
    for fila in filas:
        datos.append(
            [
                Paragraph(_escapar(texto_celda(fila.get(c.clave), c.tipo)), celda)
                for c in reporte.columnas
            ]
        )
    if len(datos) == 1:
        vacia = [Paragraph("Sin registros para los filtros indicados.", celda)]
        datos.append(vacia + [""] * (len(reporte.columnas) - 1))

    tabla = Table(datos, repeatRows=1)
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6A1B4D")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F3F3")]),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#BBBBBB")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    elementos.append(tabla)
    documento.build(elementos)
    return salida.getvalue()


def _escapar(texto: str) -> str:
    """reportlab interpreta un mini-HTML en Paragraph: se escapan <, > y &."""
    return texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


EXPORTADORES = {"csv": a_csv, "xlsx": a_xlsx, "pdf": a_pdf}
