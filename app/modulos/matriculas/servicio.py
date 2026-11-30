"""Inscripción, retiro y portal del estudiante [CAR-02, CAR-04].

RN-04: solo grupo abierto + período activo + cupo disponible, dentro de una
       transacción exclusiva para que dos inscripciones simultáneas no superen el cupo.
RN-05: sin horarios solapados con otros grupos activos del mismo período.
"""

from typing import Any

from sqlalchemy import func, select
from sqlmodel import Session

from app.base_datos import ahora, transaccion_exclusiva
from app.errores import ErrorConflicto, ErrorNegocio, ErrorNoAutorizado, ErrorNoEncontrado
from app.modulos.asistencia.modelos import Asistencia, EstadoAsistencia, SesionClase
from app.modulos.estudiantes import servicio as estudiantes
from app.modulos.estudiantes.modelos import Estudiante
from app.modulos.evaluaciones.modelos import Evaluacion
from app.modulos.matriculas.modelos import EstadoMatricula, Matricula
from app.modulos.matriculas.reglas import hay_cupo, hay_solapamiento
from app.modulos.programas import servicio as programas
from app.modulos.programas.modelos import EstadoGrupo, Grupo, HorarioGrupo, Periodo
from app.modulos.usuarios.modelos import Rol, Usuario


def _horarios(sesion: Session, ids_grupos: list[int]) -> list[HorarioGrupo]:
    if not ids_grupos:
        return []
    return list(
        sesion.execute(select(HorarioGrupo).where(HorarioGrupo.grupo_id.in_(ids_grupos))).scalars()
    )


def inscribir(sesion: Session, estudiante_id: int, grupo_id: int) -> Matricula:
    """Inscribe al estudiante en el grupo aplicando RN-04 y RN-05 de forma atómica."""
    with transaccion_exclusiva(sesion):
        # with_for_update(): bloqueo de fila en PostgreSQL; en SQLite lo cubre BEGIN IMMEDIATE.
        grupo = sesion.execute(
            select(Grupo).where(Grupo.id == grupo_id).with_for_update()
        ).scalar_one_or_none()
        if grupo is None or not grupo.activo:
            raise ErrorNoEncontrado("El grupo no existe.")
        estudiante = sesion.get(Estudiante, estudiante_id)
        if estudiante is None or not estudiante.activo:
            raise ErrorNoEncontrado("El estudiante no existe o está inactivo.")

        if grupo.estado != EstadoGrupo.abierto:
            raise ErrorNegocio("El grupo no está abierto a inscripciones.", codigo="grupo_cerrado")
        periodo = sesion.get(Periodo, grupo.periodo_id)
        if not periodo.activo:
            raise ErrorNegocio("El período del grupo no está activo.", codigo="periodo_inactivo")

        existente = sesion.execute(
            select(Matricula).where(
                Matricula.estudiante_id == estudiante_id, Matricula.grupo_id == grupo_id
            )
        ).scalar_one_or_none()
        if existente and existente.estado != EstadoMatricula.retirada:
            raise ErrorConflicto(
                "El estudiante ya está inscrito en este grupo.", codigo="matricula_duplicada"
            )

        if not hay_cupo(programas.contar_activas(sesion, grupo_id), grupo.cupo_maximo):
            raise ErrorNegocio("El grupo no tiene cupos disponibles.", codigo="sin_cupo")

        # RN-05: otros grupos activos del estudiante en el mismo período
        otros_grupos = list(
            sesion.execute(
                select(Matricula.grupo_id)
                .join(Grupo, Grupo.id == Matricula.grupo_id)
                .where(
                    Matricula.estudiante_id == estudiante_id,
                    Matricula.estado == EstadoMatricula.activa,
                    Grupo.periodo_id == grupo.periodo_id,
                    Grupo.id != grupo_id,
                )
            ).scalars()
        )
        if hay_solapamiento(_horarios(sesion, [grupo_id]), _horarios(sesion, otros_grupos)):
            raise ErrorNegocio(
                "El horario de este grupo se cruza con otro grupo en el que está inscrito.",
                codigo="horario_solapado",
            )

        if existente:  # se reinscribe después de un retiro
            existente.estado = EstadoMatricula.activa
            existente.fecha_matricula = ahora()
            existente.fecha_retiro = None
            existente.motivo_retiro = None
            matricula = existente
        else:
            matricula = Matricula(estudiante_id=estudiante_id, grupo_id=grupo_id)
            sesion.add(matricula)
    return matricula


