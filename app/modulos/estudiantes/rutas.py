"""Rutas /estudiantes [CAR-01]. Las de /estudiantes/me/horario y /progreso están en matriculas."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, status

from app.comun import Pagina, Paginacion
from app.modulos.estudiantes import servicio
from app.modulos.estudiantes.esquemas import (
    EstudianteActualizar,
    EstudianteActualizarPropio,
    EstudianteCreado,
    EstudianteCrear,
    EstudianteLeer,
)
from app.modulos.usuarios.modelos import Rol, Usuario
from app.seguridad import SesionBD, SoloAdministrador, autorizar

router = APIRouter(prefix="/estudiantes", tags=["estudiantes"])

SoloEstudiante = Annotated[Usuario, Depends(autorizar(Rol.estudiante))]


# --- Rutas del propio estudiante (van antes que /{id}) ---
@router.get("/me", response_model=EstudianteLeer, summary="Mis datos [CAR-01]")
def mis_datos(sesion: SesionBD, usuario: SoloEstudiante) -> dict[str, Any]:
    return servicio.a_dict(servicio.de_usuario(sesion, usuario), usuario.email)


@router.put(
    "/me", response_model=EstudianteLeer, summary="Actualizar mis datos de contacto [CAR-01]"
)
def actualizar_mis_datos(
    datos: EstudianteActualizarPropio, sesion: SesionBD, usuario: SoloEstudiante
) -> dict[str, Any]:
    """RN-01: solo teléfono, dirección y barrio."""
    return servicio.actualizar_propio(sesion, usuario, datos)


# --- Administración ---
@router.get("", response_model=Pagina[EstudianteLeer], summary="Listar estudiantes [CAR-01]")
def listar(
    sesion: SesionBD,
    _admin: SoloAdministrador,
    paginacion: Annotated[Paginacion, Depends()],
    buscar: Annotated[
        str | None, Query(max_length=100, description="Nombre, documento o correo")
    ] = None,
    activo: bool | None = None,
) -> dict[str, Any]:
    return servicio.listar(sesion, paginacion, buscar, activo)


@router.post(
    "",
    response_model=EstudianteCreado,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar estudiante y generar credenciales [CAR-01, CAR-03]",
)
def crear(datos: EstudianteCrear, sesion: SesionBD, _admin: SoloAdministrador) -> dict[str, Any]:
    """Crea el usuario con clave temporal (RN-02), que se devuelve una única vez."""
    return servicio.crear(sesion, datos)


@router.get("/{estudiante_id:int}", response_model=EstudianteLeer, summary="Consultar estudiante")
def obtener(estudiante_id: int, sesion: SesionBD, _admin: SoloAdministrador) -> dict[str, Any]:
    return servicio.obtener(sesion, estudiante_id)


@router.put(
    "/{estudiante_id:int}", response_model=EstudianteLeer, summary="Actualizar estudiante [CAR-01]"
)
def actualizar(
    estudiante_id: int, datos: EstudianteActualizar, sesion: SesionBD, _admin: SoloAdministrador
) -> dict[str, Any]:
    return servicio.actualizar(sesion, estudiante_id, datos)


@router.delete(
    "/{estudiante_id:int}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desactivar estudiante (eliminación lógica)",
)
def eliminar(estudiante_id: int, sesion: SesionBD, _admin: SoloAdministrador) -> None:
    servicio.eliminar(sesion, estudiante_id)
