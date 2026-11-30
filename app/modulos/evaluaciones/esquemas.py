from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.comun import TextoCorto, TextoLargo
from app.modulos.evaluaciones.modelos import NivelDesempeno


class EvaluacionCrear(BaseModel):
    corte: TextoCorto = Field(examples=["Corte 1"])
    nivel_desempeno: NivelDesempeno
    comentario: TextoLargo = Field(
        default=None, examples=["Muy buena disposición; debe reforzar la técnica de giros."]
    )


class EvaluacionLeer(EvaluacionCrear):
    model_config = ConfigDict(from_attributes=True)
    id: int
    matricula_id: int
    educador_id: int
    fecha: date
