"""Tabla educadores."""

from sqlmodel import Field

from app.base_datos import ModeloBase
from app.modulos.estudiantes.modelos import TipoDocumento


class Educador(ModeloBase, table=True):
    __tablename__ = "educadores"

    usuario_id: int = Field(foreign_key="usuarios.id", unique=True)
    tipo_documento: TipoDocumento
    numero_documento: str = Field(max_length=20, unique=True, index=True)
    nombres: str = Field(max_length=120)
    apellidos: str = Field(max_length=120)
    telefono: str | None = Field(default=None, max_length=20)
    especialidad: str | None = Field(default=None, max_length=120)
    activo: bool = True
