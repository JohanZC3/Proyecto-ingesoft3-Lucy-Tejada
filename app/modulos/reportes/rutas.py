"""Rutas /reportes [CAR-07] y /dashboards [CAR-08] (administrador)."""

from datetime import date
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from app.comun import Paginacion
from app.modulos.reportes import dashboards, servicio
from app.modulos.reportes.definiciones import REPORTES, Filtros
from app.modulos.reportes.exportacion import EXPORTADORES, TIPOS_MIME
from app.seguridad import SesionBD, SoloAdministrador

router = APIRouter(tags=["reportes"])

TipoReporte = Literal["matriculados", "asistencia", "evaluaciones", "ocupacion", "desercion"]
Formato = Literal["xlsx", "pdf", "csv"]


def filtros_dependencia(
    periodo_id: int | None = None,
    programa_id: int | None = None,
    grupo_id: int | None = None,
    educador_id: int | None = None,
    estado: Annotated[str | None, Query(max_length=30)] = None,
) -> Filtros:
    return Filtros(periodo_id, programa_id, grupo_id, educador_id, estado)


FiltrosDep = Annotated[Filtros, Depends(filtros_dependencia)]


# ---------------------------------------------------------------- reportes


@router.get("/reportes", summary="Catálogo de reportes disponibles [CAR-07]")
def catalogo(_admin: SoloAdministrador) -> dict[str, Any]:
    return {tipo: servicio.describir(r) for tipo, r in REPORTES.items()}


@router.get("/reportes/{tipo}", summary="Consultar un reporte con filtros [CAR-07]")
def consultar(
    tipo: TipoReporte,
    sesion: SesionBD,
    _admin: SoloAdministrador,
    filtros: FiltrosDep,
    paginacion: Annotated[Paginacion, Depends()],
) -> dict[str, Any]:
    """Respuesta: `{titulo, columnas, datos, total, pagina, limite, resumen}`.
    El resumen se calcula sobre todas las filas filtradas, no solo la página."""
    return servicio.consultar(sesion, tipo, filtros, paginacion)


@router.get(
    "/reportes/{tipo}/exportar",
    summary="Exportar un reporte a Excel, PDF o CSV [CAR-07]",
    response_class=Response,
    responses={200: {"content": {m: {} for m in TIPOS_MIME.values()}}},
)
def exportar(
    tipo: TipoReporte,
    sesion: SesionBD,
    _admin: SoloAdministrador,
    filtros: FiltrosDep,
    formato: Formato = "xlsx",
) -> Response:
    """Mismos filtros que la consulta en pantalla; incluye todas las filas (máx. 20.000)."""
    reporte, filas, resumen = servicio.filas_completas(sesion, tipo, filtros)
    contenido = EXPORTADORES[formato](
        reporte, filas, servicio.describir_filtros(sesion, filtros), resumen
    )
    nombre = f"reporte_{tipo}_{date.today().isoformat()}.{formato}"
    return Response(
        content=contenido,
        media_type=TIPOS_MIME[formato],
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


# ---------------------------------------------------------------- dashboards

NivelGeografico = Literal["municipio", "comuna", "barrio"]


def _clave(nombre: str, *partes: Any) -> tuple:
    return (nombre, *partes)


@router.get("/dashboards/matricula", summary="Matrícula por programa y período [CAR-08]")
def dashboard_matricula(
    sesion: SesionBD,
    _admin: SoloAdministrador,
    periodo_id: int | None = None,
    programa_id: int | None = None,
) -> dict[str, Any]:
    return dashboards.en_cache(
        _clave("matricula", periodo_id, programa_id),
        lambda: dashboards.matricula(sesion, periodo_id, programa_id),
    )


@router.get("/dashboards/geografico", summary="Distribución geográfica [CAR-08]")
def dashboard_geografico(
    sesion: SesionBD,
    _admin: SoloAdministrador,
    periodo_id: int | None = None,
    programa_id: int | None = None,
    nivel: NivelGeografico = "comuna",
) -> dict[str, Any]:
    """Por municipio, comuna o barrio, en barras (supuesto S-4: sin mapa)."""
    return dashboards.en_cache(
        _clave("geografico", periodo_id, programa_id, nivel),
        lambda: dashboards.geografico(sesion, periodo_id, programa_id, nivel),
    )


@router.get("/dashboards/asistencia", summary="Asistencia promedio por programa [CAR-08]")
def dashboard_asistencia(
    sesion: SesionBD,
    _admin: SoloAdministrador,
    periodo_id: int | None = None,
    programa_id: int | None = None,
) -> dict[str, Any]:
    return dashboards.en_cache(
        _clave("asistencia", periodo_id, programa_id),
        lambda: dashboards.asistencia(sesion, periodo_id, programa_id),
    )


@router.get("/dashboards/evaluaciones", summary="Distribución de niveles de evaluación [CAR-08]")
def dashboard_evaluaciones(
    sesion: SesionBD,
    _admin: SoloAdministrador,
    periodo_id: int | None = None,
    programa_id: int | None = None,
) -> dict[str, Any]:
    return dashboards.en_cache(
        _clave("evaluaciones", periodo_id, programa_id),
        lambda: dashboards.evaluaciones(sesion, periodo_id, programa_id),
    )


@router.get("/dashboards/programas", summary="Ocupación de cupos por programa [CAR-08]")
def dashboard_programas(
    sesion: SesionBD,
    _admin: SoloAdministrador,
    periodo_id: int | None = None,
    programa_id: int | None = None,
) -> dict[str, Any]:
    return dashboards.en_cache(
        _clave("programas", periodo_id, programa_id),
        lambda: dashboards.programas(sesion, periodo_id, programa_id),
    )


@router.get("/dashboards/desercion", summary="Tasa de deserción (RN-08) [CAR-08]")
def dashboard_desercion(
    sesion: SesionBD,
    _admin: SoloAdministrador,
    periodo_id: int | None = None,
    programa_id: int | None = None,
) -> dict[str, Any]:
    return dashboards.en_cache(
        _clave("desercion", periodo_id, programa_id),
        lambda: dashboards.desercion(sesion, periodo_id, programa_id),
    )
