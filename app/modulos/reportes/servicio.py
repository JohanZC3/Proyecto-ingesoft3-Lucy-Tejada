"""Ejecución de reportes [CAR-07]: en pantalla (paginado) y completos para exportar."""

from datetime import date, datetime
from enum import Enum
from typing import Any

from sqlalchemy import func, select
from sqlmodel import Session

from app.comun import Paginacion
from app.errores import ErrorNoEncontrado, ErrorValidacion
from app.modulos.educadores.modelos import Educador
from app.modulos.programas.modelos import Grupo, Periodo, Programa
from app.modulos.reportes.definiciones import REPORTES, Filtros, Reporte

MAX_FILAS_EXPORTACION = 20_000


def obtener_reporte(tipo: str) -> Reporte:
    reporte = REPORTES.get(tipo)
    if reporte is None:
        raise ErrorNoEncontrado(f"El reporte '{tipo}' no existe.")
    return reporte


def _validar_filtros(reporte: Reporte, filtros: Filtros) -> None:
    usados = {k for k, v in vars(filtros).items() if v not in (None, "")}
    no_admitidos = usados - set(reporte.filtros_admitidos)
    if no_admitidos:
        raise ErrorValidacion(
            f"Filtros no admitidos en este reporte: {', '.join(sorted(no_admitidos))}."
        )
    if filtros.estado and filtros.estado not in reporte.estados:
        raise ErrorValidacion(f"Estado no válido. Opciones: {', '.join(reporte.estados)}.")


def _normalizar(valor: Any) -> Any:
    if isinstance(valor, Enum):
        return valor.value
    return valor


def _filas(sesion: Session, reporte: Reporte, consulta: Any) -> list[dict[str, Any]]:
    filas = []
    for fila in sesion.execute(consulta).mappings():
        datos = {k: _normalizar(v) for k, v in fila.items()}
        filas.append(reporte.calcular(datos) if reporte.calcular else datos)
    return filas


def describir(reporte: Reporte) -> dict[str, Any]:
    return {
        "titulo": reporte.titulo,
        "descripcion": reporte.descripcion,
        "columnas": [vars(c) for c in reporte.columnas],
        "filtros_admitidos": list(reporte.filtros_admitidos),
        "estados": list(reporte.estados),
    }


def consultar(
    sesion: Session, tipo: str, filtros: Filtros, paginacion: Paginacion
) -> dict[str, Any]:
    """Página de filas + resumen calculado sobre TODAS las filas filtradas."""
    reporte = obtener_reporte(tipo)
    _validar_filtros(reporte, filtros)
    consulta = reporte.consulta(filtros)
    total = sesion.execute(
        select(func.count()).select_from(consulta.order_by(None).subquery())
    ).scalar_one()
    pagina = _filas(
        sesion, reporte, consulta.offset(paginacion.desplazamiento).limit(paginacion.limite)
    )
    resumen = reporte.resumen(_filas(sesion, reporte, consulta)) if reporte.resumen else None
    return {
        **describir(reporte),
        "datos": pagina,
        "total": total,
        "pagina": paginacion.pagina,
        "limite": paginacion.limite,
        "resumen": resumen,
    }


def filas_completas(
    sesion: Session, tipo: str, filtros: Filtros
) -> tuple[Reporte, list[dict[str, Any]], dict[str, Any] | None]:
    reporte = obtener_reporte(tipo)
    _validar_filtros(reporte, filtros)
    filas = _filas(sesion, reporte, reporte.consulta(filtros).limit(MAX_FILAS_EXPORTACION))
    return reporte, filas, reporte.resumen(filas) if reporte.resumen else None


def describir_filtros(sesion: Session, filtros: Filtros) -> list[tuple[str, str]]:
    """Filtros en texto legible, para el encabezado de los archivos exportados."""
    descripcion: list[tuple[str, str]] = []
    if filtros.periodo_id and (p := sesion.get(Periodo, filtros.periodo_id)):
        descripcion.append(("Período", p.nombre))
    if filtros.programa_id and (p := sesion.get(Programa, filtros.programa_id)):
        descripcion.append(("Programa", p.nombre))
    if filtros.grupo_id and (g := sesion.get(Grupo, filtros.grupo_id)):
        descripcion.append(("Grupo", g.nombre))
    if filtros.educador_id and (e := sesion.get(Educador, filtros.educador_id)):
        descripcion.append(("Docente", f"{e.nombres} {e.apellidos}"))
    if filtros.estado:
        descripcion.append(("Estado", filtros.estado))
    return descripcion or [("Filtros", "Ninguno (todos los registros)")]


def texto_celda(valor: Any, tipo: str) -> str:
    """Formato para CSV/PDF. Fechas en dd/mm/aaaa (Colombia)."""
    if valor is None:
        return ""
    if tipo == "fecha" and isinstance(valor, datetime | date):
        return valor.strftime("%d/%m/%Y")
    if tipo == "porcentaje":
        return f"{valor:.1f}%"
    return str(valor)
