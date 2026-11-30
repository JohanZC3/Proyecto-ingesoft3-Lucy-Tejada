"""Rutas /programas, /periodos, /grupos y /grupos/{id}/horarios [CAR-02, CAR-04]."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, status

from app.comun import Pagina, Paginacion
from app.modulos.programas import servicio
from app.modulos.programas.esquemas import (
    GrupoActualizar,
    GrupoCrear,
    GrupoLeer,
    HorarioCrear,
    PeriodoActualizar,
    PeriodoCrear,
    PeriodoLeer,
    ProgramaActualizar,
    ProgramaCrear,
    ProgramaLeer,
)
from app.modulos.programas.modelos import Area, EstadoGrupo, Periodo, Programa
from app.seguridad import SesionBD, SoloAdministrador, UsuarioActual

router = APIRouter(tags=["programas"])

PaginacionDep = Annotated[Paginacion, Depends()]

# ---------------------------------------------------------------- programas


@router.get("/programas", response_model=Pagina[ProgramaLeer], summary="Listar programas [CAR-02]")
def listar_programas(
    sesion: SesionBD,
    _usuario: UsuarioActual,
    paginacion: PaginacionDep,
    activo: bool | None = None,
    area: Area | None = None,
) -> dict:
    return servicio.listar_programas(sesion, paginacion, activo, area)


@router.post(
    "/programas",
    response_model=ProgramaLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Crear programa",
)
def crear_programa(datos: ProgramaCrear, sesion: SesionBD, _admin: SoloAdministrador) -> Programa:
    return servicio.crear_programa(sesion, datos)


@router.put(
    "/programas/{programa_id:int}", response_model=ProgramaLeer, summary="Actualizar programa"
)
def actualizar_programa(
    programa_id: int, datos: ProgramaActualizar, sesion: SesionBD, _admin: SoloAdministrador
) -> Programa:
    return servicio.actualizar_programa(sesion, programa_id, datos)


@router.delete(
    "/programas/{programa_id:int}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desactivar programa (eliminación lógica)",
)
def eliminar_programa(programa_id: int, sesion: SesionBD, _admin: SoloAdministrador) -> None:
    servicio.eliminar_programa(sesion, programa_id)


# ---------------------------------------------------------------- periodos


@router.get("/periodos", response_model=Pagina[PeriodoLeer], summary="Listar períodos")
def listar_periodos(
    sesion: SesionBD,
    _admin: SoloAdministrador,
    paginacion: PaginacionDep,
    activo: bool | None = None,
) -> dict:
    return servicio.listar_periodos(sesion, paginacion, activo)


@router.post(
    "/periodos",
    response_model=PeriodoLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Crear período",
)
def crear_periodo(datos: PeriodoCrear, sesion: SesionBD, _admin: SoloAdministrador) -> Periodo:
    return servicio.crear_periodo(sesion, datos)


@router.put(
    "/periodos/{periodo_id:int}",
    response_model=PeriodoLeer,
    summary="Actualizar período (agregado, supuesto S-11)",
)
def actualizar_periodo(
    periodo_id: int, datos: PeriodoActualizar, sesion: SesionBD, _admin: SoloAdministrador
) -> Periodo:
    return servicio.actualizar_periodo(sesion, periodo_id, datos)


@router.delete(
    "/periodos/{periodo_id:int}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desactivar período (agregado, supuesto S-11)",
)
def eliminar_periodo(periodo_id: int, sesion: SesionBD, _admin: SoloAdministrador) -> None:
    servicio.eliminar_periodo(sesion, periodo_id)


# ---------------------------------------------------------------- grupos


@router.get("/grupos", response_model=Pagina[GrupoLeer], summary="Listar grupos [CAR-02, CAR-04]")
def listar_grupos(
    sesion: SesionBD,
    _usuario: UsuarioActual,
    paginacion: PaginacionDep,
    periodo_id: int | None = None,
    programa_id: int | None = None,
    educador_id: int | None = None,
    estado: EstadoGrupo | None = None,
    solo_periodos_activos: bool = False,
) -> dict:
    """Incluye programa, docente, salón, horarios y cupos disponibles."""
    return servicio.listar_grupos(
        sesion,
        paginacion,
        periodo_id=periodo_id,
        programa_id=programa_id,
        educador_id=educador_id,
        estado=estado,
        solo_periodos_activos=solo_periodos_activos,
    )


@router.post(
    "/grupos",
    response_model=GrupoLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Crear grupo (con horarios opcionales)",
)
def crear_grupo(datos: GrupoCrear, sesion: SesionBD, _admin: SoloAdministrador) -> dict[str, Any]:
    return servicio.crear_grupo(sesion, datos)


@router.get("/grupos/{grupo_id:int}", response_model=GrupoLeer, summary="Consultar grupo")
def obtener_grupo(grupo_id: int, sesion: SesionBD, _admin: SoloAdministrador) -> dict[str, Any]:
    return servicio.obtener_grupo(sesion, grupo_id)


@router.put("/grupos/{grupo_id:int}", response_model=GrupoLeer, summary="Actualizar grupo")
def actualizar_grupo(
    grupo_id: int, datos: GrupoActualizar, sesion: SesionBD, _admin: SoloAdministrador
) -> dict[str, Any]:
    return servicio.actualizar_grupo(sesion, grupo_id, datos)


@router.delete(
    "/grupos/{grupo_id:int}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desactivar grupo (eliminación lógica)",
)
def eliminar_grupo(grupo_id: int, sesion: SesionBD, _admin: SoloAdministrador) -> None:
    servicio.eliminar_grupo(sesion, grupo_id)


# ---------------------------------------------------------------- horarios


@router.post(
    "/grupos/{grupo_id:int}/horarios",
    response_model=GrupoLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar horario al grupo [CAR-04]",
)
def agregar_horario(
    grupo_id: int, datos: HorarioCrear, sesion: SesionBD, _admin: SoloAdministrador
) -> dict[str, Any]:
    return servicio.agregar_horario(sesion, grupo_id, datos)


@router.put(
    "/grupos/{grupo_id:int}/horarios/{horario_id:int}",
    response_model=GrupoLeer,
    summary="Modificar horario [CAR-04]",
)
def actualizar_horario(
    grupo_id: int,
    horario_id: int,
    datos: HorarioCrear,
    sesion: SesionBD,
    _admin: SoloAdministrador,
) -> dict[str, Any]:
    return servicio.actualizar_horario(sesion, grupo_id, horario_id, datos)


@router.delete(
    "/grupos/{grupo_id:int}/horarios/{horario_id:int}",
    response_model=GrupoLeer,
    summary="Quitar horario [CAR-04]",
)
def eliminar_horario(
    grupo_id: int, horario_id: int, sesion: SesionBD, _admin: SoloAdministrador
) -> dict[str, Any]:
    return servicio.eliminar_horario(sesion, grupo_id, horario_id)
