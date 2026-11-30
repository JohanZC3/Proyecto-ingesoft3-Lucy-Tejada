"""Tablas: usuarios, refresh_tokens, consentimientos [CAR-03, CAR-09, ON-5]."""

from datetime import datetime
from enum import StrEnum

from sqlmodel import Field

from app.base_datos import ModeloBase, ahora


class Rol(StrEnum):
    estudiante = "estudiante"
    educador = "educador"
    administrador = "administrador"
    bibliotecario = "bibliotecario"  # supuesto S-1


class Usuario(ModeloBase, table=True):
    __tablename__ = "usuarios"

    email: str = Field(max_length=254, unique=True, index=True)
    password_hash: str = Field(max_length=100)
    rol: Rol
    debe_cambiar_clave: bool = True  # RN-02 / RN-03
    activo: bool = True
    ultimo_login: datetime | None = None
    intentos_fallidos: int = 0  # RN-09
    bloqueado_hasta: datetime | None = None  # RN-09


class RefreshToken(ModeloBase, table=True):
    """Se guarda solo el hash SHA-256 del token; el token real vive en la cookie."""

    __tablename__ = "refresh_tokens"

    usuario_id: int = Field(foreign_key="usuarios.id", index=True)
    token_hash: str = Field(max_length=64, unique=True, index=True)
    expira_en: datetime
    revocado: bool = False


class Consentimiento(ModeloBase, table=True):
    """Autorización de tratamiento de datos personales (Ley 1581 de 2012).

    tipo_titular: "estudiante" o "lector" (Release 3.0); titular_id: id de esa tabla.
    """

    __tablename__ = "consentimientos"

    tipo_titular: str = Field(max_length=20)
    titular_id: int = Field(index=True)
    version_politica: str = Field(max_length=20)
    aceptado: bool
    otorgado_por_acudiente: bool = False  # menores de edad
    fecha: datetime = Field(default_factory=ahora)
