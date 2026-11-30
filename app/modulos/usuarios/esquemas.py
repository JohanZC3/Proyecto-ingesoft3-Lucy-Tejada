from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.comun import Email
from app.modulos.usuarios.modelos import Rol


class UsuarioLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    rol: Rol
    activo: bool
    debe_cambiar_clave: bool
    ultimo_login: datetime | None


class UsuarioCrear(BaseModel):
    """Cuentas de personal. Estudiantes y educadores se crean desde su propio módulo."""

    email: Email = Field(examples=["auxiliar@lucytejada.test"])
    rol: Literal[Rol.administrador, Rol.bibliotecario]


class ClaveTemporal(BaseModel):
    """RN-02: la clave temporal se muestra UNA sola vez; solo se guarda su hash."""

    usuario_id: int
    email: str
    clave_temporal: str = Field(examples=["Xk3pQ9mLw2Rt"])
