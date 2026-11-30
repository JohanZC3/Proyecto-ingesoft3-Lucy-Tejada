"""Piezas compartidas por los módulos: paginación y tipos de datos validados."""

import re
import unicodedata
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Any, Generic, TypeVar

from fastapi import Query
from pydantic import AfterValidator, BaseModel, StringConstraints
from sqlalchemy import Row, Select, func, select
from sqlmodel import Session

T = TypeVar("T")

# ---------------------------------------------------------------- tipos validados
_PATRON_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validar_email(valor: str) -> str:
    valor = valor.strip().lower()
    if not _PATRON_EMAIL.match(valor):
        raise ValueError("Correo electrónico no válido")
    return valor


Email = Annotated[str, StringConstraints(max_length=254), AfterValidator(_validar_email)]
TextoCorto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
TextoOpcional = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] | None
TextoLargo = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None
Telefono = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[0-9+ ()-]{7,20}$")]
Documento = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9-]{4,20}$")
]


# Colombia: UTC-5 todo el año (no tiene horario de verano).
HORA_COLOMBIA = timezone(timedelta(hours=-5), "COT")


def _con_zona(valor: datetime) -> datetime:
    """Fecha y hora sin zona (p. ej. de un <input type="datetime-local">) = hora de Colombia."""
    return valor.replace(tzinfo=HORA_COLOMBIA) if valor.tzinfo is None else valor


FechaHora = Annotated[datetime, AfterValidator(_con_zona)]


def normalizar_busqueda(texto: str | None) -> str:
    """Minúsculas y sin tildes, para buscar "garcia" y encontrar "García" (también "GARCÍA")."""
    descompuesto = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in descompuesto if not unicodedata.combining(c)).lower().strip()


def edad_en(fecha_nacimiento: date, hoy: date | None = None) -> int:
    hoy = hoy or date.today()
    return (
        hoy.year
        - fecha_nacimiento.year
        - ((hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day))
    )


# ---------------------------------------------------------------- paginación
class Pagina(BaseModel, Generic[T]):
    """Formato de todos los listados (sección 9)."""

    datos: list[T]
    total: int
    pagina: int
    limite: int


class Paginacion:
    """Dependencia: ?pagina=1&limite=20 (máximo 100 por página, CAR-11)."""

    def __init__(
        self,
        pagina: Annotated[int, Query(ge=1, description="Número de página")] = 1,
        limite: Annotated[int, Query(ge=1, le=100, description="Registros por página")] = 20,
    ) -> None:
        self.pagina = pagina
        self.limite = limite

    @property
    def desplazamiento(self) -> int:
        return (self.pagina - 1) * self.limite


def paginar(
    sesion: Session,
    consulta: Select,
    paginacion: Paginacion,
    convertir: Callable[[Row], Any] | None = None,
) -> dict[str, Any]:
    """Ejecuta la consulta con LIMIT/OFFSET y cuenta el total en SQL (no en memoria).

    Sin `convertir`, cada dato es la primera columna de la fila (la entidad).
    Con `convertir`, se arma cada dato a partir de la fila completa (útil con JOIN).
    """
    total = sesion.execute(
        select(func.count()).select_from(consulta.order_by(None).subquery())
    ).scalar_one()
    filas = sesion.execute(
        consulta.offset(paginacion.desplazamiento).limit(paginacion.limite)
    ).all()
    return {
        "datos": [convertir(f) if convertir else f[0] for f in filas],
        "total": total,
        "pagina": paginacion.pagina,
        "limite": paginacion.limite,
    }


# ---------------------------------------------------------------- actualizaciones parciales
def aplicar_cambios(objeto: Any, cambios: dict[str, Any]) -> None:
    """Asigna los cambios de un PUT parcial. Un campo obligatorio no puede quedar vacío."""
    from app.errores import ErrorValidacion  # import tardío: evita ciclo

    columnas = objeto.__table__.columns
    for campo, valor in cambios.items():
        if valor is None and campo in columnas and not columnas[campo].nullable:
            raise ErrorValidacion(f"El campo '{campo}' es obligatorio.", codigo="campo_obligatorio")
        setattr(objeto, campo, valor)
