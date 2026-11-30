"""Rutas de matrícula [CAR-02] y del portal del estudiante [CAR-04]."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, status

from app.modulos.matriculas import servicio
from app.modulos.matriculas.esquemas import (
    FranjaHorario,
    InscritoGrupo,
    MatriculaCrear,
    MatriculaLeer,
    MiMatricula,
    ProgresoMatricula,
    RetiroMatricula,
)
from app.modulos.usuarios.modelos import Rol, Usuario
from app.seguridad import SesionBD, autorizar

router = APIRouter(tags=["matriculas"])

EstudianteOAdmin = Annotated[Usuario, Depends(autorizar(Rol.estudiante))]
SoloEstudiante = Annotated[Usuario, Depends(autorizar(Rol.estudiante))]
EducadorOAdmin = Annotated[Usuario, Depends(autorizar(Rol.educador))]


@router.post(
    "/matriculas",
    response_model=MatriculaLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Inscribirse en un grupo [CAR-02]",
)
def inscribir(datos: MatriculaCrear, sesion: SesionBD, usuario: EstudianteOAdmin) -> dict[str, Any]:
    """Valida grupo abierto, período activo, cupo (RN-04), duplicado y cruce de horario (RN-05).

    Errores 409 con `codigo`: grupo_cerrado, periodo_inactivo, sin_cupo,
    matricula_duplicada, horario_solapado.
    """
    matricula = servicio.inscribir_como(sesion, usuario, datos.grupo_id, datos.estudiante_id)
    return servicio.matricula_a_dict(matricula)


@router.patch(
    "/matriculas/{matricula_id:int}/retiro",
    response_model=MatriculaLeer,
    summary="Retirarse de un grupo [CAR-02]",
)
def retirar(
    matricula_id: int, datos: RetiroMatricula, sesion: SesionBD, usuario: EstudianteOAdmin
) -> dict[str, Any]:
    return servicio.matricula_a_dict(servicio.retirar(sesion, usuario, matricula_id, datos.motivo))


@router.get("/matriculas/me", response_model=list[MiMatricula], summary="Mis matrículas [CAR-04]")
def mis_matriculas(sesion: SesionBD, usuario: SoloEstudiante) -> list[dict[str, Any]]:
    return servicio.mis_matriculas(sesion, usuario)


@router.get(
    "/estudiantes/me/horario",
    response_model=list[FranjaHorario],
    summary="Mi horario semanal [CAR-04]",
)
def mi_horario(sesion: SesionBD, usuario: SoloEstudiante) -> list[dict[str, Any]]:
    return servicio.mi_horario(sesion, usuario)


@router.get(
    "/estudiantes/me/progreso",
    response_model=list[ProgresoMatricula],
    summary="Mi progreso: asistencia y evaluaciones [CAR-04]",
)
def mi_progreso(sesion: SesionBD, usuario: SoloEstudiante) -> list[dict[str, Any]]:
    return servicio.mi_progreso(sesion, usuario)


@router.get(
    "/grupos/{grupo_id:int}/estudiantes",
    response_model=list[InscritoGrupo],
    summary="Estudiantes inscritos en el grupo [CAR-05, CAR-06]",
)
def estudiantes_del_grupo(
    grupo_id: int,
    sesion: SesionBD,
    usuario: EducadorOAdmin,
    incluir_retirados: bool = False,
) -> list[dict[str, Any]]:
    """Solo el educador asignado al grupo o el administrador."""
    return servicio.estudiantes_del_grupo(sesion, usuario, grupo_id, incluir_retirados)
