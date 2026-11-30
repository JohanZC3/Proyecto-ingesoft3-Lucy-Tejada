"""Tabla estudiantes [CAR-01]."""

from datetime import date
from enum import StrEnum

from sqlmodel import Field

from app.base_datos import ModeloBase


class TipoDocumento(StrEnum):
    CC = "CC"  # cédula de ciudadanía
    TI = "TI"  # tarjeta de identidad
    RC = "RC"  # registro civil
    CE = "CE"  # cédula de extranjería
    PA = "PA"  # pasaporte
    PPT = "PPT"  # permiso por protección temporal


class Estudiante(ModeloBase, table=True):
    __tablename__ = "estudiantes"

    usuario_id: int = Field(foreign_key="usuarios.id", unique=True)
    tipo_documento: TipoDocumento
    numero_documento: str = Field(max_length=20, unique=True, index=True)  # RN-01
    nombres: str = Field(max_length=120)
    apellidos: str = Field(max_length=120)
    fecha_nacimiento: date
    telefono: str | None = Field(default=None, max_length=20)
    direccion: str | None = Field(default=None, max_length=200)
    barrio: str | None = Field(default=None, max_length=120)
    comuna: str | None = Field(default=None, max_length=120)
    municipio: str = Field(default="Pereira", max_length=120)
    nombre_acudiente: str | None = Field(default=None, max_length=200)
    telefono_acudiente: str | None = Field(default=None, max_length=20)
    activo: bool = True
