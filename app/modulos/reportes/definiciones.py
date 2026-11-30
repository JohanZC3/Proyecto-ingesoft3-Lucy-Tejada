"""Definición de los reportes administrativos [CAR-07].

Cada reporte declara sus columnas y una función que arma la consulta SQL con los
filtros. Las agregaciones (conteos, sumas) se hacen en la BD (CAR-11); en Python
solo se calculan porcentajes sobre las filas ya agregadas.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Select, and_, case, func, literal, select

from app.modulos.asistencia.modelos import Asistencia, EstadoAsistencia
from app.modulos.educadores.modelos import Educador
from app.modulos.estudiantes.modelos import Estudiante
from app.modulos.evaluaciones.modelos import Evaluacion
from app.modulos.matriculas.modelos import EstadoMatricula, Matricula
from app.modulos.programas.modelos import Grupo, Periodo, Programa


@dataclass
class Filtros:
    periodo_id: int | None = None
    programa_id: int | None = None
    grupo_id: int | None = None
    educador_id: int | None = None
    estado: str | None = None


@dataclass
class Columna:
    clave: str
    titulo: str
    tipo: str = "texto"  # texto | numero | porcentaje | fecha


@dataclass
class Reporte:
    titulo: str
    descripcion: str
    columnas: list[Columna]
    consulta: Callable[[Filtros], Select]
    filtros_admitidos: tuple[str, ...]
    estados: tuple[str, ...] = ()
    calcular: Callable[[dict[str, Any]], dict[str, Any]] | None = None
    resumen: Callable[[list[dict[str, Any]]], dict[str, Any]] | None = None


def porcentaje(parte: int | None, total: int | None) -> float:
    return round((parte or 0) * 100 / total, 1) if total else 0.0


def _contar(condicion: Any) -> Any:
    return func.coalesce(func.sum(case((condicion, 1), else_=0)), 0)


NOMBRE_ESTUDIANTE = (Estudiante.apellidos + literal(", ") + Estudiante.nombres).label("estudiante")
NOMBRE_EDUCADOR = (Educador.nombres + literal(" ") + Educador.apellidos).label("educador")


def _base_matriculas(*columnas: Any) -> Select:
    return (
        select(*columnas)
        .select_from(Matricula)
        .join(Estudiante, Estudiante.id == Matricula.estudiante_id)
        .join(Grupo, Grupo.id == Matricula.grupo_id)
        .join(Programa, Programa.id == Grupo.programa_id)
        .join(Periodo, Periodo.id == Grupo.periodo_id)
        .outerjoin(Educador, Educador.id == Grupo.educador_id)
    )


def _filtrar_grupo(consulta: Select, f: Filtros) -> Select:
    if f.periodo_id:
        consulta = consulta.where(Grupo.periodo_id == f.periodo_id)
    if f.programa_id:
        consulta = consulta.where(Grupo.programa_id == f.programa_id)
    if f.grupo_id:
        consulta = consulta.where(Grupo.id == f.grupo_id)
    if f.educador_id:
        consulta = consulta.where(Grupo.educador_id == f.educador_id)
    return consulta


# ---------------------------------------------------------------- 1. matriculados


def _matriculados(f: Filtros) -> Select:
    consulta = _base_matriculas(
        Estudiante.numero_documento.label("documento"),
        NOMBRE_ESTUDIANTE,
        Estudiante.municipio.label("municipio"),
        Estudiante.comuna.label("comuna"),
        Programa.nombre.label("programa"),
        Grupo.nombre.label("grupo"),
        Periodo.nombre.label("periodo"),
        NOMBRE_EDUCADOR,
        Matricula.estado.label("estado"),
        Matricula.fecha_matricula.label("fecha_matricula"),
    ).order_by(Programa.nombre, Grupo.nombre, Estudiante.apellidos, Estudiante.nombres)
    consulta = _filtrar_grupo(consulta, f)
    if f.estado:
        consulta = consulta.where(Matricula.estado == f.estado)
    return consulta


# ---------------------------------------------------------------- 2. asistencia


def _asistencia(f: Filtros) -> Select:
    consulta = (
        _base_matriculas(
            Estudiante.numero_documento.label("documento"),
            NOMBRE_ESTUDIANTE,
            Programa.nombre.label("programa"),
            Grupo.nombre.label("grupo"),
            Periodo.nombre.label("periodo"),
            Matricula.estado.label("estado"),
            func.count(Asistencia.id).label("sesiones"),
            _contar(Asistencia.estado == EstadoAsistencia.presente).label("presente"),
            _contar(Asistencia.estado == EstadoAsistencia.ausente).label("ausente"),
            _contar(Asistencia.estado == EstadoAsistencia.excusa).label("excusa"),
        )
        .outerjoin(Asistencia, Asistencia.matricula_id == Matricula.id)
        .group_by(
            Matricula.id,
            Estudiante.numero_documento,
            Estudiante.apellidos,
            Estudiante.nombres,
            Programa.nombre,
            Grupo.nombre,
            Periodo.nombre,
            Matricula.estado,
        )
        .order_by(Programa.nombre, Grupo.nombre, Estudiante.apellidos, Estudiante.nombres)
    )
    consulta = _filtrar_grupo(consulta, f)
    if f.estado:
        consulta = consulta.where(Matricula.estado == f.estado)
    return consulta


def _calcular_asistencia(fila: dict[str, Any]) -> dict[str, Any]:
    fila["porcentaje"] = porcentaje(fila["presente"], fila["sesiones"])
    return fila


def _resumen_asistencia(filas: list[dict[str, Any]]) -> dict[str, Any]:
    sesiones = sum(f["sesiones"] for f in filas)
    presentes = sum(f["presente"] for f in filas)
    return {"registros_asistencia": sesiones, "porcentaje_global": porcentaje(presentes, sesiones)}


# ---------------------------------------------------------------- 3. evaluaciones


def _evaluaciones(f: Filtros) -> Select:
    consulta = (
        select(
            Estudiante.numero_documento.label("documento"),
            NOMBRE_ESTUDIANTE,
            Programa.nombre.label("programa"),
            Grupo.nombre.label("grupo"),
            Periodo.nombre.label("periodo"),
            Evaluacion.corte.label("corte"),
            Evaluacion.nivel_desempeno.label("nivel"),
            Evaluacion.comentario.label("comentario"),
            Evaluacion.fecha.label("fecha"),
            NOMBRE_EDUCADOR,
        )
        .select_from(Evaluacion)
        .join(Matricula, Matricula.id == Evaluacion.matricula_id)
        .join(Estudiante, Estudiante.id == Matricula.estudiante_id)
        .join(Grupo, Grupo.id == Matricula.grupo_id)
        .join(Programa, Programa.id == Grupo.programa_id)
        .join(Periodo, Periodo.id == Grupo.periodo_id)
        .outerjoin(Educador, Educador.id == Evaluacion.educador_id)
        .order_by(Programa.nombre, Grupo.nombre, Estudiante.apellidos, Evaluacion.corte)
    )
    consulta = _filtrar_grupo(consulta, f)
    if f.estado:  # aquí el "estado" filtra por nivel de desempeño
        consulta = consulta.where(Evaluacion.nivel_desempeno == f.estado)
    return consulta


def _resumen_evaluaciones(filas: list[dict[str, Any]]) -> dict[str, Any]:
    conteo: dict[str, int] = {}
    for f in filas:
        conteo[str(f["nivel"])] = conteo.get(str(f["nivel"]), 0) + 1
    return {
        "total_evaluaciones": len(filas),
        **{f"nivel_{k}": v for k, v in sorted(conteo.items())},
    }


# ---------------------------------------------------------------- 4. ocupación de cupos


def _ocupacion(f: Filtros) -> Select:
    inscritos = func.count(Matricula.id)
    consulta = (
        select(
            Programa.nombre.label("programa"),
            Grupo.nombre.label("grupo"),
            Periodo.nombre.label("periodo"),
            NOMBRE_EDUCADOR,
            Grupo.salon.label("salon"),
            Grupo.estado.label("estado"),
            Grupo.cupo_maximo.label("cupo_maximo"),
            inscritos.label("inscritos"),
        )
        .select_from(Grupo)
        .join(Programa, Programa.id == Grupo.programa_id)
        .join(Periodo, Periodo.id == Grupo.periodo_id)
        .outerjoin(Educador, Educador.id == Grupo.educador_id)
        .outerjoin(
            Matricula,
            and_(Matricula.grupo_id == Grupo.id, Matricula.estado == EstadoMatricula.activa),
        )
        .where(Grupo.activo.is_(True))
        .group_by(
            Grupo.id,
            Programa.nombre,
            Grupo.nombre,
            Periodo.nombre,
            Educador.nombres,
            Educador.apellidos,
            Grupo.salon,
            Grupo.estado,
            Grupo.cupo_maximo,
        )
        .order_by(Programa.nombre, Grupo.nombre)
    )
    consulta = _filtrar_grupo(consulta, f)
    if f.estado:
        consulta = consulta.where(Grupo.estado == f.estado)
    return consulta


def _calcular_ocupacion(fila: dict[str, Any]) -> dict[str, Any]:
    fila["disponibles"] = max(fila["cupo_maximo"] - fila["inscritos"], 0)
    fila["porcentaje"] = porcentaje(fila["inscritos"], fila["cupo_maximo"])
    return fila


def _resumen_ocupacion(filas: list[dict[str, Any]]) -> dict[str, Any]:
    cupos = sum(f["cupo_maximo"] for f in filas)
    inscritos = sum(f["inscritos"] for f in filas)
    return {
        "cupos": cupos,
        "inscritos": inscritos,
        "porcentaje_global": porcentaje(inscritos, cupos),
    }


# ---------------------------------------------------------------- 5. deserción (RN-08)


def _desercion(f: Filtros) -> Select:
    consulta = (
        select(
            Periodo.nombre.label("periodo"),
            Programa.nombre.label("programa"),
            func.count(Matricula.id).label("matriculas"),
            _contar(Matricula.estado == EstadoMatricula.retirada).label("retiradas"),
        )
        .select_from(Matricula)
        .join(Grupo, Grupo.id == Matricula.grupo_id)
        .join(Programa, Programa.id == Grupo.programa_id)
        .join(Periodo, Periodo.id == Grupo.periodo_id)
        .group_by(Periodo.id, Periodo.nombre, Periodo.fecha_inicio, Programa.nombre)
        .order_by(Periodo.fecha_inicio.desc(), Programa.nombre)
    )
    return _filtrar_grupo(consulta, f)


def _calcular_desercion(fila: dict[str, Any]) -> dict[str, Any]:
    fila["tasa"] = porcentaje(fila["retiradas"], fila["matriculas"])
    return fila


def _resumen_desercion(filas: list[dict[str, Any]]) -> dict[str, Any]:
    """RN-08: deserción global = retiradas / total de matrículas (de los filtros aplicados)."""
    total = sum(f["matriculas"] for f in filas)
    retiradas = sum(f["retiradas"] for f in filas)
    return {
        "matriculas": total,
        "retiradas": retiradas,
        "tasa_global": porcentaje(retiradas, total),
    }


# ---------------------------------------------------------------- catálogo

FILTROS_GRUPO = ("periodo_id", "programa_id", "grupo_id", "educador_id")

REPORTES: dict[str, Reporte] = {
    "matriculados": Reporte(
        titulo="Estudiantes matriculados",
        descripcion="Listado de matrículas con estudiante, programa, grupo, docente y estado.",
        columnas=[
            Columna("documento", "Documento"),
            Columna("estudiante", "Estudiante"),
            Columna("municipio", "Municipio"),
            Columna("comuna", "Comuna"),
            Columna("programa", "Programa"),
            Columna("grupo", "Grupo"),
            Columna("periodo", "Período"),
            Columna("educador", "Docente"),
            Columna("estado", "Estado"),
            Columna("fecha_matricula", "Fecha de matrícula", "fecha"),
        ],
        consulta=_matriculados,
        filtros_admitidos=(*FILTROS_GRUPO, "estado"),
        estados=tuple(e.value for e in EstadoMatricula),
        resumen=lambda filas: {"matriculas": len(filas)},
    ),
    "asistencia": Reporte(
        titulo="Asistencia por estudiante y grupo",
        descripcion="Sesiones, presentes, ausencias, excusas y porcentaje de asistencia.",
        columnas=[
            Columna("documento", "Documento"),
            Columna("estudiante", "Estudiante"),
            Columna("programa", "Programa"),
            Columna("grupo", "Grupo"),
            Columna("periodo", "Período"),
            Columna("estado", "Estado matrícula"),
            Columna("sesiones", "Sesiones", "numero"),
            Columna("presente", "Presente", "numero"),
            Columna("ausente", "Ausente", "numero"),
            Columna("excusa", "Excusa", "numero"),
            Columna("porcentaje", "% asistencia", "porcentaje"),
        ],
        consulta=_asistencia,
        filtros_admitidos=(*FILTROS_GRUPO, "estado"),
        estados=tuple(e.value for e in EstadoMatricula),
        calcular=_calcular_asistencia,
        resumen=_resumen_asistencia,
    ),
    "evaluaciones": Reporte(
        titulo="Evaluaciones cualitativas",
        descripcion="Nivel de desempeño y comentario por estudiante, grupo y corte.",
        columnas=[
            Columna("documento", "Documento"),
            Columna("estudiante", "Estudiante"),
            Columna("programa", "Programa"),
            Columna("grupo", "Grupo"),
            Columna("periodo", "Período"),
            Columna("corte", "Corte"),
            Columna("nivel", "Nivel"),
            Columna("comentario", "Comentario"),
            Columna("fecha", "Fecha", "fecha"),
            Columna("educador", "Docente"),
        ],
        consulta=_evaluaciones,
        filtros_admitidos=(*FILTROS_GRUPO, "estado"),
        estados=("inicial", "en_proceso", "logrado", "destacado"),
        resumen=_resumen_evaluaciones,
    ),
    "ocupacion": Reporte(
        titulo="Ocupación de cupos por grupo",
        descripcion="Cupo máximo, inscritos activos, cupos disponibles y porcentaje de ocupación.",
        columnas=[
            Columna("programa", "Programa"),
            Columna("grupo", "Grupo"),
            Columna("periodo", "Período"),
            Columna("educador", "Docente"),
            Columna("salon", "Salón"),
            Columna("estado", "Estado"),
            Columna("cupo_maximo", "Cupo", "numero"),
            Columna("inscritos", "Inscritos", "numero"),
            Columna("disponibles", "Disponibles", "numero"),
            Columna("porcentaje", "% ocupación", "porcentaje"),
        ],
        consulta=_ocupacion,
        filtros_admitidos=(*FILTROS_GRUPO, "estado"),
        estados=("abierto", "cerrado", "finalizado"),
        calcular=_calcular_ocupacion,
        resumen=_resumen_ocupacion,
    ),
    "desercion": Reporte(
        titulo="Deserción por programa y período",
        descripcion="RN-08: matrículas retiradas ÷ total de matrículas del período.",
        columnas=[
            Columna("periodo", "Período"),
            Columna("programa", "Programa"),
            Columna("matriculas", "Matrículas", "numero"),
            Columna("retiradas", "Retiradas", "numero"),
            Columna("tasa", "% deserción", "porcentaje"),
        ],
        consulta=_desercion,
        filtros_admitidos=("periodo_id", "programa_id"),
        calcular=_calcular_desercion,
        resumen=_resumen_desercion,
    ),
}
