from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.comun import Documento, Email, Telefono, TextoCorto, TextoOpcional
from app.modulos.estudiantes.modelos import TipoDocumento


def _validar_fecha_nacimiento(valor: date | None) -> date | None:
    if valor is not None and (valor >= date.today() or valor.year < 1900):
        raise ValueError("Fecha de nacimiento no válida")
    return valor


class EstudianteBase(BaseModel):
    tipo_documento: TipoDocumento
    numero_documento: Documento = Field(examples=["1088123456"])
    nombres: TextoCorto = Field(examples=["María José"])
    apellidos: TextoCorto = Field(examples=["Gómez Arango"])
    fecha_nacimiento: date = Field(examples=["2010-05-14"])
    telefono: Telefono | None = Field(default=None, examples=["3001234567"])
    direccion: TextoOpcional = Field(default=None, examples=["Cra 7 # 20-15"])
    barrio: TextoOpcional = Field(default=None, examples=["Álamos"])
    comuna: TextoOpcional = Field(default=None, examples=["Universidad"])
    municipio: TextoCorto = Field(default="Pereira", examples=["Pereira"])
    nombre_acudiente: TextoOpcional = None
    telefono_acudiente: Telefono | None = None

    _fecha = field_validator("fecha_nacimiento")(_validar_fecha_nacimiento)


class EstudianteCrear(EstudianteBase):
    email: Email = Field(examples=["maria.gomez@correo.test"])
    acepta_tratamiento_datos: bool = Field(
        description="Autorización de tratamiento de datos (Ley 1581 de 2012). Debe ser true."
    )


class EstudianteActualizar(BaseModel):
    """Edición por el administrador: todos los campos opcionales."""

    tipo_documento: TipoDocumento | None = None
    numero_documento: Documento | None = None
    nombres: TextoCorto | None = None
    apellidos: TextoCorto | None = None
    fecha_nacimiento: date | None = None
    telefono: Telefono | None = None
    direccion: TextoOpcional = None
    barrio: TextoOpcional = None
    comuna: TextoOpcional = None
    municipio: TextoCorto | None = None
    nombre_acudiente: TextoOpcional = None
    telefono_acudiente: Telefono | None = None

    _fecha = field_validator("fecha_nacimiento")(_validar_fecha_nacimiento)


class EstudianteActualizarPropio(BaseModel):
    """RN-01: el estudiante solo puede cambiar sus datos de contacto."""

    telefono: Telefono | None = None
    direccion: TextoOpcional = None
    barrio: TextoOpcional = None


class EstudianteLeer(EstudianteBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario_id: int
    email: str
    activo: bool


class EstudianteCreado(EstudianteLeer):
    clave_temporal: str = Field(description="RN-02: se muestra una sola vez.")
