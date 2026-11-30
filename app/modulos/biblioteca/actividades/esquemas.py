from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun import FechaHora, TextoCorto, TextoLargo, TextoOpcional
from app.modulos.biblioteca.actividades.modelos import EstadoActividad, TipoActividad


class ActividadBase(BaseModel):
    nombre: TextoCorto = Field(examples=["Club de lectura juvenil"])
    tipo: TipoActividad
    descripcion: TextoLargo = None
    fecha_inicio: FechaHora = Field(description="Sin zona horaria = hora de Colombia")
    fecha_fin: FechaHora
    lugar: TextoCorto = Field(examples=["Sala infantil"])
    es_extramuros: bool = Field(default=False, description="CAR-17: fuera de las instalaciones")
    cupo: int | None = Field(default=None, ge=1, le=5000, description="Vacío = sin límite")

    @model_validator(mode="after")
    def _fechas(self) -> "ActividadBase":
        if self.fecha_fin < self.fecha_inicio:
            raise ValueError("La fecha de fin no puede ser anterior a la de inicio")
        return self


class ActividadCrear(ActividadBase):
    pass


class ActividadActualizar(BaseModel):
    nombre: TextoCorto | None = None
    tipo: TipoActividad | None = None
    descripcion: TextoLargo = None
    fecha_inicio: FechaHora | None = None
    fecha_fin: FechaHora | None = None
    lugar: TextoCorto | None = None
    es_extramuros: bool | None = None
    cupo: int | None = Field(default=None, ge=1, le=5000)
    estado: EstadoActividad | None = None


class ActividadLeer(ActividadBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    estado: EstadoActividad
    inscritos: int = 0
    asistentes: int = 0
    cupos_disponibles: int | None = None


class InscripcionCrear(BaseModel):
    bib_usuario_id: int


class Inscrito(BaseModel):
    bib_usuario_id: int
    nombre: str
    documento: str
    categoria: str


class AsistenciaCrear(BaseModel):
    """Asistente identificado (bib_usuario_id) o conteo de público (cantidad), CAR-17."""

    bib_usuario_id: int | None = None
    cantidad: int = Field(default=1, ge=1, le=10000)
    observacion: TextoOpcional = None

    @model_validator(mode="after")
    def _identificado_es_uno(self) -> "AsistenciaCrear":
        if self.bib_usuario_id is not None and self.cantidad != 1:
            raise ValueError("Un asistente identificado cuenta como 1")
        return self


class AsistenciaLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    actividad_id: int
    bib_usuario_id: int | None
    nombre: str | None = None
    cantidad: int
    observacion: str | None
