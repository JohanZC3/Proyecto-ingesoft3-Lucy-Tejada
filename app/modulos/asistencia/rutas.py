"""Rutas de asistencia [CAR-05]."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, status

from app.modulos.asistencia import servicio
from app.modulos.asistencia.esquemas import (
    AsistenciasSesion,
    SesionConAsistencias,
    SesionCrear,
    SesionLeer,
)
from app.modulos.asistencia.modelos import SesionClase
from app.modulos.usuarios.modelos import Rol, Usuario
from app.seguridad import SesionBD, autorizar

router = APIRouter(tags=["asistencia"])

EducadorOAdmin = Annotated[Usuario, Depends(autorizar(Rol.educador))]


@router.post(
    "/grupos/{grupo_id:int}/sesiones",
    response_model=SesionLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Crear sesión de clase [CAR-05]",
)
def crear_sesion(
    grupo_id: int, datos: SesionCrear, sesion: SesionBD, usuario: EducadorOAdmin
) -> SesionClase:
    """Una sesión por grupo y fecha. Solo el educador del grupo o el administrador (RN-06)."""
    return servicio.crear_sesion(sesion, usuario, grupo_id, datos)


@router.put(
    "/sesiones/{sesion_id:int}/asistencias",
    response_model=SesionConAsistencias,
    summary="Registrar o corregir asistencia [CAR-05]",
)
def registrar_asistencias(
    sesion_id: int, datos: AsistenciasSesion, sesion: SesionBD, usuario: EducadorOAdmin
) -> dict[str, Any]:
    """Estados: presente, ausente, excusa. Si ya existía el registro, se corrige."""
    return servicio.registrar_asistencias(sesion, usuario, sesion_id, datos)


@router.get(
    "/grupos/{grupo_id:int}/asistencias",
    response_model=list[SesionConAsistencias],
    summary="Historial de asistencia del grupo [CAR-05]",
)
def historial(grupo_id: int, sesion: SesionBD, usuario: EducadorOAdmin) -> list[dict[str, Any]]:
    return servicio.historial_grupo(sesion, usuario, grupo_id)
