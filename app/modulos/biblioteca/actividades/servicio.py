"""Actividades de promoción de lectura, talleres, sala infantil y extensión [CAR-16, CAR-17].

RN-15: la inscripción valida el cupo (si existe) y no duplica; va en transacción exclusiva.
CAR-17: en actividades (sobre todo las extramuros) se registran asistentes identificados
o conteos de público, con observaciones.
"""

from typing import Any

from sqlalchemy import func, select
from sqlmodel import Session

from app.base_datos import transaccion_exclusiva
from app.comun import Paginacion, aplicar_cambios, paginar
from app.errores import ErrorConflicto, ErrorNegocio, ErrorNoEncontrado, ErrorValidacion
from app.modulos.biblioteca.actividades.esquemas import (
    ActividadActualizar,
    ActividadCrear,
    AsistenciaCrear,
)
from app.modulos.biblioteca.actividades.modelos import (
    Actividad,
    AsistenciaActividad,
    EstadoActividad,
    InscripcionActividad,
    TipoActividad,
)
from app.modulos.biblioteca.usuarios_biblioteca.modelos import LectorBiblioteca


def _conteos(sesion: Session, ids: list[int]) -> tuple[dict[int, int], dict[int, int]]:
    if not ids:
        return {}, {}
    inscritos = dict(
        sesion.execute(
            select(InscripcionActividad.actividad_id, func.count())
            .where(InscripcionActividad.actividad_id.in_(ids))
            .group_by(InscripcionActividad.actividad_id)
        ).all()
    )
    asistentes = dict(
        sesion.execute(
            select(AsistenciaActividad.actividad_id, func.sum(AsistenciaActividad.cantidad))
            .where(AsistenciaActividad.actividad_id.in_(ids))
            .group_by(AsistenciaActividad.actividad_id)
        ).all()
    )
    return inscritos, asistentes


def _a_dict(actividad: Actividad, inscritos: int, asistentes: int) -> dict[str, Any]:
    return {
        **actividad.model_dump(),
        "inscritos": inscritos,
        "asistentes": asistentes or 0,
        "cupos_disponibles": None if actividad.cupo is None else max(actividad.cupo - inscritos, 0),
    }


def listar(
    sesion: Session,
    paginacion: Paginacion,
    *,
    tipo: TipoActividad | None = None,
    estado: EstadoActividad | None = None,
    es_extramuros: bool | None = None,
) -> dict[str, Any]:
    consulta = select(Actividad).order_by(Actividad.fecha_inicio.desc())
    if tipo:
        consulta = consulta.where(Actividad.tipo == tipo)
    if estado:
        consulta = consulta.where(Actividad.estado == estado)
    if es_extramuros is not None:
        consulta = consulta.where(Actividad.es_extramuros == es_extramuros)
    pagina = paginar(sesion, consulta, paginacion)
    inscritos, asistentes = _conteos(sesion, [a.id for a in pagina["datos"]])
    pagina["datos"] = [
        _a_dict(a, inscritos.get(a.id, 0), asistentes.get(a.id, 0)) for a in pagina["datos"]
    ]
    return pagina


def obtener_modelo(sesion: Session, actividad_id: int) -> Actividad:
    actividad = sesion.get(Actividad, actividad_id)
    if actividad is None:
        raise ErrorNoEncontrado("La actividad no existe.")
    return actividad


def obtener(sesion: Session, actividad_id: int) -> dict[str, Any]:
    actividad = obtener_modelo(sesion, actividad_id)
    inscritos, asistentes = _conteos(sesion, [actividad_id])
    return _a_dict(actividad, inscritos.get(actividad_id, 0), asistentes.get(actividad_id, 0))


def crear(sesion: Session, datos: ActividadCrear) -> dict[str, Any]:
    actividad = Actividad(**datos.model_dump())
    sesion.add(actividad)
    sesion.commit()
    return obtener(sesion, actividad.id)


def actualizar(sesion: Session, actividad_id: int, datos: ActividadActualizar) -> dict[str, Any]:
    actividad = obtener_modelo(sesion, actividad_id)
    aplicar_cambios(actividad, datos.model_dump(exclude_unset=True))
    if actividad.fecha_fin < actividad.fecha_inicio:
        raise ErrorValidacion("La fecha de fin no puede ser anterior a la de inicio.")
    inscritos = _conteos(sesion, [actividad_id])[0].get(actividad_id, 0)
    if actividad.cupo is not None and actividad.cupo < inscritos:
        raise ErrorValidacion(f"El cupo no puede ser menor que los {inscritos} inscritos.")
    sesion.commit()
    return obtener(sesion, actividad_id)


def cancelar(sesion: Session, actividad_id: int) -> None:
    """Eliminación lógica (RN-18): la actividad queda cancelada."""
    obtener_modelo(sesion, actividad_id).estado = EstadoActividad.cancelada
    sesion.commit()


