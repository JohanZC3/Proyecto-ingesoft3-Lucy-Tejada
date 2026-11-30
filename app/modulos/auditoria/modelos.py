"""Tabla auditoria [CAR-10]."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Column, Index
from sqlmodel import Field

from app.base_datos import ModeloBase, ahora


class Auditoria(ModeloBase, table=True):
    __tablename__ = "auditoria"
    __table_args__ = (
        Index("ix_auditoria_fecha", "fecha"),
        Index("ix_auditoria_usuario_id", "usuario_id"),
    )

    usuario_id: int | None = Field(default=None, foreign_key="usuarios.id")
    # login, login_fallido, crear, actualizar, eliminar
    accion: str = Field(max_length=30)
    entidad: str = Field(max_length=60)
    entidad_id: int | None = None
    datos_antes: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    datos_despues: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    ip: str | None = Field(default=None, max_length=45)
    fecha: datetime = Field(default_factory=ahora)
