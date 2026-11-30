"""Rutas /educadores (administrador) y /educadores/me/grupos (educador) [CAR-05]."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, status

from app.comun import Pagina, Paginacion
from app.modulos.educadores import servicio
from app.modulos.educadores.esquemas import (
    EducadorActualizar,
    EducadorCreado,
    EducadorCrear,
    EducadorLeer,
)
from app.modulos.programas import servicio as programas
from app.modulos.programas.esquemas import GrupoLeer
from app.modulos.usuarios.modelos import Rol, Usuario
from app.seguridad import SesionBD, SoloAdministrador, autorizar

router = APIRouter(prefix="/educadores", tags=["educadores"])

SoloEducador = Annotated[Usuario, Depends(autorizar(Rol.educador))]


@router.get("/me/grupos", response_model=list[GrupoLeer], summary="Mis grupos [CAR-05]")
def mis_grupos(sesion: SesionBD, usuario: SoloEducador) -> list[dict[str, Any]]:
    return programas.grupos_del_educador(sesion, usuario)


@router.get("", response_model=Pagina[EducadorLeer], summary="Listar educadores")
def listar(
    sesion: SesionBD,
    _admin: SoloAdministrador,
    paginacion: Annotated[Paginacion, Depends()],
    buscar: Annotated[str | None, Query(max_length=100)] = None,
    activo: bool | None = None,
) -> dict[str, Any]:
    return servicio.listar(sesion, paginacion, buscar, activo)


@router.post(
    "",
    response_model=EducadorCreado,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar educador y generar credenciales [CAR-03]",
)
def crear(datos: EducadorCrear, sesion: SesionBD, _admin: SoloAdministrador) -> dict[str, Any]:
    return servicio.crear(sesion, datos)


@router.get("/{educador_id:int}", response_model=EducadorLeer, summary="Consultar educador")
def obtener(educador_id: int, sesion: SesionBD, _admin: SoloAdministrador) -> dict[str, Any]:
    return servicio.obtener(sesion, educador_id)


@router.put("/{educador_id:int}", response_model=EducadorLeer, summary="Actualizar educador")
def actualizar(
    educador_id: int, datos: EducadorActualizar, sesion: SesionBD, _admin: SoloAdministrador
) -> dict[str, Any]:
    return servicio.actualizar(sesion, educador_id, datos)


@router.delete(
    "/{educador_id:int}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desactivar educador (eliminación lógica)",
)
def eliminar(educador_id: int, sesion: SesionBD, _admin: SoloAdministrador) -> None:
    servicio.eliminar(sesion, educador_id)
