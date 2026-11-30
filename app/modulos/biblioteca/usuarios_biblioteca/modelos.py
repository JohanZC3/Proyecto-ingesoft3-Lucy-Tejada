"""Tablas bib_usuarios (lectores) y bib_atenciones_sala [CAR-13].

Dato sensible (sección 6.2 y Ley 1581): NO se guarda diagnóstico, tipo de discapacidad
ni datos de salud. Solo el indicador `requiere_atencion_especial` y observaciones
operativas mínimas de cada atención en la sala Conectando Sentidos.
"""

from datetime import date, datetime
from enum import StrEnum

from sqlmodel import Field

from app.base_datos import ModeloBase, ahora
from app.modulos.estudiantes.modelos import TipoDocumento


class CategoriaLector(StrEnum):
    infantil = "infantil"
    juvenil = "juvenil"
    adulto = "adulto"


class TipoAtencion(StrEnum):
    """Tipos de atención en la sala Conectando Sentidos (servicios, no condiciones de salud)."""

    lectura_asistida = "lectura_asistida"
    audiolibro = "audiolibro"
    braille = "braille"
    tecnologia_adaptada = "tecnologia_adaptada"
    orientacion = "orientacion"
    otra = "otra"


class LectorBiblioteca(ModeloBase, table=True):
    __tablename__ = "bib_usuarios"

    tipo_documento: TipoDocumento
    numero_documento: str = Field(max_length=20, unique=True, index=True)  # RN-11
    nombres: str = Field(max_length=120)
    apellidos: str = Field(max_length=120)
    fecha_nacimiento: date
    telefono: str | None = Field(default=None, max_length=20)
    email: str | None = Field(default=None, max_length=254)
    direccion: str | None = Field(default=None, max_length=200)
    categoria: CategoriaLector  # RN-11: calculada por la fecha de nacimiento
    estudiante_id: int | None = Field(default=None, foreign_key="estudiantes.id")  # S-2
    nombre_acudiente: str | None = Field(default=None, max_length=200)  # menores (sección 11)
    telefono_acudiente: str | None = Field(default=None, max_length=20)
    requiere_atencion_especial: bool = False
    activo: bool = True


class AtencionSala(ModeloBase, table=True):
    __tablename__ = "bib_atenciones_sala"

    bib_usuario_id: int = Field(foreign_key="bib_usuarios.id", index=True)
    fecha: datetime = Field(default_factory=ahora)
    tipo_atencion: TipoAtencion
    observaciones: str | None = Field(default=None, max_length=500)
    atendido_por: int = Field(foreign_key="usuarios.id")
