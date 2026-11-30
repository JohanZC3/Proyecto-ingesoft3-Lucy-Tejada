"""Tablas sesiones_clase y asistencias [CAR-05]."""

from datetime import date
from enum import StrEnum

from sqlalchemy import Index, UniqueConstraint
from sqlmodel import Field

from app.base_datos import ModeloBase


class EstadoAsistencia(StrEnum):
    presente = "presente"
    ausente = "ausente"
    excusa = "excusa"


class SesionClase(ModeloBase, table=True):
    __tablename__ = "sesiones_clase"
    __table_args__ = (UniqueConstraint("grupo_id", "fecha", name="uq_sesion_grupo_fecha"),)

    grupo_id: int = Field(foreign_key="grupos.id", index=True)
    fecha: date
    tema: str | None = Field(default=None, max_length=200)


class Asistencia(ModeloBase, table=True):
    __tablename__ = "asistencias"
    __table_args__ = (
        UniqueConstraint("sesion_id", "matricula_id", name="uq_asistencia_sesion_matricula"),
        Index("ix_asistencias_matricula", "matricula_id"),
    )

    sesion_id: int = Field(foreign_key="sesiones_clase.id")
    matricula_id: int = Field(foreign_key="matriculas.id")
    estado: EstadoAsistencia
