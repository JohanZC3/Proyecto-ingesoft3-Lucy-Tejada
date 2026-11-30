"""Tablas programas, periodos, grupos, horarios_grupo [CAR-02, CAR-04]."""

from datetime import date, time
from enum import IntEnum, StrEnum

from sqlalchemy import Index, Integer
from sqlmodel import Field

from app.base_datos import ModeloBase


class Area(StrEnum):
    danza = "danza"
    musica = "musica"
    teatro = "teatro"
    artes_plasticas = "artes_plasticas"
    otra = "otra"


class EstadoGrupo(StrEnum):
    abierto = "abierto"  # recibe inscripciones
    cerrado = "cerrado"  # no recibe inscripciones; las clases continúan
    finalizado = "finalizado"


class DiaSemana(IntEnum):
    lunes = 1
    martes = 2
    miercoles = 3
    jueves = 4
    viernes = 5
    sabado = 6
    domingo = 7


class Programa(ModeloBase, table=True):
    __tablename__ = "programas"

    nombre: str = Field(max_length=120, unique=True)
    area: Area
    descripcion: str | None = Field(default=None, max_length=2000)
    activo: bool = True


class Periodo(ModeloBase, table=True):
    __tablename__ = "periodos"

    nombre: str = Field(max_length=60, unique=True)
    fecha_inicio: date
    fecha_fin: date
    activo: bool = True


class Grupo(ModeloBase, table=True):
    __tablename__ = "grupos"
    __table_args__ = (Index("ix_grupos_periodo_programa", "periodo_id", "programa_id"),)

    programa_id: int = Field(foreign_key="programas.id")
    periodo_id: int = Field(foreign_key="periodos.id")
    educador_id: int | None = Field(default=None, foreign_key="educadores.id", index=True)
    nombre: str = Field(max_length=120)
    salon: str | None = Field(default=None, max_length=60)
    cupo_maximo: int
    estado: EstadoGrupo = EstadoGrupo.abierto
    activo: bool = True  # eliminación lógica (RN-18)


class HorarioGrupo(ModeloBase, table=True):
    __tablename__ = "horarios_grupo"

    grupo_id: int = Field(foreign_key="grupos.id", index=True)
    # Se guarda como entero (1=lunes) para que ordenar por día funcione en SQL.
    dia_semana: DiaSemana = Field(sa_type=Integer)
    hora_inicio: time
    hora_fin: time
