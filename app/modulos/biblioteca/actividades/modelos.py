"""Tablas bib_actividades, bib_inscripciones_actividad y bib_asistencias_actividad
[CAR-16, CAR-17]."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import UniqueConstraint
from sqlmodel import Field

from app.base_datos import ModeloBase


class TipoActividad(StrEnum):
    taller = "taller"
    promocion_lectura = "promocion_lectura"
    sala_infantil = "sala_infantil"
    extension = "extension"


class EstadoActividad(StrEnum):
    programada = "programada"
    realizada = "realizada"
    cancelada = "cancelada"


class Actividad(ModeloBase, table=True):
    __tablename__ = "bib_actividades"

    nombre: str = Field(max_length=200)
    tipo: TipoActividad
    descripcion: str | None = Field(default=None, max_length=2000)
    fecha_inicio: datetime
    fecha_fin: datetime
    lugar: str = Field(max_length=200)
    es_extramuros: bool = False  # CAR-17: fuera de las instalaciones
    cupo: int | None = None  # None = sin límite (RN-15)
    estado: EstadoActividad = EstadoActividad.programada


class InscripcionActividad(ModeloBase, table=True):
    __tablename__ = "bib_inscripciones_actividad"
    __table_args__ = (
        UniqueConstraint("actividad_id", "bib_usuario_id", name="uq_inscripcion_actividad"),
    )

    actividad_id: int = Field(foreign_key="bib_actividades.id", index=True)
    bib_usuario_id: int = Field(foreign_key="bib_usuarios.id", index=True)


class AsistenciaActividad(ModeloBase, table=True):
    """Asistente identificado (bib_usuario_id, cantidad=1) o conteo de público (sin lector)."""

    __tablename__ = "bib_asistencias_actividad"

    actividad_id: int = Field(foreign_key="bib_actividades.id", index=True)
    bib_usuario_id: int | None = Field(default=None, foreign_key="bib_usuarios.id")
    cantidad: int = 1
    observacion: str | None = Field(default=None, max_length=500)
