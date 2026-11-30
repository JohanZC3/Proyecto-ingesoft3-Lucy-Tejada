"""Rutas /biblioteca/prestamos [CAR-15]."""

from datetime import date, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field

from app.comun import Pagina, Paginacion
from app.modulos.biblioteca.prestamos import servicio
from app.modulos.biblioteca.prestamos.modelos import EstadoPrestamo
from app.seguridad import Bibliotecario, SesionBD

router = APIRouter(prefix="/biblioteca/prestamos", tags=["biblioteca"])


class PrestamoCrear(BaseModel):
    bib_usuario_id: int
    ejemplar_id: int | None = None
    codigo_inventario: str | None = Field(default=None, max_length=30, examples=["BRCM-000012"])


class PrestamoLeer(BaseModel):
    id: int
    ejemplar_id: int
    bib_usuario_id: int
    fecha_prestamo: datetime
    fecha_vencimiento: date
    fecha_devolucion: datetime | None
    estado: EstadoPrestamo
    dias_vencido: int = 0
    codigo_inventario: str
    titulo: str
    lector: str
    documento_lector: str


@router.post(
    "",
    response_model=PrestamoLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar préstamo (RN-12) [CAR-15]",
)
def prestar(datos: PrestamoCrear, sesion: SesionBD, usuario: Bibliotecario) -> dict[str, Any]:
    """Errores 409 con `codigo`: ejemplar_no_disponible, lector_inactivo,
    prestamos_vencidos, maximo_prestamos."""
    prestamo = servicio.prestar(
        sesion, usuario, datos.bib_usuario_id, datos.ejemplar_id, datos.codigo_inventario
    )
    return servicio.detalle(sesion, prestamo.id)


@router.patch(
    "/{prestamo_id:int}/devolucion",
    response_model=PrestamoLeer,
    summary="Registrar devolución [CAR-15]",
)
def devolver(prestamo_id: int, sesion: SesionBD, usuario: Bibliotecario) -> dict[str, Any]:
    servicio.devolver(sesion, usuario, prestamo_id)
    return servicio.detalle(sesion, prestamo_id)


@router.get(
    "",
    response_model=Pagina[PrestamoLeer],
    summary="Préstamos: activos, vencidos e historial por lector o ejemplar [CAR-15]",
)
def listar(
    sesion: SesionBD,
    _usuario: Bibliotecario,
    paginacion: Annotated[Paginacion, Depends()],
    estado: EstadoPrestamo | None = None,
    lector_id: int | None = None,
    ejemplar_id: int | None = None,
    buscar: Annotated[str | None, Query(max_length=100)] = None,
) -> dict[str, Any]:
    return servicio.listar(
        sesion,
        paginacion,
        estado=estado,
        lector_id=lector_id,
        ejemplar_id=ejemplar_id,
        buscar=buscar,
    )
