"""Rutas de inventario: materiales, ejemplares, descartes y donaciones [CAR-18]."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, status

from app.comun import Pagina, Paginacion
from app.modulos.biblioteca.inventario import servicio
from app.modulos.biblioteca.inventario.esquemas import (
    CambioEstado,
    DescarteCrear,
    DonacionCrear,
    DonacionLeer,
    EjemplaresCrear,
    EjemplarLeer,
    MaterialActualizar,
    MaterialCrear,
    MaterialDetalle,
    MaterialLeer,
)
from app.modulos.biblioteca.inventario.modelos import Ejemplar
from app.seguridad import Bibliotecario, SesionBD

router = APIRouter(prefix="/biblioteca", tags=["biblioteca"])


@router.get(
    "/materiales", response_model=Pagina[MaterialLeer], summary="Listar materiales [CAR-18]"
)
def listar_materiales(
    sesion: SesionBD,
    _usuario: Bibliotecario,
    paginacion: Annotated[Paginacion, Depends()],
    buscar: Annotated[str | None, Query(max_length=100)] = None,
    categoria: Annotated[str | None, Query(max_length=80)] = None,
    activo: bool | None = True,
) -> dict[str, Any]:
    return servicio.listar_materiales(sesion, paginacion, buscar, categoria, activo)


@router.post(
    "/materiales",
    response_model=MaterialDetalle,
    status_code=status.HTTP_201_CREATED,
    summary="Ingresar material con sus ejemplares [CAR-18]",
)
def crear_material(
    datos: MaterialCrear, sesion: SesionBD, _usuario: Bibliotecario
) -> dict[str, Any]:
    """Los ejemplares reciben un código de inventario consecutivo (BRCM-000001)."""
    return servicio.crear_material(sesion, datos)


@router.get(
    "/materiales/{material_id:int}", response_model=MaterialDetalle, summary="Material y ejemplares"
)
def detalle_material(material_id: int, sesion: SesionBD, _usuario: Bibliotecario) -> dict[str, Any]:
    return servicio.detalle_material(sesion, material_id)


@router.put(
    "/materiales/{material_id:int}",
    response_model=MaterialDetalle,
    summary="Actualizar datos y clasificación [CAR-18]",
)
def actualizar_material(
    material_id: int, datos: MaterialActualizar, sesion: SesionBD, _usuario: Bibliotecario
) -> dict[str, Any]:
    return servicio.actualizar_material(sesion, material_id, datos)


@router.delete(
    "/materiales/{material_id:int}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Retirar material del catálogo (lógico)",
)
def eliminar_material(material_id: int, sesion: SesionBD, _usuario: Bibliotecario) -> None:
    servicio.eliminar_material(sesion, material_id)


@router.post(
    "/materiales/{material_id:int}/ejemplares",
    response_model=MaterialDetalle,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar ejemplares (compra) [CAR-18]",
)
def agregar_ejemplares(
    material_id: int, datos: EjemplaresCrear, sesion: SesionBD, _usuario: Bibliotecario
) -> dict[str, Any]:
    return servicio.agregar_ejemplares(sesion, material_id, datos.cantidad, datos.ubicacion)


@router.patch(
    "/ejemplares/{ejemplar_id:int}/estado",
    response_model=EjemplarLeer,
    summary="Marcar en reparación / disponible [CAR-18]",
)
def cambiar_estado(
    ejemplar_id: int, datos: CambioEstado, sesion: SesionBD, _usuario: Bibliotecario
) -> Ejemplar:
    return servicio.cambiar_estado(sesion, ejemplar_id, datos)


@router.post(
    "/ejemplares/{ejemplar_id:int}/descarte",
    response_model=EjemplarLeer,
    summary="Descartar ejemplar con motivo (RN-13) [CAR-18]",
)
def descartar(
    ejemplar_id: int, datos: DescarteCrear, sesion: SesionBD, usuario: Bibliotecario
) -> Ejemplar:
    return servicio.descartar(sesion, usuario, ejemplar_id, datos)


@router.get(
    "/donaciones", response_model=Pagina[DonacionLeer], summary="Listar donaciones [CAR-18]"
)
def listar_donaciones(
    sesion: SesionBD, _usuario: Bibliotecario, paginacion: Annotated[Paginacion, Depends()]
) -> dict[str, Any]:
    return servicio.listar_donaciones(sesion, paginacion)


@router.post(
    "/donaciones",
    response_model=DonacionLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar donación y sus ejemplares (RN-14) [CAR-18]",
)
def registrar_donacion(
    datos: DonacionCrear, sesion: SesionBD, _usuario: Bibliotecario
) -> dict[str, Any]:
    """Cada ítem es un material existente (`material_id`) o uno nuevo (`material`)."""
    return servicio.registrar_donacion(sesion, datos)
