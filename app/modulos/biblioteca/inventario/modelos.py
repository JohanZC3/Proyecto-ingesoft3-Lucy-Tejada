"""Tablas bib_materiales, bib_ejemplares, bib_donaciones y bib_descartes [CAR-14, CAR-18].

Un *material* es la obra (título, autor, ISBN...); un *ejemplar* es cada copia física,
con su código de inventario y su estado. Se prestan y descartan ejemplares, no materiales.
"""

from datetime import date
from enum import StrEnum

from sqlalchemy import Index, event
from sqlmodel import Field

from app.base_datos import ModeloBase
from app.comun import normalizar_busqueda


class TipoMaterial(StrEnum):
    libro = "libro"
    revista = "revista"
    otro = "otro"


class EstadoEjemplar(StrEnum):
    disponible = "disponible"
    prestado = "prestado"
    en_reparacion = "en_reparacion"
    descartado = "descartado"


class OrigenEjemplar(StrEnum):
    compra = "compra"
    donacion = "donacion"


class Material(ModeloBase, table=True):
    __tablename__ = "bib_materiales"

    titulo: str = Field(max_length=300, index=True)  # índice de la sección 6.4
    autor: str | None = Field(default=None, max_length=200, index=True)
    isbn: str | None = Field(default=None, max_length=20, index=True)
    editorial: str | None = Field(default=None, max_length=150)
    anio: int | None = None
    clasificacion: str | None = Field(default=None, max_length=30)  # p. ej. Dewey "863"
    categoria: str = Field(max_length=80, index=True)
    tipo: TipoMaterial = TipoMaterial.libro
    descripcion: str | None = Field(default=None, max_length=2000)
    activo: bool = True
    # Título, autor, ISBN y categoría en minúsculas y sin tildes (se calcula solo, ver abajo).
    texto_busqueda: str = Field(default="", max_length=800)

    def actualizar_texto_busqueda(self) -> None:
        partes = (self.titulo, self.autor, self.isbn, self.categoria)
        self.texto_busqueda = normalizar_busqueda(" ".join(p for p in partes if p))


@event.listens_for(Material, "before_insert")
@event.listens_for(Material, "before_update")
def _texto_busqueda(_mapper, _conexion, material: Material) -> None:  # noqa: ANN001
    material.actualizar_texto_busqueda()


class Donacion(ModeloBase, table=True):
    __tablename__ = "bib_donaciones"

    donante: str = Field(max_length=200)
    fecha: date = Field(default_factory=date.today)
    observaciones: str | None = Field(default=None, max_length=1000)


class Ejemplar(ModeloBase, table=True):
    __tablename__ = "bib_ejemplares"
    __table_args__ = (Index("ix_bib_ejemplares_material_estado", "material_id", "estado"),)

    material_id: int = Field(foreign_key="bib_materiales.id")
    codigo_inventario: str = Field(max_length=30, unique=True, index=True)
    estado: EstadoEjemplar = EstadoEjemplar.disponible
    origen: OrigenEjemplar = OrigenEjemplar.compra
    donacion_id: int | None = Field(default=None, foreign_key="bib_donaciones.id")
    ubicacion: str | None = Field(default=None, max_length=60)


class Descarte(ModeloBase, table=True):
    __tablename__ = "bib_descartes"

    ejemplar_id: int = Field(foreign_key="bib_ejemplares.id", unique=True)
    fecha: date = Field(default_factory=date.today)
    motivo: str = Field(max_length=500)  # RN-13: obligatorio
    autorizado_por: int = Field(foreign_key="usuarios.id")
