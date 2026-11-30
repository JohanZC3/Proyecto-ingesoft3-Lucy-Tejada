from datetime import date, time

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun import TextoCorto, TextoLargo, TextoOpcional
from app.modulos.programas.modelos import Area, DiaSemana, EstadoGrupo


# ---------------------------------------------------------------- programas
class ProgramaCrear(BaseModel):
    nombre: TextoCorto = Field(examples=["Ballet clásico"])
    area: Area
    descripcion: TextoLargo = None
    activo: bool = True


class ProgramaActualizar(BaseModel):
    nombre: TextoCorto | None = None
    area: Area | None = None
    descripcion: TextoLargo = None
    activo: bool | None = None


class ProgramaLeer(ProgramaCrear):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ---------------------------------------------------------------- periodos
class PeriodoCrear(BaseModel):
    nombre: TextoCorto = Field(examples=["2026-2"])
    fecha_inicio: date
    fecha_fin: date
    activo: bool = True

    @model_validator(mode="after")
    def _fechas(self) -> "PeriodoCrear":
        if self.fecha_fin <= self.fecha_inicio:
            raise ValueError("La fecha de fin debe ser posterior a la de inicio")
        return self


class PeriodoActualizar(BaseModel):
    nombre: TextoCorto | None = None
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    activo: bool | None = None


class PeriodoLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str
    fecha_inicio: date
    fecha_fin: date
    activo: bool


# ---------------------------------------------------------------- horarios
class HorarioCrear(BaseModel):
    dia_semana: DiaSemana = Field(description="1=lunes ... 7=domingo")
    hora_inicio: time = Field(examples=["14:00"])
    hora_fin: time = Field(examples=["16:00"])

    @model_validator(mode="after")
    def _horas(self) -> "HorarioCrear":
        if self.hora_fin <= self.hora_inicio:
            raise ValueError("La hora de fin debe ser posterior a la de inicio")
        return self


class HorarioLeer(HorarioCrear):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ---------------------------------------------------------------- grupos
class GrupoCrear(BaseModel):
    programa_id: int
    periodo_id: int
    educador_id: int | None = None
    nombre: TextoCorto = Field(examples=["Ballet infantil A"])
    salon: TextoOpcional = Field(default=None, examples=["Salón 3"])
    cupo_maximo: int = Field(ge=1, le=500, examples=[20])
    estado: EstadoGrupo = EstadoGrupo.abierto
    horarios: list[HorarioCrear] = Field(default_factory=list)


class GrupoActualizar(BaseModel):
    programa_id: int | None = None
    periodo_id: int | None = None
    educador_id: int | None = None
    nombre: TextoCorto | None = None
    salon: TextoOpcional = None
    cupo_maximo: int | None = Field(default=None, ge=1, le=500)
    estado: EstadoGrupo | None = None


class GrupoLeer(BaseModel):
    """Grupo con los datos que necesita ver el estudiante (CAR-04)."""

    id: int
    nombre: str
    salon: str | None
    cupo_maximo: int
    cupos_disponibles: int
    inscritos: int
    estado: EstadoGrupo
    activo: bool
    programa_id: int
    programa: str
    area: Area
    periodo_id: int
    periodo: str
    periodo_activo: bool
    educador_id: int | None
    educador: str | None
    horarios: list[HorarioLeer]
