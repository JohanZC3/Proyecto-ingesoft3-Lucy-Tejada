"""Rutas del catálogo (PÚBLICO, sin login) y del servicio de referencia [CAR-14]."""

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.comun import Pagina, Paginacion, TextoCorto, TextoLargo
from app.modulos.biblioteca.catalogo import servicio
from app.modulos.biblioteca.catalogo.modelos import ConsultaReferencia
from app.seguridad import Bibliotecario, SesionBD

router = APIRouter(prefix="/biblioteca", tags=["biblioteca"])

Texto = Annotated[str | None, Query(max_length=100)]


class MaterialPublico(BaseModel):
    id: int
    titulo: str
    autor: str | None
    isbn: str | None
    editorial: str | None
    anio: int | None
    clasificacion: str | None
    categoria: str
    tipo: str
    descripcion: str | None
    ejemplares: int
    disponibles: int


class EjemplarPublico(BaseModel):
    codigo_inventario: str
    ubicacion: str | None
    disponible: bool


class MaterialPublicoDetalle(MaterialPublico):
    ejemplares_detalle: list[EjemplarPublico]


class ConsultaCrear(BaseModel):
    tema: TextoCorto = Field(examples=["Bibliografía sobre la historia del Eje Cafetero"])
    respuesta: TextoLargo = None
    bib_usuario_id: int | None = Field(default=None, description="Opcional: lector atendido")


class ConsultaLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    bib_usuario_id: int | None
    fecha: datetime
    tema: str
    respuesta: str | None
    atendido_por: int


@router.get(
    "/catalogo",
    response_model=Pagina[MaterialPublico],
    summary="Buscar en el catálogo (público, sin login) [CAR-14]",
)
def buscar(
    sesion: SesionBD,
    paginacion: Annotated[Paginacion, Depends()],
    q: Annotated[str | None, Query(max_length=100, description="Título, autor o ISBN")] = None,
    titulo: Texto = None,
    autor: Texto = None,
    categoria: Texto = None,
    isbn: Annotated[str | None, Query(max_length=20)] = None,
    solo_disponibles: bool = False,
) -> dict[str, Any]:
    """RN-16: solo materiales con ejemplares no descartados, con cuántos hay disponibles."""
    return servicio.buscar(
        sesion,
        paginacion,
        q=q,
        titulo=titulo,
        autor=autor,
        categoria=categoria,
        isbn=isbn,
        solo_disponibles=solo_disponibles,
    )


@router.get(
    "/catalogo/categorias", response_model=list[str], summary="Categorías del catálogo (público)"
)
def categorias(sesion: SesionBD) -> list[str]:
    return servicio.categorias(sesion)


@router.get(
    "/catalogo/{material_id:int}",
    response_model=MaterialPublicoDetalle,
    summary="Detalle de un material (público) [CAR-14]",
)
def detalle(material_id: int, sesion: SesionBD) -> dict[str, Any]:
    return servicio.detalle(sesion, material_id)


@router.post(
    "/referencia",
    response_model=ConsultaLeer,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar consulta de referencia [CAR-14]",
)
def registrar_consulta(
    datos: ConsultaCrear, sesion: SesionBD, usuario: Bibliotecario
) -> ConsultaReferencia:
    return servicio.registrar_consulta(
        sesion, usuario, datos.tema, datos.respuesta, datos.bib_usuario_id
    )


@router.get(
    "/referencia", response_model=Pagina[ConsultaLeer], summary="Consultas de referencia [CAR-14]"
)
def listar_consultas(
    sesion: SesionBD,
    _usuario: Bibliotecario,
    paginacion: Annotated[Paginacion, Depends()],
    buscar: Texto = None,
) -> dict[str, Any]:
    return servicio.listar_consultas(sesion, paginacion, buscar)
