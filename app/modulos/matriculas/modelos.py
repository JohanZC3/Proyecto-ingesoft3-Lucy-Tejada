"""Tabla matriculas [CAR-02, CAR-04]."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import Index, UniqueConstraint
from sqlmodel import Field

from app.base_datos import ModeloBase, ahora


class EstadoMatricula(StrEnum):
    activa = "activa"
    retirada = "retirada"
    finalizada = "finalizada"


class Matricula(ModeloBase, table=True):
    __tablename__ = "matriculas"
    __table_args__ = (
        UniqueConstraint("estudiante_id", "grupo_id", name="uq_matricula_estudiante_grupo"),
        Index("ix_matriculas_grupo_estado", "grupo_id", "estado"),
        Index("ix_matriculas_estudiante", "estudiante_id"),
    )

    estudiante_id: int = Field(foreign_key="estudiantes.id")
    grupo_id: int = Field(foreign_key="grupos.id")
    estado: EstadoMatricula = EstadoMatricula.activa
    fecha_matricula: datetime = Field(default_factory=ahora)
    fecha_retiro: datetime | None = None
    motivo_retiro: str | None = Field(default=None, max_length=500)
