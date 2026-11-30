"""Asistencia por sesión de clase [CAR-05].

RN-06: solo el educador asignado al grupo (o el administrador) registra o corrige.
"""

from typing import Any

from sqlalchemy import select
from sqlmodel import Session

from app.errores import ErrorConflicto, ErrorNoEncontrado, ErrorValidacion
from app.modulos.asistencia.esquemas import AsistenciasSesion, SesionCrear
from app.modulos.asistencia.modelos import Asistencia, SesionClase
from app.modulos.estudiantes.modelos import Estudiante
from app.modulos.matriculas.modelos import EstadoMatricula, Matricula
from app.modulos.programas import servicio as programas
from app.modulos.programas.modelos import Periodo
from app.modulos.usuarios.modelos import Usuario


def crear_sesion(
    sesion: Session, usuario: Usuario, grupo_id: int, datos: SesionCrear
) -> SesionClase:
    grupo = programas.obtener_grupo_modelo(sesion, grupo_id)
    programas.verificar_docente_del_grupo(sesion, usuario, grupo)
    periodo = sesion.get(Periodo, grupo.periodo_id)
    if not (periodo.fecha_inicio <= datos.fecha <= periodo.fecha_fin):
        raise ErrorValidacion("La fecha de la sesión está fuera del período del grupo.")
    duplicada = sesion.execute(
        select(SesionClase.id).where(
            SesionClase.grupo_id == grupo_id, SesionClase.fecha == datos.fecha
        )
    ).first()
    if duplicada:
        raise ErrorConflicto(
            "Ya existe una sesión de clase en esa fecha para el grupo.", codigo="sesion_duplicada"
        )
    clase = SesionClase(grupo_id=grupo_id, **datos.model_dump())
    sesion.add(clase)
    sesion.commit()
    return clase


def registrar_asistencias(
    sesion: Session, usuario: Usuario, sesion_id: int, datos: AsistenciasSesion
) -> dict[str, Any]:
    """Crea o corrige (upsert) la asistencia de cada matrícula en la sesión."""
    clase = sesion.get(SesionClase, sesion_id)
    if clase is None:
        raise ErrorNoEncontrado("La sesión de clase no existe.")
    grupo = programas.obtener_grupo_modelo(sesion, clase.grupo_id)
    programas.verificar_docente_del_grupo(sesion, usuario, grupo)

    ids = [r.matricula_id for r in datos.registros]
    if len(ids) != len(set(ids)):
        raise ErrorValidacion("Hay matrículas repetidas en la lista.")
    validas = set(
        sesion.execute(
            select(Matricula.id).where(
                Matricula.id.in_(ids),
                Matricula.grupo_id == grupo.id,
                Matricula.estado != EstadoMatricula.retirada,
            )
        ).scalars()
    )
    invalidas = sorted(set(ids) - validas)
    if invalidas:
        raise ErrorValidacion(
            "Algunas matrículas no pertenecen a este grupo o están retiradas.",
            detalles={"matriculas": invalidas},
        )

    existentes = {
        a.matricula_id: a
        for a in sesion.execute(
            select(Asistencia).where(Asistencia.sesion_id == sesion_id)
        ).scalars()
    }
    for registro in datos.registros:
        if registro.matricula_id in existentes:
            existentes[registro.matricula_id].estado = registro.estado
        else:
            sesion.add(
                Asistencia(
                    sesion_id=sesion_id, matricula_id=registro.matricula_id, estado=registro.estado
                )
            )
    sesion.commit()
    return _describir_sesiones(sesion, [clase])[0]


def _describir_sesiones(sesion: Session, clases: list[SesionClase]) -> list[dict[str, Any]]:
    if not clases:
        return []
    registros: dict[int, list[dict[str, Any]]] = {c.id: [] for c in clases}
    filas = sesion.execute(
        select(Asistencia, Estudiante.nombres, Estudiante.apellidos)
        .join(Matricula, Matricula.id == Asistencia.matricula_id)
        .join(Estudiante, Estudiante.id == Matricula.estudiante_id)
        .where(Asistencia.sesion_id.in_([c.id for c in clases]))
        .order_by(Estudiante.apellidos, Estudiante.nombres)
    ).all()
    for asistencia, nombres, apellidos in filas:
        registros[asistencia.sesion_id].append(
            {
                "matricula_id": asistencia.matricula_id,
                "estudiante": f"{nombres} {apellidos}",
                "estado": asistencia.estado,
            }
        )
    return [
        {
            "id": c.id,
            "grupo_id": c.grupo_id,
            "fecha": c.fecha,
            "tema": c.tema,
            "registros": registros[c.id],
        }
        for c in clases
    ]


def historial_grupo(sesion: Session, usuario: Usuario, grupo_id: int) -> list[dict[str, Any]]:
    """Todas las sesiones del grupo con su asistencia (más recientes primero)."""
    grupo = programas.obtener_grupo_modelo(sesion, grupo_id)
    programas.verificar_docente_del_grupo(sesion, usuario, grupo)
    clases = list(
        sesion.execute(
            select(SesionClase)
            .where(SesionClase.grupo_id == grupo_id)
            .order_by(SesionClase.fecha.desc())
        ).scalars()
    )
    return _describir_sesiones(sesion, clases)
