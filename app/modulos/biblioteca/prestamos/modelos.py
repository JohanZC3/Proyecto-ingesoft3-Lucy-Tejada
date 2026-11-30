"""Tabla bib_prestamos [CAR-15].

El estado guardado es `activo` o `devuelto`. "Vencido" se CALCULA al consultar
(activo y con fecha de vencimiento pasada), así no se necesita un proceso nocturno
que actualice estados.
"""

from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import Index
from sqlmodel import Field

from app.base_datos import ModeloBase, ahora


class EstadoPrestamo(StrEnum):
    activo = "activo"
    devuelto = "devuelto"
    vencido = "vencido"  # solo calculado (nunca se guarda)


class Prestamo(ModeloBase, table=True):
    __tablename__ = "bib_prestamos"
    __table_args__ = (Index("ix_bib_prestamos_lector_estado", "bib_usuario_id", "estado"),)

    ejemplar_id: int = Field(foreign_key="bib_ejemplares.id", index=True)
    bib_usuario_id: int = Field(foreign_key="bib_usuarios.id")
    fecha_prestamo: datetime = Field(default_factory=ahora)
    fecha_vencimiento: date
    fecha_devolucion: datetime | None = None
    estado: EstadoPrestamo = EstadoPrestamo.activo
    registrado_por: int = Field(foreign_key="usuarios.id")
    recibido_por: int | None = Field(default=None, foreign_key="usuarios.id")
