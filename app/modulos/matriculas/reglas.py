"""Reglas puras de inscripción (sin base de datos), fáciles de probar [CAR-02].

RN-05: dos franjas se solapan si son el mismo día y cada una empieza antes de
que termine la otra. Franjas "pegadas" (una termina 10:00 y otra empieza 10:00)
NO se solapan.
"""

from collections.abc import Iterable
from typing import Protocol


class Franja(Protocol):
    dia_semana: int
    hora_inicio: object
    hora_fin: object


def se_solapan(a: Franja, b: Franja) -> bool:
    return (
        int(a.dia_semana) == int(b.dia_semana)
        and a.hora_inicio < b.hora_fin
        and b.hora_inicio < a.hora_fin
    )


def hay_solapamiento(nuevas: Iterable[Franja], existentes: Iterable[Franja]) -> bool:
    existentes = list(existentes)
    return any(se_solapan(a, b) for a in nuevas for b in existentes)


def hay_cupo(inscritos_activos: int, cupo_maximo: int) -> bool:
    """RN-04: matrículas activas < cupo máximo."""
    return inscritos_activos < cupo_maximo
