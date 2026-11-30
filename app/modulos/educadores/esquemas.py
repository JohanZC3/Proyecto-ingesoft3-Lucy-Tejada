from pydantic import BaseModel, ConfigDict, Field

from app.comun import Documento, Email, Telefono, TextoCorto, TextoOpcional
from app.modulos.estudiantes.modelos import TipoDocumento


class EducadorBase(BaseModel):
    tipo_documento: TipoDocumento = TipoDocumento.CC
    numero_documento: Documento = Field(examples=["42123456"])
    nombres: TextoCorto = Field(examples=["Carlos"])
    apellidos: TextoCorto = Field(examples=["Restrepo Vélez"])
    telefono: Telefono | None = None
    especialidad: TextoOpcional = Field(default=None, examples=["Danza contemporánea"])


class EducadorCrear(EducadorBase):
    email: Email = Field(examples=["carlos.restrepo@lucytejada.test"])


class EducadorActualizar(BaseModel):
    tipo_documento: TipoDocumento | None = None
    numero_documento: Documento | None = None
    nombres: TextoCorto | None = None
    apellidos: TextoCorto | None = None
    telefono: Telefono | None = None
    especialidad: TextoOpcional = None


class EducadorLeer(EducadorBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario_id: int
    email: str
    activo: bool


class EducadorCreado(EducadorLeer):
    clave_temporal: str = Field(description="RN-02: se muestra una sola vez.")
