"""Datos agregados para los dashboards [CAR-08].

Todas las agregaciones se hacen en SQL. Los resultados se guardan en una caché en
memoria con vencimiento de 60 s (CAR-11): con 200 usuarios mirando el tablero, la BD
calcula cada indicador como máximo una vez por minuto y por combinación de filtros.
Cada proceso (worker) de Uvicorn tiene su propia caché; no se necesita Redis.
"""

import threading
from collections.abc import Callable
from typing import Any

from cachetools import TTLCache
from sqlalchemy import Select, case, distinct, func, select
from sqlmodel import Session

from app.modulos.asistencia.modelos import Asistencia, EstadoAsistencia
from app.modulos.estudiantes.modelos import Estudiante
from app.modulos.evaluaciones.modelos import Evaluacion, NivelDesempeno
from app.modulos.matriculas.modelos import EstadoMatricula, Matricula
from app.modulos.programas.modelos import Grupo, Periodo, Programa
from app.modulos.reportes.definiciones import porcentaje

SEGUNDOS_CACHE = 60
MAX_CATEGORIAS_GEOGRAFICAS = 12  # el resto se agrupa en "Otros"

_cache: TTLCache = TTLCache(maxsize=512, ttl=SEGUNDOS_CACHE)
_candado = threading.Lock()


def en_cache(clave: tuple, calcular: Callable[[], Any]) -> Any:
    with _candado:
        if clave in _cache:
            return _cache[clave]
    valor = calcular()
    with _candado:
        _cache[clave] = valor
    return valor


def limpiar_cache() -> None:
    with _candado:
        _cache.clear()


def _contar(condicion: Any) -> Any:
    return func.coalesce(func.sum(case((condicion, 1), else_=0)), 0)


def _filtrar(consulta: Select, periodo_id: int | None, programa_id: int | None) -> Select:
    if periodo_id:
        consulta = consulta.where(Grupo.periodo_id == periodo_id)
    if programa_id:
        consulta = consulta.where(Grupo.programa_id == programa_id)
    return consulta


NO_RETIRADA = Matricula.estado != EstadoMatricula.retirada


# ---------------------------------------------------------------- matrícula


def matricula(sesion: Session, periodo_id: int | None, programa_id: int | None) -> dict[str, Any]:
    """Matrículas vigentes (no retiradas) por programa y su evolución por período."""
    por_programa = _filtrar(
        select(Programa.nombre, func.count(Matricula.id))
        .select_from(Matricula)
        .join(Grupo, Grupo.id == Matricula.grupo_id)
        .join(Programa, Programa.id == Grupo.programa_id)
        .where(NO_RETIRADA)
        .group_by(Programa.nombre)
        .order_by(func.count(Matricula.id).desc(), Programa.nombre),
        periodo_id,
        programa_id,
    )
    por_periodo = _filtrar(
        select(Periodo.nombre, func.count(Matricula.id))
        .select_from(Matricula)
        .join(Grupo, Grupo.id == Matricula.grupo_id)
        .join(Periodo, Periodo.id == Grupo.periodo_id)
        .where(NO_RETIRADA)
        .group_by(Periodo.id, Periodo.nombre, Periodo.fecha_inicio)
        .order_by(Periodo.fecha_inicio),
        None,  # la evolución muestra todos los períodos
        programa_id,
    )
    filas = [{"etiqueta": n, "valor": v} for n, v in sesion.execute(por_programa).all()]
    return {
        "total": sum(f["valor"] for f in filas),
        "por_programa": filas,
        "por_periodo": [{"etiqueta": n, "valor": v} for n, v in sesion.execute(por_periodo).all()],
    }


# ---------------------------------------------------------------- geográfico

NIVELES_GEOGRAFICOS = {
    "municipio": Estudiante.municipio,
    "comuna": Estudiante.comuna,
    "barrio": Estudiante.barrio,
}


def geografico(
    sesion: Session, periodo_id: int | None, programa_id: int | None, nivel: str
) -> dict[str, Any]:
    """Estudiantes distintos con matrícula vigente, por municipio, comuna o barrio (S-4)."""
    columna = NIVELES_GEOGRAFICOS[nivel]
    consulta = _filtrar(
        select(columna, func.count(distinct(Estudiante.id)))
        .select_from(Matricula)
        .join(Estudiante, Estudiante.id == Matricula.estudiante_id)
        .join(Grupo, Grupo.id == Matricula.grupo_id)
        .where(NO_RETIRADA)
        .group_by(columna)
        .order_by(func.count(distinct(Estudiante.id)).desc(), columna),
        periodo_id,
        programa_id,
    )
    resultado = sesion.execute(consulta).all()
    filas = [{"etiqueta": n, "valor": v} for n, v in resultado if n]
    sin_dato = sum(v for n, v in resultado if not n)
    if len(filas) > MAX_CATEGORIAS_GEOGRAFICAS:
        resto = filas[MAX_CATEGORIAS_GEOGRAFICAS - 1 :]
        filas = filas[: MAX_CATEGORIAS_GEOGRAFICAS - 1] + [
            {"etiqueta": f"Otros ({len(resto)})", "valor": sum(f["valor"] for f in resto)}
        ]
    if sin_dato:  # residuo: siempre al final, no compite en el ordenamiento
        filas.append({"etiqueta": "Sin dato", "valor": sin_dato})
    return {"nivel": nivel, "total": sum(f["valor"] for f in filas), "datos": filas}


