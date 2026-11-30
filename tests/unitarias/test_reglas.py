"""Reglas puras: solapamiento (RN-05), cupo (RN-04) y claves (RN-02, RN-03)."""

from datetime import time
from types import SimpleNamespace

import pytest

from app.modulos.matriculas.reglas import hay_cupo, hay_solapamiento, se_solapan
from app.seguridad import (
    cumple_politica,
    generar_clave_temporal,
    hash_clave,
    verificar_clave,
)


def franja(dia: int, inicio: str, fin: str) -> SimpleNamespace:
    return SimpleNamespace(
        dia_semana=dia, hora_inicio=time.fromisoformat(inicio), hora_fin=time.fromisoformat(fin)
    )


@pytest.mark.parametrize(
    ("a", "b", "esperado"),
    [
        (franja(1, "08:00", "10:00"), franja(1, "09:00", "11:00"), True),  # cruce parcial
        (franja(1, "08:00", "12:00"), franja(1, "09:00", "10:00"), True),  # contenida
        (franja(1, "08:00", "10:00"), franja(1, "08:00", "10:00"), True),  # idéntica
        (franja(1, "08:00", "10:00"), franja(1, "10:00", "12:00"), False),  # contiguas
        (franja(1, "08:00", "10:00"), franja(2, "08:00", "10:00"), False),  # otro día
    ],
)
def test_se_solapan(a: SimpleNamespace, b: SimpleNamespace, esperado: bool) -> None:
    assert se_solapan(a, b) is esperado
    assert se_solapan(b, a) is esperado


def test_hay_solapamiento_entre_listas() -> None:
    nuevas = [franja(1, "08:00", "10:00"), franja(3, "08:00", "10:00")]
    assert hay_solapamiento(nuevas, [franja(3, "09:30", "11:00")])
    assert not hay_solapamiento(nuevas, [franja(2, "08:00", "10:00")])
    assert not hay_solapamiento(nuevas, [])


def test_hay_cupo() -> None:
    assert hay_cupo(9, 10)
    assert not hay_cupo(10, 10)
    assert not hay_cupo(11, 10)


def test_clave_temporal_cumple_politica_y_longitud() -> None:
    """RN-02: mínimo 10 caracteres y aleatoria."""
    claves = {generar_clave_temporal() for _ in range(50)}
    assert len(claves) == 50
    for clave in claves:
        assert len(clave) >= 10
        assert cumple_politica(clave)


@pytest.mark.parametrize(
    ("clave", "valida"),
    [
        ("Clave2026", True),
        ("clave2026", False),  # sin mayúscula
        ("CLAVE2026", False),  # sin minúscula
        ("ClaveSinNum", False),  # sin número
        ("Cl4ve", False),  # corta
        ("A1" + "b" * 80, False),  # supera los 72 bytes de bcrypt
    ],
)
def test_politica_de_clave(clave: str, valida: bool) -> None:
    assert cumple_politica(clave) is valida


def test_hash_no_guarda_la_clave_en_claro() -> None:
    hash_ = hash_clave("Clave2026")
    assert "Clave2026" not in hash_
    assert verificar_clave("Clave2026", hash_)
    assert not verificar_clave("Otra2026x", hash_)