def inscribir_como(
    sesion: Session, usuario: Usuario, grupo_id: int, estudiante_id: int | None
) -> Matricula:
    """El estudiante solo se inscribe a sí mismo; el administrador indica el estudiante."""
    if usuario.rol == Rol.administrador:
        if estudiante_id is None:
            raise ErrorNegocio("Indique el estudiante a inscribir.", codigo="estudiante_requerido")
        return inscribir(sesion, estudiante_id, grupo_id)
    propio = estudiantes.de_usuario(sesion, usuario)
    if estudiante_id is not None and estudiante_id != propio.id:
        raise ErrorNoAutorizado("Solo puede inscribirse a sí mismo.")
    return inscribir(sesion, propio.id, grupo_id)


def obtener(sesion: Session, matricula_id: int) -> Matricula:
    matricula = sesion.get(Matricula, matricula_id)
    if matricula is None:
        raise ErrorNoEncontrado("La matrícula no existe.")
    return matricula


def retirar(sesion: Session, usuario: Usuario, matricula_id: int, motivo: str) -> Matricula:
    matricula = obtener(sesion, matricula_id)
    es_propia = usuario.rol == Rol.administrador or (
        matricula.estudiante_id == estudiantes.de_usuario(sesion, usuario).id
    )
    if not es_propia:
        raise ErrorNoAutorizado("Solo puede retirar sus propias matrículas.")
    if matricula.estado != EstadoMatricula.activa:
        raise ErrorNegocio(
            "Solo se pueden retirar matrículas activas.", codigo="matricula_no_activa"
        )
    matricula.estado = EstadoMatricula.retirada
    matricula.fecha_retiro = ahora()
    matricula.motivo_retiro = motivo
    sesion.commit()
    return matricula


def matricula_a_dict(m: Matricula) -> dict[str, Any]:
    return m.model_dump(
        include={
            "id",
            "estudiante_id",
            "grupo_id",
            "estado",
            "fecha_matricula",
            "fecha_retiro",
            "motivo_retiro",
        }
    )


# ---------------------------------------------------------------- portal del estudiante


def _matriculas_de(sesion: Session, estudiante_id: int, solo_activas: bool) -> list[Matricula]:
    consulta = select(Matricula).where(Matricula.estudiante_id == estudiante_id)
    if solo_activas:
        consulta = consulta.where(Matricula.estado == EstadoMatricula.activa)
    return list(sesion.execute(consulta.order_by(Matricula.fecha_matricula.desc())).scalars())


def mis_matriculas(sesion: Session, usuario: Usuario) -> list[dict[str, Any]]:
    """CAR-04: matrícula, docente, grupo, salón y horario."""
    estudiante = estudiantes.de_usuario(sesion, usuario)
    matriculas = _matriculas_de(sesion, estudiante.id, solo_activas=False)
    grupos = {
        g["id"]: g
        for g in programas.describir_grupos(
            sesion, [sesion.get(Grupo, m.grupo_id) for m in matriculas]
        )
    }
    return [{**matricula_a_dict(m), "grupo": grupos[m.grupo_id]} for m in matriculas]


