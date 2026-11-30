"""Tablas de encuestas de satisfacción [CAR-19]."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import JSON, Column
from sqlmodel import Field

from app.base_datos import ModeloBase, ahora


class TipoPregunta(StrEnum):
    escala_1_5 = "escala_1_5"
    opcion_unica = "opcion_unica"
    texto_libre = "texto_libre"


class Encuesta(ModeloBase, table=True):
    __tablename__ = "bib_encuestas"

    titulo: str = Field(max_length=200)
    descripcion: str | None = Field(default=None, max_length=1000)
    activa: bool = True  # solo las activas reciben respuestas (también por enlace público, S-6)


class PreguntaEncuesta(ModeloBase, table=True):
    __tablename__ = "bib_encuesta_preguntas"

    encuesta_id: int = Field(foreign_key="bib_encuestas.id", index=True)
    texto: str = Field(max_length=300)
    tipo: TipoPregunta
    opciones: list[str] | None = Field(default=None, sa_column=Column(JSON))
    orden: int = 0


class RespuestaEncuesta(ModeloBase, table=True):
    __tablename__ = "bib_encuesta_respuestas"

    encuesta_id: int = Field(foreign_key="bib_encuestas.id", index=True)
    bib_usuario_id: int | None = Field(default=None, foreign_key="bib_usuarios.id")
    fecha: datetime = Field(default_factory=ahora)


class RespuestaDetalle(ModeloBase, table=True):
    __tablename__ = "bib_respuesta_detalle"

    respuesta_id: int = Field(foreign_key="bib_encuesta_respuestas.id", index=True)
    pregunta_id: int = Field(foreign_key="bib_encuesta_preguntas.id", index=True)
    valor: str = Field(max_length=1000)
