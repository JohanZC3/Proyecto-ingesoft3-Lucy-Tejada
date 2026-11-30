"""Tabla evaluaciones [CAR-06]. Evaluación cualitativa: nivel + comentario (RN-07)."""

from datetime import date
from enum import StrEnum

from sqlalchemy import UniqueConstraint
from sqlmodel import Field

from app.base_datos import ModeloBase


class NivelDesempeno(StrEnum):
    inicial = "inicial"
    en_proceso = "en_proceso"
    logrado = "logrado"
    destacado = "destacado"


class Evaluacion(ModeloBase, table=True):
    __tablename__ = "evaluaciones"
    __table_args__ = (UniqueConstraint("matricula_id", "corte", name="uq_evaluacion_corte"),)

    matricula_id: int = Field(foreign_key="matriculas.id", index=True)
    educador_id: int = Field(foreign_key="educadores.id")
    corte: str = Field(max_length=40)  # p. ej. "Corte 1"
    nivel_desempeno: NivelDesempeno
    comentario: str | None = Field(default=None, max_length=2000)
    fecha: date = Field(default_factory=date.today)
