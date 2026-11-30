from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.comun import TextoOpcional
from app.modulos.asistencia.modelos import EstadoAsistencia


class SesionCrear(BaseModel):
    fecha: date = Field(examples=["2026-08-10"])
    tema: TextoOpcional = Field(default=None, examples=["Postura y calentamiento"])


class SesionLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    grupo_id: int
    fecha: date
    tema: str | None


class RegistroAsistencia(BaseModel):
    matricula_id: int
    estado: EstadoAsistencia


class AsistenciasSesion(BaseModel):
    registros: list[RegistroAsistencia] = Field(min_length=1)


class RegistroAsistenciaLeer(BaseModel):
    matricula_id: int
    estudiante: str
    estado: EstadoAsistencia


class SesionConAsistencias(SesionLeer):
    registros: list[RegistroAsistenciaLeer]
