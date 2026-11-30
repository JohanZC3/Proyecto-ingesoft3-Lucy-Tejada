"""Rutas /biblioteca/actividades [CAR-16, CAR-17]."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, status

from app.comun import Pagina, Paginacion
from app.modulos.biblioteca.actividades import servicio
from app.modulos.biblioteca.actividades.esquemas import (
    ActividadActualizar,
    ActividadCrear,
    ActividadLeer,
    AsistenciaCrear,
    AsistenciaLeer,
    InscripcionCrear,
    Inscrito,
)
from app.modulos.biblioteca.actividades.modelos import EstadoActividad, TipoActividad
from app.seguridad import Bibliotecario, SesionBD

router = APIRouter(prefix="/biblioteca/actividades", tags=["biblioteca"])


@router.get("", response_model=Pagina[ActividadLeer], summary="Listar actividades [CAR-16, CAR-17]")
def listar(
    sesion: SesionBD,
    _usuario: Bibliotecario,
    paginacion: Annotated[Paginacion, Depends()],
    tipo: TipoActividad | None = None,
    estado: EstadoActividad | None = None,
    es_extramuros: bool | None = None,
) -> dict[str, Any]:
    return servicio.listar(
        sesion, paginacion, tipo=tipo, estado=estado, es_extramuros=es_extramuros
    )


@router.post(
    "",
    response_model=ActividadLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Crear actividad [CAR-16, CAR-17]",
)
def crear(datos: ActividadCrear, sesion: SesionBD, _usuario: Bibliotecario) -> dict[str, Any]:
    return servicio.crear(sesion, datos)


@router.get("/{actividad_id:int}", response_model=ActividadLeer, summary="Consultar actividad")
def obtener(actividad_id: int, sesion: SesionBD, _usuario: Bibliotecario) -> dict[str, Any]:
    return servicio.obtener(sesion, actividad_id)


@router.put("/{actividad_id:int}", response_model=ActividadLeer, summary="Actualizar actividad")
def actualizar(
    actividad_id: int, datos: ActividadActualizar, sesion: SesionBD, _usuario: Bibliotecario
) -> dict[str, Any]:
    return servicio.actualizar(sesion, actividad_id, datos)


@router.delete(
    "/{actividad_id:int}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancelar actividad (eliminación lógica)",
)
def cancelar(actividad_id: int, sesion: SesionBD, _usuario: Bibliotecario) -> None:
    servicio.cancelar(sesion, actividad_id)


@router.get(
    "/{actividad_id:int}/inscripciones", response_model=list[Inscrito], summary="Inscritos [CAR-16]"
)
def inscritos(actividad_id: int, sesion: SesionBD, _usuario: Bibliotecario) -> list[dict[str, Any]]:
    return servicio.inscritos(sesion, actividad_id)


@router.post(
    "/{actividad_id:int}/inscripciones",
    status_code=status.HTTP_201_CREATED,
    response_model=list[Inscrito],
    summary="Inscribir lector (RN-15) [CAR-16]",
)
def inscribir(
    actividad_id: int, datos: InscripcionCrear, sesion: SesionBD, _usuario: Bibliotecario
) -> list[dict[str, Any]]:
    """Valida cupo y duplicados. Errores 409: sin_cupo, inscripcion_duplicada, actividad_cerrada."""
    servicio.inscribir(sesion, actividad_id, datos.bib_usuario_id)
    return servicio.inscritos(sesion, actividad_id)


@router.delete(
    "/{actividad_id:int}/inscripciones/{lector_id:int}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancelar inscripción [CAR-16]",
)
def cancelar_inscripcion(
    actividad_id: int, lector_id: int, sesion: SesionBD, _usuario: Bibliotecario
) -> None:
    servicio.cancelar_inscripcion(sesion, actividad_id, lector_id)


@router.post(
    "/{actividad_id:int}/asistencias",
    response_model=AsistenciaLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar asistencia identificada o por conteo [CAR-17]",
)
def registrar_asistencia(
    actividad_id: int, datos: AsistenciaCrear, sesion: SesionBD, _usuario: Bibliotecario
) -> dict[str, Any]:
    return servicio.registrar_asistencia(sesion, actividad_id, datos)


@router.get(
    "/{actividad_id:int}/asistencias",
    response_model=list[AsistenciaLeer],
    summary="Asistencias de la actividad [CAR-17]",
)
def asistencias(
    actividad_id: int, sesion: SesionBD, _usuario: Bibliotecario
) -> list[dict[str, Any]]:
    return servicio.asistencias(sesion, actividad_id)
