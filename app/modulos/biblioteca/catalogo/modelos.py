"""Tabla bib_consultas_referencia: servicio de referencia [CAR-14]."""

from datetime import datetime

from sqlmodel import Field

from app.base_datos import ModeloBase, ahora


class ConsultaReferencia(ModeloBase, table=True):
    __tablename__ = "bib_consultas_referencia"

    bib_usuario_id: int | None = Field(default=None, foreign_key="bib_usuarios.id")
    fecha: datetime = Field(default_factory=ahora)
    tema: str = Field(max_length=300)
    respuesta: str | None = Field(default=None, max_length=2000)
    atendido_por: int = Field(foreign_key="usuarios.id")