# ---------------------------------------------------------------- inscripciones (RN-15)


def inscribir(sesion: Session, actividad_id: int, lector_id: int) -> InscripcionActividad:
    with transaccion_exclusiva(sesion):
        actividad = sesion.execute(
            select(Actividad).where(Actividad.id == actividad_id).with_for_update()
        ).scalar_one_or_none()
        if actividad is None:
            raise ErrorNoEncontrado("La actividad no existe.")
        if actividad.estado != EstadoActividad.programada:
            raise ErrorNegocio(
                "Solo se puede inscribir en actividades programadas.", codigo="actividad_cerrada"
            )
        lector = sesion.get(LectorBiblioteca, lector_id)
        if lector is None or not lector.activo:
            raise ErrorNoEncontrado("El lector no existe o está inactivo.")
        duplicada = sesion.execute(
            select(InscripcionActividad.id).where(
                InscripcionActividad.actividad_id == actividad_id,
                InscripcionActividad.bib_usuario_id == lector_id,
            )
        ).first()
        if duplicada:
            raise ErrorConflicto(
                "El lector ya está inscrito en esta actividad.", codigo="inscripcion_duplicada"
            )
        if actividad.cupo is not None:
            inscritos = sesion.execute(
                select(func.count()).where(InscripcionActividad.actividad_id == actividad_id)
            ).scalar_one()
            if inscritos >= actividad.cupo:
                raise ErrorNegocio("La actividad no tiene cupos disponibles.", codigo="sin_cupo")
        inscripcion = InscripcionActividad(actividad_id=actividad_id, bib_usuario_id=lector_id)
        sesion.add(inscripcion)
    return inscripcion


def cancelar_inscripcion(sesion: Session, actividad_id: int, lector_id: int) -> None:
    inscripcion = sesion.execute(
        select(InscripcionActividad).where(
            InscripcionActividad.actividad_id == actividad_id,
            InscripcionActividad.bib_usuario_id == lector_id,
        )
    ).scalar_one_or_none()
    if inscripcion is None:
        raise ErrorNoEncontrado("El lector no está inscrito en esta actividad.")
    sesion.delete(inscripcion)  # queda registro en auditoría (CAR-10)
    sesion.commit()


def inscritos(sesion: Session, actividad_id: int) -> list[dict[str, Any]]:
    obtener_modelo(sesion, actividad_id)
    filas = sesion.execute(
        select(LectorBiblioteca)
        .join(InscripcionActividad, InscripcionActividad.bib_usuario_id == LectorBiblioteca.id)
        .where(InscripcionActividad.actividad_id == actividad_id)
        .order_by(LectorBiblioteca.apellidos, LectorBiblioteca.nombres)
    ).scalars()
    return [
        {
            "bib_usuario_id": lector.id,
            "nombre": f"{lector.nombres} {lector.apellidos}",
            "documento": lector.numero_documento,
            "categoria": lector.categoria,
        }
        for lector in filas
    ]


# ---------------------------------------------------------------- asistencia (CAR-17)


def registrar_asistencia(
    sesion: Session, actividad_id: int, datos: AsistenciaCrear
) -> dict[str, Any]:
    actividad = obtener_modelo(sesion, actividad_id)
    if actividad.estado == EstadoActividad.cancelada:
        raise ErrorNegocio("La actividad fue cancelada.", codigo="actividad_cancelada")
    nombre = None
    if datos.bib_usuario_id is not None:
        lector = sesion.get(LectorBiblioteca, datos.bib_usuario_id)
        if lector is None:
            raise ErrorNoEncontrado("El lector no existe.")
        repetida = sesion.execute(
            select(AsistenciaActividad.id).where(
                AsistenciaActividad.actividad_id == actividad_id,
                AsistenciaActividad.bib_usuario_id == datos.bib_usuario_id,
            )
        ).first()
        if repetida:
            raise ErrorConflicto("Ya se registró la asistencia de este lector.")
        nombre = f"{lector.nombres} {lector.apellidos}"
    asistencia = AsistenciaActividad(actividad_id=actividad_id, **datos.model_dump())
    sesion.add(asistencia)
    sesion.commit()
    return {**asistencia.model_dump(), "nombre": nombre}


def asistencias(sesion: Session, actividad_id: int) -> list[dict[str, Any]]:
    obtener_modelo(sesion, actividad_id)
    filas = sesion.execute(
        select(AsistenciaActividad, LectorBiblioteca.nombres, LectorBiblioteca.apellidos)
        .outerjoin(LectorBiblioteca, LectorBiblioteca.id == AsistenciaActividad.bib_usuario_id)
        .where(AsistenciaActividad.actividad_id == actividad_id)
        .order_by(AsistenciaActividad.id)
    ).all()
    return [{**a.model_dump(), "nombre": f"{n} {ap}" if n else None} for a, n, ap in filas]
