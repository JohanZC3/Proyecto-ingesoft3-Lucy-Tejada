"""Rutas de evaluación cualitativa [CAR-06, CAR-04]."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.modulos.evaluaciones import servicio
from app.modulos.evaluaciones.esquemas import EvaluacionCrear, EvaluacionLeer
from app.modulos.evaluaciones.modelos import Evaluacion
from app.modulos.usuarios.modelos import Rol, Usuario
from app.seguridad import SesionBD, UsuarioActual, autorizar

router = APIRouter(prefix="/matriculas/{matricula_id:int}/evaluaciones", tags=["evaluaciones"])

SoloEducador = Annotated[Usuario, Depends(autorizar(Rol.educador))]


@router.post(
    "",
    response_model=EvaluacionLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar evaluación cualitativa [CAR-06]",
)
def crear(
    matricula_id: int, datos: EvaluacionCrear, sesion: SesionBD, usuario: SoloEducador
) -> Evaluacion:
    """Solo el educador del grupo (RN-07). Una evaluación por corte."""
    return servicio.crear(sesion, usuario, matricula_id, datos)


@router.put("", response_model=EvaluacionLeer, summary="Corregir evaluación de un corte [CAR-06]")
def actualizar(
    matricula_id: int, datos: EvaluacionCrear, sesion: SesionBD, usuario: SoloEducador
) -> Evaluacion:
    return servicio.actualizar(sesion, usuario, matricula_id, datos)


@router.get(
    "", response_model=list[EvaluacionLeer], summary="Consultar evaluaciones [CAR-04, CAR-06]"
)
def listar(matricula_id: int, sesion: SesionBD, usuario: UsuarioActual) -> list[Evaluacion]:
    """Educador del grupo, el estudiante dueño de la matrícula o el administrador."""
    return servicio.listar(sesion, usuario, matricula_id)
