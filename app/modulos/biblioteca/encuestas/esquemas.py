from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun import TextoCorto, TextoLargo
from app.modulos.biblioteca.encuestas.modelos import TipoPregunta


class PreguntaCrear(BaseModel):
    texto: TextoCorto = Field(examples=["¿Qué tan satisfecho está con la atención recibida?"])
    tipo: TipoPregunta
    opciones: list[TextoCorto] | None = Field(default=None, description="Solo para opcion_unica")

    @model_validator(mode="after")
    def _opciones(self) -> "PreguntaCrear":
        if self.tipo == TipoPregunta.opcion_unica:
            if not self.opciones or len(set(self.opciones)) < 2:
                raise ValueError(
                    "Una pregunta de opción única necesita al menos 2 opciones distintas"
                )
        else:
            self.opciones = None
        return self


class EncuestaCrear(BaseModel):
    titulo: TextoCorto = Field(examples=["Satisfacción con los servicios de la biblioteca"])
    descripcion: TextoLargo = None
    activa: bool = True
    preguntas: list[PreguntaCrear] = Field(min_length=1, max_length=30)


class PreguntaLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    texto: str
    tipo: TipoPregunta
    opciones: list[str] | None
    orden: int


class EncuestaLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    titulo: str
    descripcion: str | None
    activa: bool
    creado_en: datetime
    total_respuestas: int = 0


class EncuestaDetalle(EncuestaLeer):
    preguntas: list[PreguntaLeer]


class EstadoEncuesta(BaseModel):
    activa: bool


class RespuestaPregunta(BaseModel):
    pregunta_id: int
    valor: str = Field(max_length=1000)


class RespuestaCrear(BaseModel):
    respuestas: list[RespuestaPregunta] = Field(min_length=1)
    bib_usuario_id: int | None = Field(
        default=None,
        description="Solo en aplicación asistida por el bibliotecario; si no, anónima.",
    )


class ResultadoPregunta(BaseModel):
    pregunta_id: int
    texto: str
    tipo: TipoPregunta
    respuestas: int
    promedio: float | None = None
    frecuencias: dict[str, int] | None = None
    textos: list[str] | None = None


class ResultadosEncuesta(BaseModel):
    encuesta_id: int
    titulo: str
    total_respuestas: int
    preguntas: list[ResultadoPregunta]
    extra: dict[str, Any] | None = None