def mi_horario(sesion: Session, usuario: Usuario) -> list[dict[str, Any]]:
    """CAR-04: franjas semanales de los grupos con matrícula activa, ordenadas."""
    estudiante = estudiantes.de_usuario(sesion, usuario)
    matriculas = _matriculas_de(sesion, estudiante.id, solo_activas=True)
    grupos = programas.describir_grupos(sesion, [sesion.get(Grupo, m.grupo_id) for m in matriculas])
    franjas = [
        {
            "dia_semana": h.dia_semana,
            "hora_inicio": h.hora_inicio,
            "hora_fin": h.hora_fin,
            "grupo_id": g["id"],
            "grupo": g["nombre"],
            "programa": g["programa"],
            "salon": g["salon"],
            "educador": g["educador"],
        }
        for g in grupos
        for h in g["horarios"]
    ]
    return sorted(franjas, key=lambda f: (f["dia_semana"], f["hora_inicio"]))


def resumen_asistencia(sesion: Session, matricula_id: int) -> dict[str, Any]:
    conteos = dict(
        sesion.execute(
            select(Asistencia.estado, func.count())
            .where(Asistencia.matricula_id == matricula_id)
            .group_by(Asistencia.estado)
        ).all()
    )
    presente = conteos.get(EstadoAsistencia.presente, 0)
    ausente = conteos.get(EstadoAsistencia.ausente, 0)
    excusa = conteos.get(EstadoAsistencia.excusa, 0)
    total = presente + ausente + excusa
    return {
        "sesiones": total,
        "presente": presente,
        "ausente": ausente,
        "excusa": excusa,
        "porcentaje_asistencia": round(presente * 100 / total, 1) if total else 0.0,
    }


def mi_progreso(sesion: Session, usuario: Usuario) -> list[dict[str, Any]]:
    """CAR-04: asistencia (% e historial) y evaluaciones cualitativas por matrícula."""
    estudiante = estudiantes.de_usuario(sesion, usuario)
    matriculas = _matriculas_de(sesion, estudiante.id, solo_activas=False)
    grupos = {
        g["id"]: g
        for g in programas.describir_grupos(
            sesion, [sesion.get(Grupo, m.grupo_id) for m in matriculas]
        )
    }
    resultado = []
    for m in matriculas:
        g = grupos[m.grupo_id]
        historial = sesion.execute(
            select(SesionClase.fecha, Asistencia.estado)
            .join(SesionClase, SesionClase.id == Asistencia.sesion_id)
            .where(Asistencia.matricula_id == m.id)
            .order_by(SesionClase.fecha)
        ).all()
        evaluaciones = sesion.execute(
            select(Evaluacion).where(Evaluacion.matricula_id == m.id).order_by(Evaluacion.fecha)
        ).scalars()
        resultado.append(
            {
                "matricula_id": m.id,
                "estado": m.estado,
                "grupo_id": g["id"],
                "grupo": g["nombre"],
                "programa": g["programa"],
                "periodo": g["periodo"],
                "educador": g["educador"],
                "asistencia": resumen_asistencia(sesion, m.id),
                "historial_asistencia": [{"fecha": f, "estado": e} for f, e in historial],
                "evaluaciones": [e.model_dump() for e in evaluaciones],
            }
        )
    return resultado


# ---------------------------------------------------------------- inscritos de un grupo


def estudiantes_del_grupo(
    sesion: Session, usuario: Usuario, grupo_id: int, incluir_retirados: bool = False
) -> list[dict[str, Any]]:
    """Inscritos del grupo con su % de asistencia. Solo el educador del grupo o el admin."""
    grupo = programas.obtener_grupo_modelo(sesion, grupo_id)
    programas.verificar_docente_del_grupo(sesion, usuario, grupo)
    consulta = (
        select(Matricula, Estudiante)
        .join(Estudiante, Estudiante.id == Matricula.estudiante_id)
        .where(Matricula.grupo_id == grupo_id)
        .order_by(Estudiante.apellidos, Estudiante.nombres)
    )
    if not incluir_retirados:
        consulta = consulta.where(Matricula.estado != EstadoMatricula.retirada)
    return [
        {
            "matricula_id": m.id,
            "estudiante_id": e.id,
            "nombres": e.nombres,
            "apellidos": e.apellidos,
            "numero_documento": e.numero_documento,
            "estado": m.estado,
            "asistencia": resumen_asistencia(sesion, m.id),
        }
        for m, e in sesion.execute(consulta).all()
    ]
