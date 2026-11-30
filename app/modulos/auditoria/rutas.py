"""Rutas /auditoria (administrador) [CAR-10]."""

from datetime import date
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query

from app.comun import Pagina, Paginacion
from app.modulos.auditoria import servicio
from app.modulos.auditoria.esquemas import RegistroAuditoria
from app.seguridad import SesionBD, SoloAdministrador

router = APIRouter(prefix="/auditoria", tags=["auditoria"])

Accion = Literal["login", "login_fallido", "crear", "actualizar", "eliminar"]


@router.get("", response_model=Pagina[RegistroAuditoria], summary="Consultar auditoría [CAR-10]")
def listar(
    sesion: SesionBD,
    _admin: SoloAdministrador,
    paginacion: Annotated[Paginacion, Depends()],
    usuario: Annotated[str | None, Query(max_length=100, description="Correo (contiene)")] = None,
    accion: Accion | None = None,
    entidad: Annotated[
        str | None, Query(max_length=60, description="Tabla, p. ej. estudiantes")
    ] = None,
    desde: date | None = None,
    hasta: date | None = None,
) -> dict[str, Any]:
    """Inicios de sesión y modificaciones con usuario, fecha/hora, IP y datos antes/después."""
    return servicio.listar(
        sesion,
        paginacion,
        usuario=usuario,
        accion=accion,
        entidad=entidad,
        desde=desde,
        hasta=hasta,
    )


@router.get("/entidades", response_model=list[str], summary="Entidades con registros de auditoría")
def entidades(sesion: SesionBD, _admin: SoloAdministrador) -> list[str]:
    return servicio.entidades(sesion)
