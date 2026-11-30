from datetime import date, datetime, time

from pydantic import BaseModel, Field

from app.comun import TextoCorto
from app.modulos.asistencia.modelos import EstadoAsistencia
from app.modulos.evaluaciones.modelos import NivelDesempeno
from app.modulos.matriculas.modelos import EstadoMatricula
from app.modulos.programas.esquemas import GrupoLeer
from app.modulos.programas.modelos import DiaSemana


class MatriculaCrear(BaseModel):
    grupo_id: int
    estudiante_id: int | None = Field(
        default=None,
        description="Solo para el administrador; el estudiante se inscribe a sí mismo.",
    )


class RetiroMatricula(BaseModel):
    motivo: TextoCorto = Field(examples=["Cambio de horario laboral"])


class MatriculaLeer(BaseModel):
    id: int
    estudiante_id: int
    grupo_id: int
    estado: EstadoMatricula
    fecha_matricula: datetime
    fecha_retiro: datetime | None
    motivo_retiro: str | None


class MiMatricula(MatriculaLeer):
    """Matrícula con docente, grupo, salón y horario (CAR-04)."""

    grupo: GrupoLeer


class FranjaHorario(BaseModel):
    dia_semana: DiaSemana
    hora_inicio: time
    hora_fin: time
    grupo_id: int
    grupo: str
    programa: str
    salon: str | None
    educador: str | None


class ResumenAsistencia(BaseModel):
    sesiones: int
    presente: int
    ausente: int
    excusa: int
    porcentaje_asistencia: float = Field(description="presentes / sesiones registradas x 100")


class EvaluacionResumen(BaseModel):
    id: int
    corte: str
    nivel_desempeno: NivelDesempeno
    comentario: str | None
    fecha: date


class RegistroAsistenciaPropio(BaseModel):
    fecha: date
    estado: EstadoAsistencia


class ProgresoMatricula(BaseModel):
    matricula_id: int
    estado: EstadoMatricula
    grupo_id: int
    grupo: str
    programa: str
    periodo: str
    educador: str | None
    asistencia: ResumenAsistencia
    historial_asistencia: list[RegistroAsistenciaPropio]
    evaluaciones: list[EvaluacionResumen]


class InscritoGrupo(BaseModel):
    matricula_id: int
    estudiante_id: int
    nombres: str
    apellidos: str
    numero_documento: str
    estado: EstadoMatricula
    asistencia: ResumenAsistencia
