"""Rutas del informe de gestión y del dashboard de la biblioteca [CAR-19, CAR-08]."""

from datetime import date, timedelta
from typing import Any, Literal

from fastapi import APIRouter
from fastapi.responses import Response

from app.errores import ErrorValidacion
from app.modulos.biblioteca.informes import servicio
from app.modulos.reportes.exportacion import EXPORTADORES_INFORME, TIPOS_MIME
from app.seguridad import Bibliotecario, SesionBD

router = APIRouter(prefix="/biblioteca", tags=["biblioteca"])

TITULO = "Informe de gestión — Biblioteca Pública Ramón Correa Mejía"


def _validar_rango(desde: date | None, hasta: date | None) -> tuple[date, date]:
    hasta = hasta or date.today()
    desde = desde or hasta.replace(day=1)  # por defecto: el mes en curso
    if desde > hasta:
        raise ErrorValidacion("La fecha inicial no puede ser posterior a la final.")
    if hasta - desde > timedelta(days=731):
        raise ErrorValidacion("El rango máximo es de 2 años.")
    return desde, hasta


@router.get("/informes/gestion", summary="Informe de gestión de la biblioteca [CAR-19]")
def informe_gestion(
    sesion: SesionBD,
    _usuario: Bibliotecario,
    desde: date | None = None,
    hasta: date | None = None,
) -> dict[str, Any]:
    """Préstamos, material más prestado, usuarios nuevos, actividades, atenciones en sala,
    inventario y encuestas del período. Por defecto, el mes en curso."""
    desde, hasta = _validar_rango(desde, hasta)
    secciones = servicio.secciones_informe(sesion, desde, hasta)
    return {
        "titulo": TITULO,
        "desde": desde,
        "hasta": hasta,
        "secciones": [
            {
                **s,
                "columnas": [
                    {"clave": c, "titulo": t, "tipo": tipo} for c, t, tipo in s["columnas"]
                ],
            }
            for s in secciones
        ],
    }


@router.get(
    "/informes/gestion/exportar",
    summary="Exportar el informe de gestión a Excel, PDF o CSV [CAR-19]",
    response_class=Response,
)
def exportar_informe(
    sesion: SesionBD,
    _usuario: Bibliotecario,
    formato: Literal["xlsx", "pdf", "csv"] = "pdf",
    desde: date | None = None,
    hasta: date | None = None,
) -> Response:
    desde, hasta = _validar_rango(desde, hasta)
    contenido = EXPORTADORES_INFORME[formato](
        TITULO,
        servicio.secciones_informe(sesion, desde, hasta),
        [("Período", f"{desde:%d/%m/%Y} a {hasta:%d/%m/%Y}")],
    )
    return Response(
        content=contenido,
        media_type=TIPOS_MIME[formato],
        headers={
            "Content-Disposition": (
                f'attachment; filename="informe_gestion_{desde}_{hasta}.{formato}"'
            )
        },
    )


@router.get("/dashboard", summary="Indicadores de la biblioteca [CAR-19, CAR-08]")
def dashboard(sesion: SesionBD, _usuario: Bibliotecario) -> dict[str, Any]:
    return servicio.dashboard(sesion)
