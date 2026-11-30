from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.comun import Documento, Email, Telefono, TextoCorto, TextoOpcional
from app.modulos.biblioteca.usuarios_biblioteca.modelos import CategoriaLector, TipoAtencion
from app.modulos.estudiantes.modelos import TipoDocumento


def _fecha_valida(valor: date | None) -> date | None:
    if valor is not None and (valor >= date.today() or valor.year < 1900):
        raise ValueError("Fecha de nacimiento no válida")
    return valor


class LectorBase(BaseModel):
    tipo_documento: TipoDocumento
    numero_documento: Documento = Field(examples=["1088555666"])
    nombres: TextoCorto
    apellidos: TextoCorto
    fecha_nacimiento: date
    telefono: Telefono | None = None
    email: Email | None = None
    direccion: TextoOpcional = None
    estudiante_id: int | None = Field(default=None, description="Si también es estudiante (S-2)")
    nombre_acudiente: TextoOpcional = None
    telefono_acudiente: Telefono | None = None
    requiere_atencion_especial: bool = Field(
        default=False,
        description="Solo el indicador; NO se registran diagnósticos ni datos de salud.",
    )

    _fecha = field_validator("fecha_nacimiento")(_fecha_valida)


class LectorCrear(LectorBase):
    acepta_tratamiento_datos: bool = Field(description="Ley 1581 de 2012: debe ser true.")


class LectorActualizar(BaseModel):
    tipo_documento: TipoDocumento | None = None
    numero_documento: Documento | None = None
    nombres: TextoCorto | None = None
    apellidos: TextoCorto | None = None
    fecha_nacimiento: date | None = None
    telefono: Telefono | None = None
    email: Email | None = None
    direccion: TextoOpcional = None
    estudiante_id: int | None = None
    nombre_acudiente: TextoOpcional = None
    telefono_acudiente: Telefono | None = None
    requiere_atencion_especial: bool | None = None

    _fecha = field_validator("fecha_nacimiento")(_fecha_valida)


class LectorLeer(LectorBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    categoria: CategoriaLector
    activo: bool
    creado_en: datetime
    prestamos_activos: int = 0


class AtencionCrear(BaseModel):
    tipo_atencion: TipoAtencion
    observaciones: TextoOpcional = Field(
        default=None, description="Solo observaciones operativas, sin datos de salud."
    )


class AtencionLeer(AtencionCrear):
    model_config = ConfigDict(from_attributes=True)
    id: int
    bib_usuario_id: int
    fecha: datetime
    atendido_por: int
