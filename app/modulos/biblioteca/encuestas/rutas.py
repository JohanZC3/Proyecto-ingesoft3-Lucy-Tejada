"""Rutas /biblioteca/encuestas [CAR-19]."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, status

from app.comun import Pagina, Paginacion
from app.limitador import limitador
from app.modulos.biblioteca.encuestas import servicio
from app.modulos.biblioteca.encuestas.esquemas import (
    EncuestaCrear,
    EncuestaDetalle,
    EncuestaLeer,
    EstadoEncuesta,
    RespuestaCrear,
    ResultadosEncuesta,
)
from app.modulos.usuarios.modelos import Rol
from app.seguridad import Bibliotecario, SesionBD, usuario_opcional

router = APIRouter(prefix="/biblioteca/encuestas", tags=["biblioteca"])


@router.get("", response_model=Pagina[EncuestaLeer], summary="Listar encuestas [CAR-19]")
def listar(
    sesion: SesionBD, _usuario: Bibliotecario, paginacion: Annotated[Paginacion, Depends()]
) -> dict[str, Any]:
    return servicio.listar(sesion, paginacion)


@router.post(
    "",
    response_model=EncuestaDetalle,
    status_code=status.HTTP_201_CREATED,
    summary="Crear encuesta con sus preguntas [CAR-19]",
)
def crear(datos: EncuestaCrear, sesion: SesionBD, _usuario: Bibliotecario) -> dict[str, Any]:
    return servicio.crear(sesion, datos)


@router.get(
    "/{encuesta_id:int}",
    response_model=EncuestaDetalle,
    summary="Formulario de la encuesta (público si está activa) [CAR-19]",
)
def formulario(encuesta_id: int, sesion: SesionBD) -> dict[str, Any]:
    """Público para poder responder por enlace (S-6); solo encuestas activas."""
    return servicio.formulario_publico(sesion, encuesta_id)


@router.patch(
    "/{encuesta_id:int}/estado",
    response_model=EncuestaDetalle,
    summary="Abrir o cerrar la encuesta [CAR-19]",
)
def cambiar_estado(
    encuesta_id: int, datos: EstadoEncuesta, sesion: SesionBD, _usuario: Bibliotecario
) -> dict[str, Any]:
    return servicio.cambiar_estado(sesion, encuesta_id, datos.activa)


@router.post(
    "/{encuesta_id:int}/respuestas",
    status_code=status.HTTP_201_CREATED,
    summary="Responder la encuesta (público anónimo o asistido) [CAR-19]",
)
@limitador.limit("20/minute")
def responder(
    request: Request, encuesta_id: int, datos: RespuestaCrear, sesion: SesionBD
) -> dict[str, Any]:
    """Sin sesión: respuesta anónima. Con sesión de bibliotecario: puede asociar al lector."""
    usuario = usuario_opcional(request, sesion)
    asistida = usuario is not None and usuario.rol in (Rol.bibliotecario, Rol.administrador)
    return servicio.responder(sesion, encuesta_id, datos, permitir_lector=asistida)


@router.get(
    "/{encuesta_id:int}/resultados",
    response_model=ResultadosEncuesta,
    summary="Tabulación de resultados (RN-17) [CAR-19]",
)
def resultados(encuesta_id: int, sesion: SesionBD, _usuario: Bibliotecario) -> dict[str, Any]:
    return servicio.resultados(sesion, encuesta_id)
