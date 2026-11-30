"""Rutas /biblioteca/usuarios (lectores) y atenciones en sala [CAR-13]."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, status

from app.comun import Pagina, Paginacion
from app.modulos.biblioteca.usuarios_biblioteca import servicio
from app.modulos.biblioteca.usuarios_biblioteca.esquemas import (
    AtencionCrear,
    AtencionLeer,
    LectorActualizar,
    LectorCrear,
    LectorLeer,
)
from app.modulos.biblioteca.usuarios_biblioteca.modelos import AtencionSala, CategoriaLector
from app.seguridad import Bibliotecario, SesionBD

router = APIRouter(prefix="/biblioteca/usuarios", tags=["biblioteca"])


@router.get("", response_model=Pagina[LectorLeer], summary="Listar lectores [CAR-13]")
def listar(
    sesion: SesionBD,
    _usuario: Bibliotecario,
    paginacion: Annotated[Paginacion, Depends()],
    buscar: Annotated[str | None, Query(max_length=100)] = None,
    categoria: CategoriaLector | None = None,
    atencion_especial: bool | None = None,
    activo: bool | None = None,
) -> dict[str, Any]:
    return servicio.listar(sesion, paginacion, buscar, categoria, atencion_especial, activo)


@router.post(
    "",
    response_model=LectorLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar lector [CAR-13]",
)
def crear(datos: LectorCrear, sesion: SesionBD, _usuario: Bibliotecario) -> dict[str, Any]:
    """Documento único y categoría calculada por la edad (RN-11). Registra el consentimiento."""
    return servicio.crear(sesion, datos)


@router.get("/{lector_id:int}", response_model=LectorLeer, summary="Consultar lector")
def obtener(lector_id: int, sesion: SesionBD, _usuario: Bibliotecario) -> dict[str, Any]:
    return servicio.a_dict(sesion, servicio.obtener_modelo(sesion, lector_id))


@router.put("/{lector_id:int}", response_model=LectorLeer, summary="Actualizar lector [CAR-13]")
def actualizar(
    lector_id: int, datos: LectorActualizar, sesion: SesionBD, _usuario: Bibliotecario
) -> dict[str, Any]:
    return servicio.actualizar(sesion, lector_id, datos)


@router.delete(
    "/{lector_id:int}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desactivar lector (eliminación lógica)",
)
def eliminar(lector_id: int, sesion: SesionBD, _usuario: Bibliotecario) -> None:
    servicio.eliminar(sesion, lector_id)


@router.post(
    "/{lector_id:int}/atenciones-sala",
    response_model=AtencionLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar atención en la sala Conectando Sentidos [CAR-13]",
)
def registrar_atencion(
    lector_id: int, datos: AtencionCrear, sesion: SesionBD, usuario: Bibliotecario
) -> AtencionSala:
    return servicio.registrar_atencion(sesion, usuario, lector_id, datos)


@router.get(
    "/{lector_id:int}/atenciones-sala",
    response_model=list[AtencionLeer],
    summary="Atenciones en sala del lector [CAR-13]",
)
def atenciones(lector_id: int, sesion: SesionBD, _usuario: Bibliotecario) -> list[AtencionSala]:
    return servicio.atenciones(sesion, lector_id)
