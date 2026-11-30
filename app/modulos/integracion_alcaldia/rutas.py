"""Rutas /integracion-alcaldia (administrador) [ON-1, supuesto S-5]."""

from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import Response

from app.modulos.integracion_alcaldia import servicio
from app.seguridad import SesionBD, SoloAdministrador

router = APIRouter(prefix="/integracion-alcaldia", tags=["integracion-alcaldia"])

CSV = "text/csv; charset=utf-8"


def _descarga(contenido: bytes, nombre: str) -> Response:
    return Response(
        content=contenido,
        media_type=CSV,
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


@router.post("/importar", summary="Importar CSV de inscritos de la Alcaldía [ON-1]")
def importar(
    sesion: SesionBD,
    _admin: SoloAdministrador,
    archivo: Annotated[UploadFile, File(description="CSV (UTF-8 o Latin-1; separador , o ;)")],
    simular: bool = False,
) -> dict[str, Any]:
    """Crea los estudiantes nuevos con usuario y clave temporal (se muestran una sola vez).
    Los ya registrados (mismo documento o correo) se omiten. Máximo 500 filas / 2 MB.
    Con `simular=true` solo valida el archivo, sin guardar nada."""
    return servicio.importar(sesion, archivo.file.read(servicio.MAX_BYTES + 1), simular)


@router.get("/exportar", summary="Exportar estudiantes en CSV [ON-1]")
def exportar(sesion: SesionBD, _admin: SoloAdministrador, solo_activos: bool = True) -> Response:
    return _descarga(servicio.exportar(sesion, solo_activos), f"estudiantes_{date.today()}.csv")


@router.get("/plantilla", summary="Plantilla CSV de importación")
def plantilla(_admin: SoloAdministrador) -> Response:
    return _descarga(servicio.plantilla(), "plantilla_inscritos_alcaldia.csv")
