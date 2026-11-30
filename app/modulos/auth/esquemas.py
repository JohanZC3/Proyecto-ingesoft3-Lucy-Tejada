from pydantic import BaseModel, ConfigDict, Field

from app.comun import Email
from app.modulos.usuarios.modelos import Rol


class SolicitudLogin(BaseModel):
    email: Email = Field(examples=["admin@lucytejada.test"])
    clave: str = Field(min_length=1, max_length=128, examples=["Admin2026"])


class UsuarioSesion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    rol: Rol
    debe_cambiar_clave: bool


class RespuestaLogin(BaseModel):
    usuario: UsuarioSesion
    token_acceso: str = Field(
        description="También se envía en cookie HttpOnly. Úselo en Swagger con 'Authorize'."
    )


class SolicitudCambioClave(BaseModel):
    clave_actual: str = Field(min_length=1, max_length=128)
    clave_nueva: str = Field(min_length=8, max_length=72, examples=["NuevaClave2026"])