# ---------------------------------------------------------------- asistencia


def asistencia(sesion: Session, periodo_id: int | None, programa_id: int | None) -> dict[str, Any]:
    """% de asistencia (presentes ÷ registros) por programa y global."""
    presentes = _contar(Asistencia.estado == EstadoAsistencia.presente)
    consulta = _filtrar(
        select(Programa.nombre, presentes, func.count(Asistencia.id))
        .select_from(Asistencia)
        .join(Matricula, Matricula.id == Asistencia.matricula_id)
        .join(Grupo, Grupo.id == Matricula.grupo_id)
        .join(Programa, Programa.id == Grupo.programa_id)
        .group_by(Programa.nombre)
        .order_by(Programa.nombre),
        periodo_id,
        programa_id,
    )
    filas = sesion.execute(consulta).all()
    total_presentes = sum(p for _, p, _ in filas)
    total_registros = sum(t for _, _, t in filas)
    return {
        "global": porcentaje(total_presentes, total_registros),
        "registros": total_registros,
        "datos": sorted(
            ({"etiqueta": n, "valor": porcentaje(p, t), "registros": t} for n, p, t in filas),
            key=lambda f: -f["valor"],
        ),
    }


# ---------------------------------------------------------------- evaluaciones

ETIQUETAS_NIVEL = {
    NivelDesempeno.inicial: "Inicial",
    NivelDesempeno.en_proceso: "En proceso",
    NivelDesempeno.logrado: "Logrado",
    NivelDesempeno.destacado: "Destacado",
}


def evaluaciones(
    sesion: Session, periodo_id: int | None, programa_id: int | None
) -> dict[str, Any]:
    """Distribución de niveles de desempeño (en su orden natural, no por tamaño)."""
    consulta = _filtrar(
        select(Evaluacion.nivel_desempeno, func.count(Evaluacion.id))
        .select_from(Evaluacion)
        .join(Matricula, Matricula.id == Evaluacion.matricula_id)
        .join(Grupo, Grupo.id == Matricula.grupo_id)
        .group_by(Evaluacion.nivel_desempeno),
        periodo_id,
        programa_id,
    )
    conteo = dict(sesion.execute(consulta).all())
    datos = [{"etiqueta": t, "valor": conteo.get(n, 0)} for n, t in ETIQUETAS_NIVEL.items()]
    return {"total": sum(d["valor"] for d in datos), "datos": datos}


# ---------------------------------------------------------------- programas (ocupación)


def programas(sesion: Session, periodo_id: int | None, programa_id: int | None) -> dict[str, Any]:
    """Ocupación de cupos por programa: inscritos activos vs. cupos disponibles."""
    inscritos_por_grupo = (
        select(Matricula.grupo_id, func.count(Matricula.id).label("inscritos"))
        .where(Matricula.estado == EstadoMatricula.activa)
        .group_by(Matricula.grupo_id)
        .subquery()
    )
    consulta = _filtrar(
        select(
            Programa.nombre,
            func.sum(Grupo.cupo_maximo),
            func.coalesce(func.sum(inscritos_por_grupo.c.inscritos), 0),
        )
        .select_from(Grupo)
        .join(Programa, Programa.id == Grupo.programa_id)
        .outerjoin(inscritos_por_grupo, inscritos_por_grupo.c.grupo_id == Grupo.id)
        .where(Grupo.activo.is_(True))
        .group_by(Programa.nombre)
        .order_by(Programa.nombre),
        periodo_id,
        programa_id,
    )
    datos = [
        {
            "etiqueta": n,
            "cupos": c,
            "inscritos": i,
            "disponibles": max(c - i, 0),
            "porcentaje": porcentaje(i, c),
        }
        for n, c, i in sesion.execute(consulta).all()
    ]
    cupos = sum(d["cupos"] for d in datos)
    inscritos = sum(d["inscritos"] for d in datos)
    return {
        "global": porcentaje(inscritos, cupos),
        "cupos": cupos,
        "inscritos": inscritos,
        "datos": datos,
    }


# ---------------------------------------------------------------- deserción (RN-08)


def desercion(sesion: Session, periodo_id: int | None, programa_id: int | None) -> dict[str, Any]:
    """RN-08: retiradas ÷ total de matrículas, por programa y global."""
    consulta = _filtrar(
        select(
            Programa.nombre,
            func.count(Matricula.id),
            _contar(Matricula.estado == EstadoMatricula.retirada),
        )
        .select_from(Matricula)
        .join(Grupo, Grupo.id == Matricula.grupo_id)
        .join(Programa, Programa.id == Grupo.programa_id)
        .group_by(Programa.nombre),
        periodo_id,
        programa_id,
    )
    filas = sesion.execute(consulta).all()
    total = sum(t for _, t, _ in filas)
    retiradas = sum(r for _, _, r in filas)
    return {
        "global": porcentaje(retiradas, total),
        "matriculas": total,
        "retiradas": retiradas,
        "datos": sorted(
            (
                {"etiqueta": n, "valor": porcentaje(r, t), "matriculas": t, "retiradas": r}
                for n, t, r in filas
            ),
            key=lambda f: -f["valor"],
        ),
    }
