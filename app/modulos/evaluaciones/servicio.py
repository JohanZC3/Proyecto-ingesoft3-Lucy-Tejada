"""Evaluación cualitativa del desempeño [CAR-06].

RN-07: nivel + comentario, registrada solo por el educador del grupo.
Una evaluación por matrícula y corte: POST crea, PUT corrige la del mismo corte.
"""

from datetime import date

from sqlalchemy import select
from sqlmodel import Session

from app.errores import ErrorConflicto, ErrorNegocio, ErrorNoAutorizado, ErrorNoEncontrado
from app.modulos.educadores import servicio as educadores
from app.modulos.estudiantes import servicio as estudiantes
from app.modulos.evaluaciones.esquemas import EvaluacionCrear
from app.modulos.evaluaciones.modelos import Evaluacion
from app.modulos.matriculas import servicio as matriculas
from app.modulos.matriculas.modelos import EstadoMatricula, Matricula
from app.modulos.programas import servicio as programas
from app.modulos.usuarios.modelos import Rol, Usuario


def _matricula_del_educador(
    sesion: Session, usuario: Usuario, matricula_id: int
) -> tuple[Matricula, int]:
    """RN-07: devuelve (matricula, educador_id) si el usuario es el educador del grupo."""
    matricula = matriculas.obtener(sesion, matricula_id)
    grupo = programas.obtener_grupo_modelo(sesion, matricula.grupo_id)
    educador = educadores.de_usuario(sesion, usuario) if usuario.rol == Rol.educador else None
    if educador is None or grupo.educador_id != educador.id:
        raise ErrorNoAutorizado("Solo el educador del grupo puede registrar evaluaciones.")
    if matricula.estado == EstadoMatricula.retirada:
        raise ErrorNegocio(
            "No se puede evaluar una matrícula retirada.", codigo="matricula_retirada"
        )
    return matricula, educador.id


def _buscar(sesion: Session, matricula_id: int, corte: str) -> Evaluacion | None:
    return sesion.execute(
        select(Evaluacion).where(Evaluacion.matricula_id == matricula_id, Evaluacion.corte == corte)
    ).scalar_one_or_none()


def crear(
    sesion: Session, usuario: Usuario, matricula_id: int, datos: EvaluacionCrear
) -> Evaluacion:
    matricula, educador_id = _matricula_del_educador(sesion, usuario, matricula_id)
    if _buscar(sesion, matricula.id, datos.corte):
        raise ErrorConflicto(
            f"Ya existe una evaluación para '{datos.corte}'. Use PUT para corregirla.",
            codigo="evaluacion_duplicada",
        )
    evaluacion = Evaluacion(
        matricula_id=matricula.id, educador_id=educador_id, **datos.model_dump()
    )
    sesion.add(evaluacion)
    sesion.commit()
    return evaluacion


def actualizar(
    sesion: Session, usuario: Usuario, matricula_id: int, datos: EvaluacionCrear
) -> Evaluacion:
    matricula, educador_id = _matricula_del_educador(sesion, usuario, matricula_id)
    evaluacion = _buscar(sesion, matricula.id, datos.corte)
    if evaluacion is None:
        raise ErrorNoEncontrado(f"No hay evaluación registrada para '{datos.corte}'.")
    evaluacion.nivel_desempeno = datos.nivel_desempeno
    evaluacion.comentario = datos.comentario
    evaluacion.educador_id = educador_id
    evaluacion.fecha = date.today()
    sesion.commit()
    return evaluacion


def listar(sesion: Session, usuario: Usuario, matricula_id: int) -> list[Evaluacion]:
    """Educador del grupo, el estudiante dueño de la matrícula o el administrador."""
    matricula = matriculas.obtener(sesion, matricula_id)
    if usuario.rol == Rol.estudiante:
        if estudiantes.de_usuario(sesion, usuario).id != matricula.estudiante_id:
            raise ErrorNoAutorizado("Solo puede consultar sus propias evaluaciones.")
    else:
        grupo = programas.obtener_grupo_modelo(sesion, matricula.grupo_id)
        programas.verificar_docente_del_grupo(sesion, usuario, grupo)
    return list(
        sesion.execute(
            select(Evaluacion)
            .where(Evaluacion.matricula_id == matricula_id)
            .order_by(Evaluacion.fecha)
        ).scalars()
    )
