"""Exportación de reportes a CSV, Excel (.xlsx) y PDF [CAR-07].

Todo en Python puro (csv, openpyxl, reportlab): sin dependencias del sistema.
Cada archivo incluye título, fecha de generación y los filtros aplicados.
"""

import csv
import io
from datetime import UTC, date, datetime
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.comun import HORA_COLOMBIA
from app.modulos.reportes.definiciones import Reporte
from app.modulos.reportes.servicio import texto_celda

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


def _escribir_hoja(
    hoja: Any,
    reporte: Reporte,
    filas: list[dict[str, Any]],
    filtros: list[tuple[str, str]],
    resumen: dict[str, Any] | None,
) -> None:
    """Título, filtros, encabezado con estilo, filas con formato, filtros y anchos."""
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


def a_xlsx(
    reporte: Reporte,
    filas: list[dict[str, Any]],
    filtros: list[tuple[str, str]],
    resumen: dict[str, Any] | None,
) -> bytes:
    libro = Workbook()
    hoja = libro.active
    hoja.title = reporte.titulo[:31]
    _escribir_hoja(hoja, reporte, filas, filtros, resumen)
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


# ---------------------------------------------------------------- informes de varias secciones
# (informe de gestión de la biblioteca, CAR-19). Cada sección es un mini-reporte.


def _como_reporte(seccion: dict[str, Any]) -> Reporte:
    from app.modulos.reportes.definiciones import Columna

    return Reporte(
        titulo=seccion["titulo"],
        descripcion="",
        columnas=[Columna(c, t, tipo) for c, t, tipo in seccion["columnas"]],
        consulta=lambda _f: None,  # type: ignore[arg-type,return-value]
        filtros_admitidos=(),
    )


def informe_a_csv(
    titulo: str, secciones: list[dict[str, Any]], filtros: list[tuple[str, str]]
) -> bytes:
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow([titulo])
    for nombre, valor in filtros:
        escritor.writerow([f"{nombre}: {valor}"])
    for seccion in secciones:
        reporte = _como_reporte(seccion)
        escritor.writerow([])
        escritor.writerow([seccion["titulo"]])
        escritor.writerow([c.titulo for c in reporte.columnas])
        for fila in seccion["filas"]:
            escritor.writerow([texto_celda(fila.get(c.clave), c.tipo) for c in reporte.columnas])
    return ("﻿" + salida.getvalue()).encode("utf-8")


def informe_a_xlsx(
    titulo: str, secciones: list[dict[str, Any]], filtros: list[tuple[str, str]]
) -> bytes:
    """Una hoja por sección, con el mismo formato de los reportes."""
    libro = Workbook()
    libro.remove(libro.active)
    for seccion in secciones:
        hoja = libro.create_sheet(seccion["titulo"][:31])
        _escribir_hoja(
            hoja, _como_reporte(seccion), seccion["filas"], [("Informe", titulo), *filtros], None
        )
    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


def informe_a_pdf(
    titulo: str, secciones: list[dict[str, Any]], filtros: list[tuple[str, str]]
) -> bytes:
    salida = io.BytesIO()
    documento = SimpleDocTemplate(
        salida,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title=titulo,
        author="Centro Cultural Lucy Tejada",
    )
    estilos = getSampleStyleSheet()
    celda = estilos["BodyText"].clone("celda_informe", fontSize=8, leading=10)
    encabezado = celda.clone(
        "encabezado_informe", textColor=colors.white, fontName="Helvetica-Bold"
    )
    elementos: list[Any] = [
        Paragraph(_escapar(titulo), estilos["Title"]),
        Paragraph(f"Generado: {_ahora_texto()}", estilos["Normal"]),
    ]
    elementos += [Paragraph(f"{n}: {_escapar(v)}", estilos["Normal"]) for n, v in filtros]
    for seccion in secciones:
        reporte = _como_reporte(seccion)
        elementos += [
            Spacer(1, 0.5 * cm),
            Paragraph(_escapar(seccion["titulo"]), estilos["Heading2"]),
        ]
        datos = [[Paragraph(c.titulo, encabezado) for c in reporte.columnas]]
        datos += [
            [
                Paragraph(_escapar(texto_celda(f.get(c.clave), c.tipo)), celda)
                for c in reporte.columnas
            ]
            for f in seccion["filas"]
        ] or [
            [Paragraph("Sin registros en el período.", celda)] + [""] * (len(reporte.columnas) - 1)
        ]
        tabla = Table(datos, repeatRows=1, hAlign="LEFT")
        tabla.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6A1B4D")),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#F3F3F3")],
                    ),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#BBBBBB")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        elementos.append(tabla)
    documento.build(elementos)
    return salida.getvalue()


EXPORTADORES_INFORME = {"csv": informe_a_csv, "xlsx": informe_a_xlsx, "pdf": informe_a_pdf}
